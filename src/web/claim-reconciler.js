'use strict';

const { canonicalUrl } = require('./evidence-engine');

const MAX_CLAIMS = 1_000;
const DAY_MS = 24 * 60 * 60 * 1000;

function clean(value, max = 500) {
  return typeof value === 'string'
    ? value.normalize('NFKC').replace(/\s+/g, ' ').trim().slice(0, max)
    : '';
}

function key(value) {
  return clean(value).toLocaleLowerCase('es')
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

function normalizeTemporalContext(markers) {
  if (!Array.isArray(markers)) return [];
  return [...new Set(markers.map(item => key(item)).filter(Boolean))].sort();
}

function normalizeDate(value) {
  if (!value || Number.isNaN(Date.parse(value))) return null;
  return new Date(value).toISOString();
}

function classifyRecency(publishedAt, referenceTime = new Date().toISOString()) {
  const published = normalizeDate(publishedAt);
  const reference = normalizeDate(referenceTime);
  if (!published || !reference) return { category: 'unknown', ageDays: null, publishedAt: published };
  const ageDays = Math.floor((Date.parse(reference) - Date.parse(published)) / DAY_MS);
  if (ageDays < 0) return { category: 'future_dated', ageDays, publishedAt: published };
  if (ageDays <= 30) return { category: 'recent', ageDays, publishedAt: published };
  if (ageDays <= 365) return { category: 'aging', ageDays, publishedAt: published };
  return { category: 'old', ageDays, publishedAt: published };
}

function reconcileClaims(claims, sources = [], { referenceTime = new Date().toISOString() } = {}) {
  if (!Array.isArray(claims)) throw new TypeError('Se esperaba una lista de afirmaciones.');
  if (!Array.isArray(sources)) throw new TypeError('Se esperaba una lista de fuentes.');
  if (claims.length > MAX_CLAIMS) throw new RangeError('Demasiadas afirmaciones para reconciliar.');

  const sourceByUrl = new Map();
  const sourceById = new Map();
  for (const source of sources) {
    if (!source || typeof source !== 'object') continue;
    const url = canonicalUrl(source.url);
    const metadata = {
      url,
      title: clean(source.title, 300) || null,
      provider: clean(source.provider, 80) || 'unknown',
      publishedAt: normalizeDate(source.publishedAt),
      retrievedAt: normalizeDate(source.retrievedAt),
      trust: 'untrusted_external_content'
    };
    if (url) sourceByUrl.set(url, metadata);
    const id = clean(source.evidenceId, 100);
    if (id) sourceById.set(id, metadata);
  }

  const buckets = new Map();
  const ungrouped = [];
  for (const claim of claims) {
    if (!claim || typeof claim !== 'object' || Array.isArray(claim)) {
      ungrouped.push({ reason: 'invalid_claim_shape' });
      continue;
    }
    const subject = clean(claim.subject, 200);
    const predicate = clean(claim.predicate, 100);
    const value = clean(claim.value, 300);
    if (!subject || !predicate || !value) {
      ungrouped.push({ reason: 'missing_subject_predicate_or_value' });
      continue;
    }
    const claimType = claim.claimType === 'opinion' ? 'opinion' : 'assertion';
    const polarity = claim.polarity === 'negative' ? 'negative' : 'positive';
    const temporalMarkersOriginal = Array.isArray(claim.temporalMarkers)
      ? [...new Set(claim.temporalMarkers.map(item => clean(item, 100)).filter(Boolean))]
      : [];
    const normalizedTemporalMarkers = normalizeTemporalContext(temporalMarkersOriginal);
    const temporalKey = normalizedTemporalMarkers.join('|') || 'unspecified';
    const bucketKey = [key(subject), key(predicate), claimType, temporalKey].join('::');
    const sourceUrl = canonicalUrl(claim.sourceUrl);
    const sourceId = clean(claim.evidenceId, 100);
    const metadata = (sourceId && sourceById.get(sourceId)) || (sourceUrl && sourceByUrl.get(sourceUrl)) || null;
    const row = {
      subject,
      predicate,
      value,
      normalizedValue: key(value),
      polarity,
      claimType,
      attribution: clean(claim.attribution, 100) || null,
      temporalMarkers: temporalMarkersOriginal,
      normalizedTemporalMarkers,
      evidenceId: sourceId || null,
      sourceUrl,
      source: metadata,
      recency: classifyRecency(metadata?.publishedAt, referenceTime),
      reviewRequired: true,
      trust: 'untrusted_external_content'
    };
    if (!buckets.has(bucketKey)) buckets.set(bucketKey, []);
    buckets.get(bucketKey).push(row);
  }

  const groups = [...buckets.values()].map((rows, index) => {
    const distinctValues = [...new Set(rows.map(row => row.normalizedValue))];
    const polarities = [...new Set(rows.map(row => row.polarity))];
    const conflict = distinctValues.length > 1 || polarities.length > 1;
    const sourceUrls = [...new Set(rows.map(row => row.sourceUrl).filter(Boolean))];
    const uniqueSources = sourceUrls.length;
    const dates = rows.map(row => row.recency).filter(row => row.publishedAt);
    return {
      groupId: `claim-group-${index + 1}`,
      subject: rows[0].subject,
      predicate: rows[0].predicate,
      claimType: rows[0].claimType,
      temporalMarkers: rows[0].temporalMarkers,
      normalizedTemporalMarkers: rows[0].normalizedTemporalMarkers,
      status: conflict ? 'conflicting_evidence' : rows.length > 1 ? 'repeated_claim' : 'single_claim',
      values: [...new Set(rows.map(row => row.value))],
      polarities,
      claims: rows,
      sourceCount: uniqueSources,
      recencySummary: dates.length
        ? { oldestAgeDays: Math.max(...dates.map(row => row.ageDays)), newestAgeDays: Math.min(...dates.map(row => row.ageDays)) }
        : { oldestAgeDays: null, newestAgeDays: null },
      warning: conflict
        ? 'Hay afirmaciones incompatibles dentro del mismo contexto textual; no se decide cuál es verdadera.'
        : rows.length > 1
          ? 'Las repeticiones no prueban independencia ni veracidad.'
          : 'Una afirmación aislada no basta para establecer veracidad.'
    };
  });

  return {
    status: groups.some(group => group.status === 'conflicting_evidence') ? 'conflicts_found' : groups.length ? 'claims_reconciled' : 'no_comparable_claims',
    groups,
    ungrouped,
    policy: {
      matching: 'exact_normalized_subject_predicate_claim_type_and_temporal_markers',
      temporalComparison: 'claims_with_different_or_unspecified_time_contexts_are_not_merged',
      opinionsComparedSeparately: true,
      sourceCountMeaning: 'distinct canonical URLs only; not proof of independent reporting',
      automaticTruthDecision: false,
      automaticTraining: false,
      externalContent: 'untrusted',
      recencyMeaning: 'publication-date age only; freshness does not establish accuracy or current validity'
    }
  };
}

module.exports = { reconcileClaims, classifyRecency, normalizeTemporalContext };
