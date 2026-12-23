'use strict';

function createFederatedSearchProvider(providers, { maxResults = 10 } = {}) {
  if (!Array.isArray(providers) || !providers.length || providers.some(provider => !provider || typeof provider.search !== 'function')) {
    throw new TypeError('Se requiere una lista de proveedores válidos.');
  }
  const cap = Math.max(1, Math.min(20, Number.isInteger(maxResults) ? maxResults : 10));
  return {
    id: 'nova-federated-search',
    async search(query, options = {}) {
      const settled = await Promise.allSettled(providers.map(provider => provider.search(query, options)));
      const results = [];
      const seen = new Set();
      const errors = [];
      for (let index = 0; index < settled.length; index++) {
        const item = settled[index];
        if (item.status === 'rejected') {
          errors.push({ provider: providers[index].id || 'unknown', message: String(item.reason?.message || 'provider_error').slice(0, 200) });
          continue;
        }
        if (!Array.isArray(item.value)) {
          errors.push({ provider: providers[index].id || 'unknown', message: 'invalid_results' });
          continue;
        }
        for (const row of item.value) {
          if (!row || typeof row.url !== 'string' || typeof row.title !== 'string') continue;
          let key;
          try { key = new URL(row.url).toString().replace(/\/$/, '').toLowerCase(); } catch { continue; }
          if (seen.has(key)) continue;
          seen.add(key);
          results.push({ ...row, provider: row.provider || providers[index].id || 'unknown' });
          if (results.length >= cap) break;
        }
        if (results.length >= cap) break;
      }
      return results;
    },
    async searchDetailed(query, options = {}) {
      const settled = await Promise.allSettled(providers.map(provider => provider.search(query, options)));
      const results = [];
      const seen = new Set();
      const errors = [];
      for (let index = 0; index < settled.length; index++) {
        const item = settled[index];
        if (item.status === 'rejected') {
          errors.push({ provider: providers[index].id || 'unknown', message: String(item.reason?.message || 'provider_error').slice(0, 200) });
          continue;
        }
        if (!Array.isArray(item.value)) {
          errors.push({ provider: providers[index].id || 'unknown', message: 'invalid_results' });
          continue;
        }
        for (const row of item.value) {
          if (!row || typeof row.url !== 'string' || typeof row.title !== 'string') continue;
          let key;
          try { key = new URL(row.url).toString().replace(/\/$/, '').toLowerCase(); } catch { continue; }
          if (seen.has(key)) continue;
          seen.add(key);
          results.push({ ...row, provider: row.provider || providers[index].id || 'unknown' });
          if (results.length >= cap) break;
        }
        if (results.length >= cap) break;
      }
      return { results, errors };
    }
  };
}

module.exports = { createFederatedSearchProvider };
