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
