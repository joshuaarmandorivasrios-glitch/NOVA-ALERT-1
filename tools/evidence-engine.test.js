'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const {
  canonicalUrl,
  normalizeEvidence,
  groupSimilarEvidence,
  compareClaims,
  buildEvidenceReport
} = require('../src/web/evidence-engine');

test('canonical URL only accepts HTTPS and removes tracking noise', () => {
  assert.equal(canonicalUrl('https://example.org/story/?utm_source=x#part'), 'https://example.org/story');
  assert.equal(canonicalUrl('http://example.org/story'), null);
  assert.equal(canonicalUrl('https://user:pass@example.org/story'), null);
});

test('normalizes evidence metadata and preserves provenance and unknown dates', () => {
  const rows = normalizeEvidence([
    { title: '  Investigación   pública ', url: 'https://example.org/a?utm_campaign=test', provider: 'demo', publishedAt: 'not-a-date' },
    { title: 'Unsafe', url: 'javascript:alert(1)' },
    null
  ]);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].title, 'Investigación pública');
  assert.equal(rows[0].url, 'https://example.org/a');
  assert.equal(rows[0].provider, 'demo');
  assert.equal(rows[0].publishedAt, null);
  assert.equal(rows[0].trust, 'untrusted_external_content');
});

test('bibliographic records remain metadata-only', () => {
  const [row] = normalizeEvidence([{
    title: 'Paper', url: 'https://doi.org/10.1234/paper',
    sourceType: 'bibliographic_metadata', doi: '10.1234/paper'
  }]);
  assert.equal(row.contentKind, 'metadata_only');
  assert.equal(row.doi, '10.1234/paper');
});

test('groups exact URLs and conservative near-duplicate title plus snippet', () => {
  const rows = normalizeEvidence([
    { title: 'Cómo funciona el aprendizaje automático', snippet: 'Los modelos aprenden patrones de datos.', url: 'https://one.example/a', provider: 'one' },
    { title: 'Cómo funciona el aprendizaje automático', snippet: 'Los modelos aprenden patrones de datos.', url: 'https://two.example/a', provider: 'two' },
    { title: 'Receta de pan casero', snippet: 'Harina, agua y levadura.', url: 'https://three.example/a', provider: 'three' },
    { title: 'Otra URL misma fuente', url: 'https://one.example/a?utm_source=feed', provider: 'four' }
  ]);
  const groups = groupSimilarEvidence(rows);
  assert.equal(groups.length, 2);
  assert.equal(groups[0].sources, 3);
  assert.deepEqual(groups[0].providers, ['one', 'two', 'four']);
});

test('claim comparison flags explicit differing values without choosing truth', () => {
  const report = compareClaims([
    { subject: 'La capital', predicate: 'de Honduras', value: 'Tegucigalpa', sourceUrl: 'https://a.example' },
    { subject: 'La capital', predicate: 'de Honduras', value: 'San Pedro Sula', sourceUrl: 'https://b.example' }
  ]);
  assert.equal(report.length, 1);
  assert.equal(report[0].status, 'conflicting_evidence');
  assert.match(report[0].warning, /no se determina automáticamente/);
});

test('repeated claims are not presented as independent verification', () => {
  const [result] = compareClaims([
    { subject: 'X', predicate: 'estado', value: 'activo' },
    { subject: 'X', predicate: 'estado', value: 'Activo' }
  ]);
  assert.equal(result.status, 'repeated_claim');
  assert.match(result.warning, /no constituye verificación independiente/);
});

test('different predicates are not compared and incomplete claims are ignored', () => {
  const result = compareClaims([
    { subject: 'X', predicate: 'color', value: 'rojo' },
    { subject: 'X', predicate: 'tamaño', value: 'grande' },
    { subject: 'X', predicate: '', value: 'vacío' }
  ]);
  assert.equal(result.length, 2);
  assert.ok(result.every(row => row.status === 'single_claim'));
});

test('report retains evidence, groups and explicit uncertainty policy', () => {
  const report = buildEvidenceReport([
    { title: 'Fuente A', url: 'https://a.example', snippet: 'Texto' }
  ]);
  assert.equal(report.status, 'evidence_available');
  assert.equal(report.groups.length, 1);
  assert.equal(report.policy.automaticTruthDecision, false);
  assert.equal(report.policy.automaticTraining, false);
  assert.equal(buildEvidenceReport([]).status, 'no_usable_evidence');
});

test('rejects invalid input containers rather than silently guessing', () => {
  assert.throws(() => normalizeEvidence({}), /lista de evidencias/);
  assert.throws(() => compareClaims({}), /lista de afirmaciones/);
});
