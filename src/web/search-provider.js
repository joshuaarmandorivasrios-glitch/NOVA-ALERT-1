'use strict';

const DEFAULT_ENDPOINT = 'https://es.wikipedia.org/w/api.php';

function cleanSnippet(value) {
  return String(value ?? '')
    .replace(/<[^>]*>/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#039;|&apos;/g, "'")
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 700);
}

function createWikipediaSearchProvider({ fetchImpl = globalThis.fetch, endpoint = DEFAULT_ENDPOINT, userAgent = 'Nova-Alert1/0.1 (MediaWiki public search)' } = {}) {
  if (typeof fetchImpl !== 'function') throw new TypeError('Se necesita una función fetch.');
  const base = new URL(endpoint);
  if (base.protocol !== 'https:' || !['es.wikipedia.org', 'en.wikipedia.org'].includes(base.hostname)) {
    throw new Error('El proveedor inicial solo admite la API oficial de Wikipedia en HTTPS.');
  }

  return {
    id: 'wikipedia-mediawiki',
    async search(query, { limit = 5, signal } = {}) {
      const q = String(query ?? '').trim();
      if (!q) throw new TypeError('La búsqueda no puede estar vacía.');
      if (q.length > 300) throw new RangeError('La búsqueda supera 300 caracteres.');
      const count = Math.max(1, Math.min(10, Number.isInteger(limit) ? limit : 5));
      const url = new URL(base);
      url.search = new URLSearchParams({
        action: 'query',
        list: 'search',
        srsearch: q,
        srlimit: String(count),
        srprop: 'snippet|timestamp',
        format: 'json',
        formatversion: '2'
      }).toString();

      const response = await fetchImpl(url, {
        method: 'GET',
        headers: { accept: 'application/json', 'user-agent': userAgent },
        redirect: 'error',
        signal
      });
      if (!response.ok) throw new Error('El proveedor de búsqueda respondió HTTP ' + response.status + '.');
      const payload = await response.json();
      const rows = payload?.query?.search;
      if (!Array.isArray(rows)) throw new Error('La respuesta del proveedor no tiene el formato esperado.');

      return rows.map(row => {
        const title = String(row.title ?? '').trim();
        return {
          title,
          url: 'https://' + base.hostname + '/wiki/' + encodeURIComponent(title.replace(/ /g, '_')),
          snippet: cleanSnippet(row.snippet),
          publishedAt: row.timestamp ?? null,
          provider: 'wikipedia-mediawiki'
        };
      }).filter(row => row.title && row.url);
    }
  };
}

module.exports = { createWikipediaSearchProvider, cleanSnippet };
