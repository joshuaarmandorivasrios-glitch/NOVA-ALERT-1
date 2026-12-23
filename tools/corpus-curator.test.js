'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { curatePublicText, curateBatch } = require('../src/web/corpus-curator');

const valid = overrides => ({
  sourceId: 'sample-1',
  sourceUrl: 'https://example.org/public/post/1',
  isPublic: true,
  collectionMethod: 'official_api',
  termsReviewed: true,
  license: 'CC-BY-4.0',
  language: 'es',
  collectedAt: '2026-12-23T00:00:00.000Z',
  text: 'La gente suele expresarse de distintas maneras cuando conversa en línea.',
  ...overrides
});

test('accepts public text with reviewed terms and an approved license', () => {
  const result = curatePublicText(valid());
  assert.equal(result.accepted, true);
  assert.equal(result.item.license, 'CC-BY-4.0');
  assert.match(result.item.text, /conversa en línea/);
});

test('rejects content that is not explicitly public', () => {
  assert.equal(curatePublicText(valid({ isPublic: false })).reason, 'not_explicitly_public');
});

test('rejects scraping and unapproved collection methods', () => {
  assert.equal(curatePublicText(valid({ collectionMethod: 'web_scraping' })).reason, 'collection_method_not_approved');
});

test('requires source terms review and a reusable license', () => {
  assert.equal(curatePublicText(valid({ termsReviewed: false })).reason, 'source_terms_not_reviewed');
  assert.equal(curatePublicText(valid({ license: 'ALL_RIGHTS_RESERVED' })).reason, 'license_not_approved');
});

test('rejects non-HTTPS and credential-bearing source URLs', () => {
  assert.equal(curatePublicText(valid({ sourceUrl: 'http://example.org/post' })).reason, 'source_url_not_safe');
  assert.equal(curatePublicText(valid({ sourceUrl: 'https://user:pass@example.org/post' })).reason, 'source_url_not_safe');
});

test('rejects likely personal contact details', () => {
  assert.equal(curatePublicText(valid({ text: 'Puedes escribirme a persona@example.com para hablar de esto.' })).reason, 'possible_personal_email');
  assert.equal(curatePublicText(valid({ text: 'Llama al +504 9999 1234 para hablar de esto.' })).reason, 'possible_personal_phone');
});

test('batch curator removes duplicates and reports rejection reasons', () => {
  const result = curateBatch([valid(), valid({ sourceId: 'sample-2' }), valid({ sourceId: 'sample-3', license: 'UNKNOWN' })]);
  assert.deepEqual(result.stats, { input: 3, accepted: 1, rejected: 2 });
  assert.equal(result.rejected[0].reason, 'duplicate_text');
  assert.equal(result.rejected[1].reason, 'license_not_approved');
});

test('rejects short or oversized text and malformed batches', () => {
  assert.equal(curatePublicText(valid({ text: 'Muy corto.' })).reason, 'text_length_out_of_range');
  assert.equal(curatePublicText(valid({ text: 'x'.repeat(2001) })).reason, 'text_length_out_of_range');
  assert.throws(() => curateBatch({}), /lista de registros/);
});
