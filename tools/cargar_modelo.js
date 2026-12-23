'use strict';

const vm = require('node:vm');

// Extrae el bloque inline que declara la función pública think() del modelo.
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

function createModelSandbox() {
  const el = () => ({
    value: '',
    style: {},
    classList: { add() {}, remove() {} },
    append() {},
    remove() {},
    scrollIntoView() {}
  });
  const elements = {};
  return {
    console,
    Math, JSON, Array, Object, String, Number, Set, Map, RegExp, Date, Intl,
    localStorage: { getItem: () => null, setItem() {} },
    window: {},
    document: {
      documentElement: el(),
      getElementById: id => elements[id] ??= el(),
      createElement: el
    }
  };
}

// Carga el modelo y valida el contrato de inferencia antes de procesar un benchmark.
function loadModel(html, source = 'modelo HTML', timeout = 15000) {
  const script = extractModelScript(html, source);
  const sandbox = createModelSandbox();
  vm.createContext(sandbox);
  vm.runInContext(script, sandbox, { timeout, filename: source });

  const diagnostics = vm.runInContext(`(() => {
    if (typeof think !== 'function') throw new Error('think() no está disponible después de cargar el modelo.');
    if (!M || !Array.isArray(M.ans) || M.ans.length === 0) throw new Error('El catálogo M.ans está vacío o no es válido.');
    if (!M.lang || !M.lang.abr || typeof M.lang.abr !== 'object') throw new Error('El diccionario M.lang.abr no está disponible.');
    const sample = think('hola');
    if (!Array.isArray(sample) || sample.length < 2) throw new Error('think() debe devolver [índice, confianza].');
    const index = sample[0], confidence = sample[1];
    if (!Number.isInteger(index) || index < 0 || index >= M.ans.length) throw new Error('think() devolvió un índice fuera del catálogo.');
    if (typeof confidence !== 'number' || !Number.isFinite(confidence) || confidence < 0 || confidence > 1) {
      throw new Error('think() devolvió una confianza fuera de [0, 1].');
    }
    return { intent_count: M.ans.length, abbreviation_count: Object.keys(M.lang.abr).length, smoke_intent_index: index, smoke_confidence: confidence };
  })()`, sandbox, { timeout });
  return { sandbox, diagnostics };
}

module.exports = { extractModelScript, createModelSandbox, loadModel };
