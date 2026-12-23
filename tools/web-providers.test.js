'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createCrossrefSearchProvider } = require('../src/web/crossref-provider');
const { createFederatedSearchProvider } = require('../src/web/federated-provider');

function response({ status = 200, json } = {}) {
  return { ok: status >= 200 && status < 300, status, json: async () => json };
}

test('Crossref provider queries the official HTTPS API and normalizes scholarly metadata', async () => {
  let requested;
  let headers;
  const provider = createCrossrefSearchProvider({
    fetchImpl: async (url, options) => {
      requested = new URL(url);
      headers = options.headers;
      return response({ json: { message: { items: [{
        DOI: '10.1234/example.1',
        title: ['Natural language in online conversations'],
        type: 'journal-article',
        publisher: 'Example Press',
        published: { 'date-parts': [[2025, 4, 3]] },
        URL: 'https://doi.org/10.1234/example.1',
        author: [{ given: 'Ana', family: 'Pérez' }]
      }] } } });
    }
  });
  const rows = await provider.search('natural language', { limit: 30 });
  assert.equal(requested.hostname, 'api.crossref.org');
  assert.equal(requested.searchParams.get('rows'), '10');
  assert.match(headers['user-agent'], /Nova-Alert1/);
  assert.equal(rows[0].publishedAt, '2025-04-03');
  assert.equal(rows[0].doi, '10.1234/example.1');
  assert.equal(rows[0].url, 'https://doi.org/10.1234/example.1');
  assert.equal(rows[0].sourceType, 'bibliographic_metadata');
  assert.match(rows[0].snippet, /Ana Pérez/);
  assert.ok(!('abstract' in rows[0]));
});

test('Crossref provider rejects empty and oversized queries', async () => {
  const provider = createCrossrefSearchProvider({ fetchImpl: async () => response({ json: { message: { items: [] } } }) });
  await assert.rejects(provider.search('  '), /vacía/);
  await assert.rejects(provider.search('x'.repeat(301)), /300/);
});

test('Crossref provider only accepts its official endpoint', () => {
  assert.throws(() => createCrossrefSearchProvider({ endpoint: 'http://api.crossref.org/works' }), /https/);
  assert.throws(() => createCrossrefSearchProvider({ endpoint: 'https://evil.test/works' }), /Crossref/);
  assert.throws(() => createCrossrefSearchProvider({ endpoint: 'https://api.crossref.org/members' }), /Crossref/);
});

test('Crossref provider rejects malformed API responses and HTTP errors', async () => {
  const malformed = createCrossrefSearchProvider({ fetchImpl: async () => response({ json: { message: {} } }) });
  await assert.rejects(malformed.search('query'), /formato esperado/);
  const failing = createCrossrefSearchProvider({ fetchImpl: async () => response({ status: 429, json: {} }) });
  await assert.rejects(failing.search('query'), /HTTP 429/);
});

test('federated search combines providers, deduplicates URLs and caps results', async () => {
  const provider = createFederatedSearchProvider([
    { id: 'one', search: async () => [{ title: 'A', url: 'https://example.org/a', provider: 'one' }, { title: 'B', url: 'https://example.org/b' }] },
    { id: 'two', search: async () => [{ title: 'A duplicate', url: 'https://example.org/a/' }, { title: 'C', url: 'https://example.org/c' }] }
  ], { maxResults: 2 });
  const rows = await provider.search('q');
  assert.equal(rows.length, 2);
  assert.deepEqual(rows.map(row => row.title), ['A', 'B']);
});

test('federated search tolerates one provider failure and reports it in detailed mode', async () => {
  const provider = createFederatedSearchProvider([
    { id: 'broken', search: async () => { throw new Error('temporarily unavailable'); } },
    { id: 'healthy', search: async () => [{ title: 'Result', url: 'https://example.org/result' }] }
  ]);
  const detailed = await provider.searchDetailed('q');
  assert.equal(detailed.results.length, 1);
  assert.equal(detailed.errors[0].provider, 'broken');
  assert.match(detailed.errors[0].message, /temporarily unavailable/);
});

test('federated provider ignores malformed rows and rejects invalid configuration', async () => {
  assert.throws(() => createFederatedSearchProvider([]), /lista de proveedores/);
  const provider = createFederatedSearchProvider([{ id: 'odd', search: async () => [{ title: 'no url' }, { title: 'bad', url: 'javascript:alert(1)' }] }]);
  assert.deepEqual(await provider.search('q'), []);
});
