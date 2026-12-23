'use strict';

const ALLOWED_LICENSES = new Set(['CC0-1.0', 'CC-BY-4.0', 'CC-BY-SA-4.0', 'PUBLIC-DOMAIN']);
const ALLOWED_METHODS = new Set(['official_api', 'licensed_dataset', 'user_provided']);
const EMAIL = /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/i;
const PHONE = /(?:\+?\d[\d\s().-]{7,}\d)/;

function normalizeText(value) {
  return String(value ?? '').normalize('NFKC').replace(/\s+/g, ' ').trim();
}

function curatePublicText(record) {
  const reject = reason => ({ accepted: false, reason });
  if (!record || typeof record !== 'object' || Array.isArray(record)) return reject('invalid_record');
  if (record.isPublic !== true) return reject('not_explicitly_public');
  if (!ALLOWED_METHODS.has(record.collectionMethod)) return reject('collection_method_not_approved');
  if (record.termsReviewed !== true) return reject('source_terms_not_reviewed');
  if (!ALLOWED_LICENSES.has(record.license)) return reject('license_not_approved');
  let url;
  try { url = new URL(record.sourceUrl); } catch { return reject('invalid_source_url'); }
  if (url.protocol !== 'https:' || url.username || url.password) return reject('source_url_not_safe');
  const text = normalizeText(record.text);
  if (text.length < 20 || text.length > 2_000) return reject('text_length_out_of_range');
  if (EMAIL.test(text)) return reject('possible_personal_email');
  if (PHONE.test(text)) return reject('possible_personal_phone');
  return {
    accepted: true,
    item: {
      text,
      sourceUrl: url.toString(),
      sourceId: String(record.sourceId ?? '').slice(0, 120),
      license: record.license,
      collectionMethod: record.collectionMethod,
      collectedAt: record.collectedAt || null,
      language: String(record.language || 'und').slice(0, 12)
    }
  };
}

function curateBatch(records) {
  if (!Array.isArray(records)) throw new TypeError('Se esperaba una lista de registros.');
  const seen = new Set();
  const accepted = [];
  const rejected = [];
  for (const record of records) {
    const result = curatePublicText(record);
    if (!result.accepted) {
      rejected.push({ sourceId: String(record?.sourceId ?? ''), reason: result.reason });
      continue;
    }
    const key = normalizeText(result.item.text).toLocaleLowerCase();
    if (seen.has(key)) {
      rejected.push({ sourceId: result.item.sourceId, reason: 'duplicate_text' });
      continue;
    }
    seen.add(key);
    accepted.push(result.item);
  }
  return { accepted, rejected, stats: { input: records.length, accepted: accepted.length, rejected: rejected.length } };
}

module.exports = { ALLOWED_LICENSES, ALLOWED_METHODS, normalizeText, curatePublicText, curateBatch };
