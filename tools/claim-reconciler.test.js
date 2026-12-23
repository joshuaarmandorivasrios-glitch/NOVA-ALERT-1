'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { reconcileClaims, classifyRecency, normalizeTemporalContext } = require('../src/web/claim-reconciler');

const claim = (overrides = {}) => ({
  subject: 'La capital de Honduras',
  predicate: 'es',
  value: 'Tegucigalpa',
  polarity: 'positive',
  claimType: 'assertion',
  temporalMarkers: [],
  sourceUrl: 'https://source-one.example/article',
  reviewRequired: true,
  ...overrides
});

test('detects incompatible values for the same subject, predicate and context', () => {
  const result = reconcileClaims([
    claim(),
    claim({ value: 'San Pedro Sula', sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.status, 'conflicts_found');
  assert.equal(result.groups.length, 1);
  assert.equal(result.groups[0].status, 'conflicting_evidence');
  assert.deepEqual(result.groups[0].values, ['Tegucigalpa', 'San Pedro Sula']);
});

test('detects polarity conflict even when the value text is identical', () => {
  const result = reconcileClaims([
    claim(),
    claim({ polarity: 'negative', sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.groups[0].status, 'conflicting_evidence');
  assert.deepEqual(result.groups[0].polarities, ['positive', 'negative']);
});

test('does not compare opinions with factual assertions', () => {
  const result = reconcileClaims([
    claim(),
    claim({ claimType: 'opinion', value: 'Tegucigalpa' })
  ]);
  assert.equal(result.groups.length, 2);
  assert.ok(result.groups.every(group => group.status === 'single_claim'));
});

test('keeps different explicit time contexts in separate groups', () => {
  const result = reconcileClaims([
    claim({ temporalMarkers: ['en 2020'] }),
    claim({ value: 'San Pedro Sula', temporalMarkers: ['en 2024'], sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.groups.length, 2);
  assert.ok(result.groups.every(group => group.status === 'single_claim'));
});

test('does not merge unspecified time with an explicit date', () => {
  const result = reconcileClaims([
    claim(),
    claim({ temporalMarkers: ['actualmente'], value: 'San Pedro Sula', sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.groups.length, 2);
});

test('normalizes temporal markers without losing the original values in claims', () => {
  const result = reconcileClaims([
    claim({ temporalMarkers: ['En 2024', '  actualmente '] }),
    claim({ temporalMarkers: ['actualmente', 'en 2024'], sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.groups.length, 1);
  assert.equal(result.groups[0].status, 'repeated_claim');
  assert.deepEqual(result.groups[0].claims[0].temporalMarkers, ['En 2024', 'actualmente']);
});

test('retains attribution and source provenance on every reconciled claim', () => {
  const result = reconcileClaims([
    claim({ attribution: 'la OMS', sourceUrl: 'https://source-one.example/article' })
  ]);
  assert.equal(result.groups[0].claims[0].attribution, 'la OMS');
  assert.equal(result.groups[0].claims[0].sourceUrl, 'https://source-one.example/article');
  assert.equal(result.groups[0].claims[0].reviewRequired, true);
  assert.equal(result.groups[0].claims[0].trust, 'untrusted_external_content');
});

test('joins publication metadata and classifies recency without asserting accuracy', () => {
  const result = reconcileClaims([
    claim({ sourceUrl: 'https://source-one.example/article' })
  ], [{
    url: 'https://source-one.example/article?utm_source=test',
    title: 'Fuente principal',
    provider: 'provider-a',
    publishedAt: '2026-12-01T00:00:00Z',
    retrievedAt: '2026-12-23T00:00:00Z'
  }], { referenceTime: '2026-12-23T00:00:00Z' });
  const row = result.groups[0].claims[0];
  assert.equal(row.source.title, 'Fuente principal');
  assert.equal(row.source.provider, 'provider-a');
  assert.equal(row.recency.category, 'recent');
  assert.equal(row.recency.ageDays, 22);
  assert.match(result.policy.recencyMeaning, /freshness does not establish accuracy/);
});

test('unknown publication dates stay unknown', () => {
  const [group] = reconcileClaims([claim()], [{ url: 'https://source-one.example/article' }]).groups;
  assert.equal(group.claims[0].recency.category, 'unknown');
  assert.equal(group.recencySummary.oldestAgeDays, null);
});

test('classifies old, aging and future-dated sources', () => {
  const ref = '2026-12-23T00:00:00Z';
  assert.equal(classifyRecency('2026-12-22T00:00:00Z', ref).category, 'recent');
  assert.equal(classifyRecency('2026-01-01T00:00:00Z', ref).category, 'aging');
  assert.equal(classifyRecency('2024-01-01T00:00:00Z', ref).category, 'old');
  assert.equal(classifyRecency('2027-01-01T00:00:00Z', ref).category, 'future_dated');
});

test('counts unique canonical URLs but does not call them independent sources', () => {
  const result = reconcileClaims([
    claim(),
    claim({ sourceUrl: 'https://source-one.example/article?utm_medium=x' }),
    claim({ sourceUrl: 'https://source-two.example/article' })
  ]);
  assert.equal(result.groups[0].sourceCount, 2);
  assert.match(result.policy.sourceCountMeaning, /not proof of independent reporting/);
});

test('keeps incomplete or invalid claims out of comparison', () => {
  const result = reconcileClaims([null, { subject: 'Only subject' }, claim()]);
  assert.equal(result.ungrouped.length, 2);
  assert.equal(result.groups.length, 1);
});

test('rejects non-array inputs and excessive claim batches', () => {
  assert.throws(() => reconcileClaims(null), /lista de afirmaciones/);
  assert.throws(() => reconcileClaims([], null), /lista de fuentes/);
  assert.throws(() => reconcileClaims(Array(1_001).fill(claim())), /Demasiadas/);
});

test('reports no comparable claims without fabricating evidence', () => {
  const result = reconcileClaims([]);
  assert.equal(result.status, 'no_comparable_claims');
  assert.deepEqual(result.groups, []);
  assert.equal(result.policy.automaticTruthDecision, false);
  assert.equal(result.policy.automaticTraining, false);
});

test('normalizes temporal context deterministically', () => {
  assert.deepEqual(normalizeTemporalContext(['En 2024', ' en 2024 ', 'HOY']), ['en 2024', 'hoy']);
});
