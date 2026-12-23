'use strict';

const { createWikipediaSearchProvider } = require('../src/web/search-provider');
const { createCrossrefSearchProvider } = require('../src/web/crossref-provider');

async function main() {
  const timeout = AbortSignal.timeout(12_000);
  const query = 'inteligencia artificial';
  const providers = [
    createWikipediaSearchProvider(),
    createCrossrefSearchProvider()
  ];
  const reports = [];
  for (const provider of providers) {
    const results = await provider.search(query, { limit: 3, signal: timeout });
    if (!Array.isArray(results) || results.length === 0) {
      throw new Error(provider.id + ' no devolvió resultados para la consulta de prueba.');
    }
    for (const result of results) {
      const url = new URL(result.url);
      if (url.protocol !== 'https:') throw new Error(provider.id + ' devolvió una URL no HTTPS.');
    }
    reports.push({
      provider: provider.id,
      count: results.length,
      examples: results.slice(0, 3).map(item => ({
        title: item.title,
        url: item.url,
        sourceType: item.sourceType || 'web_page'
      }))
    });
  }
  process.stdout.write(JSON.stringify({ status: 'ok', query, reports }, null, 2) + '\n');
}

main().catch(error => {
  process.stderr.write('WEB_LIVE_SMOKE_FAILED: ' + String(error?.message || error) + '\n');
  process.exitCode = 1;
});
