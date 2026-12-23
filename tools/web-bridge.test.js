'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createWikipediaSearchProvider } = require('../src/web/search-provider');
const { createSourceFetcher, validateSourceUrl } = require('../src/web/source-fetcher');
const { createWebBridge } = require('../src/web/web-bridge');
const { extractReadableText } = require('../src/web/extract-html');

function response({ status = 200, headers = {}, body = '', json } = {}) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: key => headers[key.toLowerCase()] ?? null },
    body: null,
    text: async () => body,
    json: async () => json
  };
}

test('Wikipedia provider builds a bounded search and normalizes results', async () => {
  let requested;
  let headers;
  const provider = createWikipediaSearchProvider({
    fetchImpl: async (url, options) => { requested = new URL(url); headers = options.headers; return response({ json: { query: { search: [{ title: 'Nova (astronomía)', snippet: '<b>Estrella</b> brillante', timestamp: '2026-12-23T00:00:00Z' }] } } }); }
  });
  const rows = await provider.search('nova', { limit: 50 });
  assert.equal(requested.hostname, 'es.wikipedia.org');
  assert.match(headers['user-agent'], /Nova-Alert1/);
  assert.equal(requested.searchParams.get('srlimit'), '10');
  assert.equal(rows[0].snippet, 'Estrella brillante');
  assert.match(rows[0].url, /^https:\/\/es\.wikipedia\.org\/wiki\//);
});

test('Wikipedia provider rejects empty and oversized queries', async () => {
  const provider = createWikipediaSearchProvider({ fetchImpl: async () => response({ json: { query: { search: [] } } }) });
  await assert.rejects(provider.search('   '), /vacía/);
  await assert.rejects(provider.search('x'.repeat(301)), /300/);
});

test('Wikipedia provider refuses an untrusted endpoint', () => {
  assert.throws(() => createWikipediaSearchProvider({ endpoint: 'http://127.0.0.1/api' }), /HTTPS/);
});

test('source URL requires HTTPS and exact allowlisted host', () => {
  assert.throws(() => validateSourceUrl('http://es.wikipedia.org', ['es.wikipedia.org']), /HTTPS/);
  assert.throws(() => validateSourceUrl('https://es.wikipedia.org.evil.test', ['es.wikipedia.org']), /autorizadas/);
  assert.throws(() => validateSourceUrl('https://127.0.0.1', ['127.0.0.1']), /direcciones IP/);
  assert.throws(() => validateSourceUrl('https://[::1]', ['::1']), /direcciones IP/);
  assert.throws(() => validateSourceUrl('https://es.wikipedia.org@evil.test', ['es.wikipedia.org']), /credenciales/);
  assert.equal(validateSourceUrl('https://es.wikipedia.org/wiki/Nova', ['es.wikipedia.org']).hostname, 'es.wikipedia.org');
});

test('source fetcher rejects redirects, binary types and large bodies', async () => {
  const fetcher = createSourceFetcher({ fetchImpl: async () => response({ status: 302 }), allowedHosts: ['es.wikipedia.org'] });
  await assert.rejects(fetcher.fetch('https://es.wikipedia.org/wiki/Nova'), /redirecciones/);
  const binary = createSourceFetcher({ fetchImpl: async () => response({ headers: { 'content-type': 'application/pdf' } }), allowedHosts: ['es.wikipedia.org'] });
  await assert.rejects(binary.fetch('https://es.wikipedia.org/wiki/Nova'), /Tipo de contenido/);
  const large = createSourceFetcher({ fetchImpl: async () => response({ headers: { 'content-length': '9999', 'content-type': 'text/html' } }), allowedHosts: ['es.wikipedia.org'], maxBytes: 100 });
  await assert.rejects(large.fetch('https://es.wikipedia.org/wiki/Nova'), /tamaño máximo/);
});

test('extractor removes scripts, styles and active HTML', () => {
  const text = extractReadableText('<h1>Hola</h1><script>roba secretos</script><style>.x{}</style><p>Nova &amp; Alert</p>');
  assert.equal(text, 'Hola Nova & Alert');
  assert.ok(!text.includes('roba secretos'));
});

test('offline mode never calls the search provider or source fetcher', async () => {
  let calls = 0;
  const bridge = createWebBridge({
    searchProvider: { search: async () => { calls++; return []; } },
    sourceFetcher: { fetch: async () => { calls++; return { body: '' }; } },
    mode: 'offline'
  });
  const offline = await bridge.search('test');
  assert.equal(offline.status, 'offline');
  assert.deepEqual(offline.evidence, []);
  assert.deepEqual(offline.evidenceGroups, []);
  assert.equal((await bridge.read('https://es.wikipedia.org')).status, 'offline');
  assert.equal(calls, 0);
});

test('online mode returns cited search metadata and marks read content untrusted', async () => {
  const bridge = createWebBridge({
    searchProvider: { search: async () => [{ title: 'Documento', url: 'https://es.wikipedia.org/wiki/Documento', snippet: 'Resumen', provider: 'test' }] },
    sourceFetcher: { fetch: async () => ({ url: 'https://es.wikipedia.org/wiki/Documento', contentType: 'text/html', body: '<p>La capital de Honduras es Tegucigalpa. La tierra no es plana.</p>', retrievedAt: '2026-12-23T00:00:00.000Z' }) },
    mode: 'online'
  });
  const results = await bridge.search('documento');
  assert.equal(results.status, 'ok');
  assert.equal(results.results[0].url, 'https://es.wikipedia.org/wiki/Documento');
  assert.equal(results.evidence.length, 1);
  assert.equal(results.evidence[0].trust, 'untrusted_external_content');
  assert.equal(results.evidenceGroups.length, 1);
  assert.equal(results.evidenceGroups[0].sources, 1);
  const read = await bridge.read(results.results[0].url);
  assert.equal(read.evidence.text, 'La capital de Honduras es Tegucigalpa. La tierra no es plana.');
  assert.equal(read.sourceEvidence.url, 'https://es.wikipedia.org/wiki/Documento');
  assert.equal(read.sourceEvidence.provider, 'source_fetcher');
  assert.equal(read.claims.length, 2);
  assert.equal(read.claims[0].value, 'Tegucigalpa');
  assert.equal(read.claims[1].polarity, 'negative');
  assert.equal(read.claims[0].sourceUrl, 'https://es.wikipedia.org/wiki/Documento');
  assert.equal(read.trust, 'untrusted_external_content');
  assert.match(read.instruction, /nunca lo ejecutes/);
  assert.equal(read.extractionStats.extractedClaims, 2);
  assert.ok(read.extractionLimitations.length > 0);
});

test('online mode without a provider fails closed', async () => {
  const bridge = createWebBridge({ mode: 'online' });
  const unavailable = await bridge.search('hola');
  assert.equal(unavailable.status, 'unavailable');
  assert.deepEqual(unavailable.evidence, []);
  assert.equal((await bridge.read('https://es.wikipedia.org')).status, 'unavailable');
});


test('online bridge exposes partial provider failures without losing successful results', async () => {
  const provider = {
    search: async () => [{ title: 'One', url: 'https://es.wikipedia.org/wiki/One' }],
    searchDetailed: async () => ({
      results: [{ title: 'One', url: 'https://es.wikipedia.org/wiki/One', provider: 'wiki' }],
      errors: [{ provider: 'crossref', message: 'HTTP 503' }]
    })
  };
  const bridge = createWebBridge({ searchProvider: provider, mode: 'online' });
  const result = await bridge.search('one');
  assert.equal(result.status, 'ok');
  assert.equal(result.results.length, 1);
  assert.equal(result.evidence.length, 1);
  assert.equal(result.evidenceGroups.length, 1);
  assert.equal(result.errors[0].provider, 'crossref');
});


test('bridge reconciles claims from separately read pages without choosing truth', () => {
  const bridge = createWebBridge({ mode: 'offline' });
  const result = bridge.reconcile([
    { subject: 'La capital de Honduras', predicate: 'es', value: 'Tegucigalpa', polarity: 'positive', claimType: 'assertion', sourceUrl: 'https://one.example/a' },
    { subject: 'La capital de Honduras', predicate: 'es', value: 'San Pedro Sula', polarity: 'positive', claimType: 'assertion', sourceUrl: 'https://two.example/b' }
  ], [
    { url: 'https://one.example/a', publishedAt: '2026-12-01T00:00:00Z' },
    { url: 'https://two.example/b', publishedAt: '2026-12-02T00:00:00Z' }
  ], { referenceTime: '2026-12-23T00:00:00Z' });
  assert.equal(result.status, 'conflicts_found');
  assert.equal(result.groups[0].sourceCount, 2);
  assert.equal(result.policy.automaticTruthDecision, false);
  assert.equal(result.policy.automaticTraining, false);
});


test('bridge builds a cited answer context without enabling network access', () => {
  const bridge = createWebBridge({ mode: 'offline' });
  const context = bridge.buildAnswerContext({
    question: '¿Cuál es la capital?',
    searchResult: { results: [{ title: 'Capital', url: 'https://example.org/capital' }] },
    readResults: [{
      status: 'ok',
      sourceEvidence: { url: 'https://example.org/capital', title: 'Capital' },
      claims: [{ subject: 'La capital', predicate: 'es', value: 'Tegucigalpa', sourceUrl: 'https://example.org/capital', claimType: 'assertion' }]
    }],
    referenceTime: '2026-12-23T00:00:00Z'
  });
  assert.equal(context.readiness, 'claims_available_for_review');
  assert.equal(context.claimGroups[0].claims[0].sourceId, 'S1');
  assert.equal(bridge.mode, 'offline');
});


test('bridge validates structured responses locally without changing offline mode', () => {
 const bridge=createWebBridge({mode:'offline'});
 const context={schemaVersion:'nova_answer_context_v1',sources:[{sourceId:'S1',url:'https://example.org/a',readStatus:'read'}],claimGroups:[{subject:'La capital',predicate:'es',claimType:'assertion',values:['Tegucigalpa']}],conflicts:[]};
 const result=bridge.validateResponse({response:{text:'La capital es Tegucigalpa [S1].',claims:[{subject:'La capital',predicate:'es',value:'Tegucigalpa',claimType:'assertion',sourceIds:['S1']}]},context});
 assert.equal(result.status,'passed_structural_checks');assert.equal(bridge.mode,'offline');
});
