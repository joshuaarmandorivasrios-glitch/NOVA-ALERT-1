'use strict';

const DEFAULT_ENDPOINT = 'https://api.crossref.org/works';

function clean(value, max = 500) {
  return String(value ?? '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
}

function createCrossrefSearchProvider({ fetchImpl = globalThis.fetch, endpoint = DEFAULT_ENDPOINT, userAgent = 'Nova-Alert1/0.1 (Crossref public metadata search)' } = {}) {
  if (typeof fetchImpl !== 'function') throw new TypeError('Se necesita una función fetch.');
  const base = new URL(endpoint);
  if (base.protocol !== 'https:' || base.hostname !== 'api.crossref.org' || base.pathname.replace(/\/$/, '') !== '/works' || base.username || base.password) {
    throw new Error('El proveedor Crossref solo admite https://api.crossref.org/works.');
  }

  return {
    id: 'crossref',
    async search(query, { limit = 5, signal } = {}) {
      const q = String(query ?? '').trim();
      if (!q) throw new TypeError('La búsqueda no puede estar vacía.');
      if (q.length > 300) throw new RangeError('La búsqueda supera 300 caracteres.');
      const count = Math.max(1, Math.min(10, Number.isInteger(limit) ? limit : 5));
      const url = new URL(base);
      url.search = new URLSearchParams({ query: q, rows: String(count), select: 'DOI,title,type,publisher,published,URL,author' }).toString();
      const response = await fetchImpl(url, {
        method: 'GET',
        headers: { accept: 'application/json', 'user-agent': userAgent },
        redirect: 'error',
        signal
      });
      if (!response.ok) throw new Error('Crossref respondió HTTP ' + response.status + '.');
      const payload = await response.json();
      const rows = payload?.message?.items;
      if (!Array.isArray(rows)) throw new Error('La respuesta de Crossref no tiene el formato esperado.');

      return rows.map(row => {
        const title = clean(Array.isArray(row.title) ? row.title[0] : row.title, 300);
        const doi = clean(row.DOI, 200);
        const dateParts = row.published?.['date-parts']?.[0];
        const publishedAt = Array.isArray(dateParts) ? dateParts.map((part, index) => index === 0 ? String(part).padStart(4, '0') : String(part).padStart(2, '0')).join('-') : null;
        const authors = Array.isArray(row.author) ? row.author.slice(0, 5).map(author => clean([author.given, author.family].filter(Boolean).join(' '), 100)).filter(Boolean) : [];
        return {
          title,
          url: doi ? 'https://doi.org/' + doi.split('/').map(encodeURIComponent).join('/') : clean(row.URL, 500),
          snippet: [row.type, row.publisher, authors.length ? 'Autores: ' + authors.join(', ') : ''].filter(Boolean).join(' · ').slice(0, 500),
          publishedAt,
          provider: 'crossref',
          sourceType: 'bibliographic_metadata',
          doi: doi || null
        };
      }).filter(row => row.title && /^https:\/\/(doi\.org|api\.crossref\.org)\//.test(row.url));
    }
  };
}

module.exports = { createCrossrefSearchProvider };
