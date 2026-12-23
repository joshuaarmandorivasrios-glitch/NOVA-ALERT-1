'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { loadModel } = require('./cargar_modelo');

const modelPath = process.env.MODEL_HTML;

test('el HTML original de Alert 1 carga y conserva el contrato de inferencia', {
  skip: !modelPath ? 'MODEL_HTML no está definido; prueba de integración ejecutada dentro de GitHub Actions después de extraer el ZIP.' : false
}, () => {
  assert.ok(fs.existsSync(modelPath), 'No existe el HTML original: ' + modelPath);
  const html = fs.readFileSync(modelPath, 'utf8');
  const { sandbox, diagnostics } = loadModel(html, modelPath);
  assert.ok(diagnostics.intent_count > 0);
  assert.ok(diagnostics.abbreviation_count > 0);
  for (const query of ['hola', '¿cómo estás?', '¿qué modelo eres?', 'asdfgh', '¿quién es el presidente de Marte?']) {
    sandbox.__query = query;
    const result = require('node:vm').runInContext('think(__query)', sandbox, { timeout: 15000 });
    assert.ok(Array.isArray(result), 'think() no devolvió arreglo para: ' + query);
    assert.ok(Number.isInteger(result[0]) && result[0] >= 0 && result[0] < diagnostics.intent_count,
      'Índice de intención inválido para: ' + query);
    assert.ok(Number.isFinite(result[1]) && result[1] >= 0 && result[1] <= 1,
      'Confianza inválida para: ' + query);
  }
  console.log('Integración del HTML original:', JSON.stringify(diagnostics));
});
