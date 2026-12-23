'use strict';

function clean(value, max = 2_000) {
  return typeof value === 'string' ? value.normalize('NFKC').replace(/\s+/g, ' ').trim().slice(0, max) : '';
}

function normalizedKey(value) {
  return clean(value, 2_000).toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

function canonicalUrl(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    url.hash = '';
    for (const key of [...url.searchParams.keys()]) {
      if (/^(utm_.+|fbclid|gclid|ref_src)$/i.test(key)) url.searchParams.delete(key);
    }
    url.pathname = url.pathname.replace(/\/+$/, '') || '/';
    return url.toString();
  } catch {
    return null;
  }
}

function normalizeEvidence(items) {
  if (!Array.isArray(items)) throw new TypeError('Se esperaba una lista de evidencias.');
  return items.flatMap((item, index) => {
    if (!item || typeof item !== 'object' || Array.isArray(item)) return [];
    const url = canonicalUrl(item.url);
    const title = clean(item.title, 300);
    if (!url || !title) return [];
    const publishedAt = item.publishedAt && !Number.isNaN(Date.parse(item.publishedAt))
      ? new Date(item.publishedAt).toISOString()
      : null;
    const retrievedAt = item.retrievedAt && !Number.isNaN(Date.parse(item.retrievedAt))
      ? new Date(item.retrievedAt).toISOString()
      : null;
    return [{
      evidenceId: clean(item.evidenceId, 100) || `evidence-${index + 1}`,
      title,
      url,
      snippet: clean(item.snippet, 2_000),
      provider: clean(item.provider, 80) || 'unknown',
      sourceType: clean(item.sourceType, 80) || 'web_page',
      doi: clean(item.doi, 200) || null,
      publishedAt,
      retrievedAt,
      contentKind: item.sourceType === 'bibliographic_metadata' ? 'metadata_only' : 'search_snippet',
      trust: 'untrusted_external_content'
    }];
  });
}

function tokens(value) {
  return new Set(normalizedKey(value).split(' ').filter(token => token.length > 1));
}

function similarity(left, right) {
  const a = tokens(left);
  const b = tokens(right);
  if (!a.size || !b.size) return 0;
  let intersection = 0;
  for (const token of a) if (b.has(token)) intersection++;
  return intersection / (a.size + b.size - intersection);
}

function groupSimilarEvidence(evidence, { titleThreshold = 0.8, snippetThreshold = 0.72 } = {}) {
  if (!Array.isArray(evidence)) throw new TypeError('Se esperaba una lista de evidencias normalizadas.');
  const groups = [];
  for (const item of evidence) {
    let group = groups.find(candidate => candidate.items.some(existing =>
      existing.url === item.url ||
      (similarity(existing.title, item.title) >= titleThreshold &&
        existing.snippet && item.snippet &&
        similarity(existing.snippet, item.snippet) >= snippetThreshold)
    ));
    if (!group) {
      group = { groupId: `evidence-group-${groups.length + 1}`, items: [] };
      groups.push(group);
    }
    group.items.push(item);
  }
  return groups.map(group => ({
    ...group,
    sources: group.items.length,
    providers: [...new Set(group.items.map(item => item.provider))],
    urls: [...new Set(group.items.map(item => item.url))]
  }));
}

function compareClaims(claims) {
  if (!Array.isArray(claims)) throw new TypeError('Se esperaba una lista de afirmaciones explícitas.');
  const buckets = new Map();
  for (const claim of claims) {
    if (!claim || typeof claim !== 'object' || Array.isArray(claim)) continue;
    const subject = clean(claim.subject, 200);
    const predicate = clean(claim.predicate, 200);
    const value = clean(claim.value, 300);
    if (!subject || !predicate || !value) continue;
    const key = `${normalizedKey(subject)}::${normalizedKey(predicate)}`;
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push({
      subject,
      predicate,
      value,
      normalizedValue: normalizedKey(value),
      evidenceId: clean(claim.evidenceId, 100) || null,
      sourceUrl: canonicalUrl(claim.sourceUrl)
    });
  }
  return [...buckets.values()].map(rows => {
    const values = [...new Set(rows.map(row => row.normalizedValue))];
    return {
      subject: rows[0].subject,
      predicate: rows[0].predicate,
      status: values.length > 1 ? 'conflicting_evidence' : rows.length > 1 ? 'repeated_claim' : 'single_claim',
      values: [...new Set(rows.map(row => row.value))],
      claims: rows,
      warning: values.length > 1
        ? 'Las afirmaciones explícitas discrepan; no se determina automáticamente cuál es verdadera.'
        : rows.length > 1
          ? 'La repetición no constituye verificación independiente.'
          : 'Una sola afirmación no basta para establecer veracidad.'
    };
  });
}

function buildEvidenceReport(items, claims = []) {
  const evidence = normalizeEvidence(items);
  return {
    status: evidence.length ? 'evidence_available' : 'no_usable_evidence',
    evidence,
    groups: groupSimilarEvidence(evidence),
    claimAnalysis: compareClaims(claims),
    policy: {
      externalContent: 'untrusted',
      automaticTruthDecision: false,
      automaticTraining: false,
      note: 'Los fragmentos y metadatos orientan la revisión; no prueban por sí solos la verdad ni autorizan entrenamiento.'
    }
  };
}

module.exports = {
  canonicalUrl,
  normalizeEvidence,
  groupSimilarEvidence,
  compareClaims,
  buildEvidenceReport
};
