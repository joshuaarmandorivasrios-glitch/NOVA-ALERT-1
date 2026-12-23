'use strict';

// Extrae el bloque inline que declara la función pública think() del modelo.
// No ejecuta HTML, scripts externos ni código de otros bloques.
function extractModelScript(html, source = 'modelo HTML') {
  if (typeof html !== 'string' || !html.trim()) {
    throw new TypeError('El contenido de ' + source + ' está vacío o no es texto.');
  }
  const blocks = [...html.matchAll(/<script\\b([^>]*)>([\\s\\S]*?)<\\/script\\s*>/gi)];
  const candidates = blocks
    .filter(match => !/\\bsrc\\s*=/i.test(match[1]))
    .map(match => match[2])
    .filter(code => /\\bfunction\\s+think\\s*\\(/.test(code));
  if (candidates.length === 0) {
    throw new Error('No se encontró un bloque script inline que declare function think() en ' + source + '.');
  }
  if (candidates.length > 1) {
    throw new Error('Se encontraron varios bloques con function think() en ' + source + '; la extracción sería ambigua.');
  }
  return candidates[0];
}

module.exports = { extractModelScript };
