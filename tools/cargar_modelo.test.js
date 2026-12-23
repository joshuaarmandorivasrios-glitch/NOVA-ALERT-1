'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { extractModelScript } = require('./cargar_modelo');

test('extrae think aunque el tag tenga atributos y espacios', () => {
  const html = '<script src="externo.js"></script><script type="text/javascript">function think(q) { return q; }</script>';
  assert.match(extractModelScript(html), /function think/);
});

test('ignora bloques sin think y scripts externos', () => {
  const html = '<script>const ui = true;</script><script src="modelo.js"></script><script>function think(q) { return q; }</script>';
  assert.match(extractModelScript(html), /function think/);
});

test('rechaza HTML vacío o sin función think', () => {
  assert.throws(() => extractModelScript(''), /vacío/);
  assert.throws(() => extractModelScript('<script>const x = 1;</script>'), /No se encontró/);
});

test('rechaza extracción ambigua con más de una función think', () => {
  const html = '<script>function think(a) { return a; }</script><script>function think(b) { return b; }</script>';
  assert.throws(() => extractModelScript(html), /varios bloques/);
});


test('carga el modelo y valida el contrato de think con M léxico', () => {
  const { loadModel } = require('./cargar_modelo');
  const html = '<script>const M = { ans: ["saludo"], lang: { abr: {} } }; function think(q) { return [0, 0.95]; }</script>';
  const loaded = loadModel(html);
  assert.equal(loaded.diagnostics.intent_count, 1);
  assert.equal(loaded.diagnostics.smoke_intent_index, 0);
  assert.equal(loaded.diagnostics.smoke_confidence, 0.95);
});

test('rechaza un modelo sin catálogo de intenciones', () => {
  const { loadModel } = require('./cargar_modelo');
  assert.throws(() => loadModel('<script>const M = { lang: { abr: {} } }; function think(q) { return [0, 0.9]; }</script>'), /M.ans/);
});

test('rechaza resultados think con índice o confianza inválidos', () => {
  const { loadModel } = require('./cargar_modelo');
  const badIndex = '<script>const M = { ans: ["saludo"], lang: { abr: {} } }; function think(q) { return [4, 0.9]; }</script>';
  const badConfidence = '<script>const M = { ans: ["saludo"], lang: { abr: {} } }; function think(q) { return [0, 1.4]; }</script>';
  assert.throws(() => loadModel(badIndex), /índice fuera/);
  assert.throws(() => loadModel(badConfidence), /confianza fuera/);
});

test('rechaza un modelo que no devuelve el contrato de dos valores', () => {
  const { loadModel } = require('./cargar_modelo');
  const html = '<script>const M = { ans: ["saludo"], lang: { abr: {} } }; function think(q) { return "hola"; }</script>';
  assert.throws(() => loadModel(html), /debe devolver/);
});
