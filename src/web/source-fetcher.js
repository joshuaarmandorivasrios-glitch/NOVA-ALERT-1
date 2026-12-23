'use strict';

const { isIP } = require('node:net');

const DEFAULT_MAX_BYTES = 1_000_000;
const DEFAULT_TIMEOUT_MS = 8_000;

function hostAllowed(hostname, allowlist) {
  const host = hostname.toLowerCase().replace(/\.$/, '');
  return allowlist.some(entry => host === entry.toLowerCase());
}

function validateSourceUrl(input, allowedHosts) {
  let url;
  try { url = new URL(input); } catch { throw new TypeError('URL no válida.'); }
  if (url.protocol !== 'https:') throw new Error('Solo se permiten URLs HTTPS.');
  const ipCandidate = url.hostname.startsWith('[') && url.hostname.endsWith(']') ? url.hostname.slice(1, -1) : url.hostname;
  if (isIP(ipCandidate)) throw new Error('No se permiten direcciones IP directas.');
  if (url.username || url.password) throw new Error('No se permiten credenciales en la URL.');
  if (url.port && url.port !== '443') throw new Error('No se permiten puertos personalizados.');
  if (!hostAllowed(url.hostname, allowedHosts)) throw new Error('El dominio no está en la lista de fuentes autorizadas.');
  if (url.hostname === 'localhost' || url.hostname.endsWith('.localhost') || url.hostname.endsWith('.local')) {
    throw new Error('No se permiten destinos locales.');
  }
  return url;
}

async function readLimitedBody(response, maxBytes) {
  const declared = Number(response.headers.get('content-length'));
  if (Number.isFinite(declared) && declared > maxBytes) throw new Error('La fuente supera el tamaño máximo permitido.');
  if (!response.body?.getReader) {
    const text = await response.text();
    if (Buffer.byteLength(text, 'utf8') > maxBytes) throw new Error('La fuente supera el tamaño máximo permitido.');
    return text;
  }
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel();
        throw new Error('La fuente supera el tamaño máximo permitido.');
      }
      chunks.push(Buffer.from(value));
    }
  } finally {
    reader.releaseLock();
  }
  return Buffer.concat(chunks).toString('utf8');
}

function createSourceFetcher({
  fetchImpl = globalThis.fetch,
  allowedHosts = ['es.wikipedia.org', 'en.wikipedia.org'],
  maxBytes = DEFAULT_MAX_BYTES,
  timeoutMs = DEFAULT_TIMEOUT_MS
} = {}) {
  if (typeof fetchImpl !== 'function') throw new TypeError('Se necesita una función fetch.');
  if (!Array.isArray(allowedHosts) || allowedHosts.length === 0) throw new TypeError('Debe configurarse una lista de dominios autorizados.');
  return {
    async fetch(input, { signal } = {}) {
      const url = validateSourceUrl(input, allowedHosts);
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(new Error('Tiempo de espera agotado.')), timeoutMs);
      const abort = () => controller.abort(signal.reason);
      signal?.addEventListener('abort', abort, { once: true });
      try {
        const response = await fetchImpl(url, {
          method: 'GET',
          redirect: 'manual',
          headers: { accept: 'text/html, text/plain;q=0.9' },
          signal: controller.signal
        });
        if (response.status >= 300 && response.status < 400) throw new Error('No se siguen redirecciones externas.');
        if (!response.ok) throw new Error('La fuente respondió HTTP ' + response.status + '.');
        const type = (response.headers.get('content-type') || '').toLowerCase();
        if (!type.includes('text/html') && !type.includes('text/plain')) throw new Error('Tipo de contenido no permitido.');
        const body = await readLimitedBody(response, maxBytes);
        return {
          url: url.toString(),
          contentType: type,
          body,
          retrievedAt: new Date().toISOString()
        };
      } finally {
        clearTimeout(timer);
        signal?.removeEventListener('abort', abort);
      }
    }
  };
}

module.exports = { createSourceFetcher, validateSourceUrl, readLimitedBody };
