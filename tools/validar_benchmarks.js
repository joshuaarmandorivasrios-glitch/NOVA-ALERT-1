#!/usr/bin/env node
// Auditoría estática de integridad y separación de bancos. No ejecuta ni entrena el modelo.
const fs = require('node:fs');

const files = {
  catalog: process.argv[2] || 'datasets/alert1_intent_catalog_v1.json',
  generalization: process.argv[3] || 'datasets/alert1_generalization_benchmark_v1.json',
  ood: process.argv[4] || 'datasets/alert1_ood_benchmark_v2.json'
};
const read = (path) => JSON.parse(fs.readFileSync(path, 'utf8'));
const normalize = (value) => value.normalize('NFD')
  .replace(/[\u0300-\u036f]/g, '')
  .toLowerCase()
  .replace(/[^a-z0-9]+/g, ' ')
  .trim();
const fail = (message) => { throw new Error(message); };

const catalog = read(files.catalog);
const generalization = read(files.generalization);
const ood = read(files.ood);

if (catalog.purpose !== 'intent_classification') fail('Propósito del catálogo incorrecto.');
if (!Array.isArray(catalog.rows) || catalog.rows.length !== catalog.count) fail('Conteo del catálogo inconsistente.');
if (!Array.isArray(catalog.intents) || !catalog.intents.length ||
    catalog.intents.some(intent => typeof intent !== 'string' || !intent.trim()) ||
    new Set(catalog.intents).size !== catalog.intents.length) fail('Intenciones del catálogo inválidas.');
const catalogCounts = new Map(catalog.intents.map(intent => [intent, 0]));
const catalogTexts = new Set();
for (const [index, row] of catalog.rows.entries()) {
  if (!row || typeof row.text !== 'string' || !normalize(row.text) ||
      typeof row.intent !== 'string' || !catalogCounts.has(row.intent)) {
    fail('Fila de catálogo inválida en índice ' + index + '.');
  }
  const key = normalize(row.text);
  if (catalogTexts.has(key)) fail('Texto duplicado dentro del catálogo tras normalización en índice ' + index + '.');
  catalogTexts.add(key);
  catalogCounts.set(row.intent, catalogCounts.get(row.intent) + 1);
}
const expectedPerIntent = catalog.rows.length / catalog.intents.length;
if (!Number.isInteger(expectedPerIntent) ||
    [...catalogCounts.values()].some(count => count !== expectedPerIntent)) {
  fail('Distribución del catálogo desbalanceada: se esperaban ' + expectedPerIntent + ' ejemplos por intención.');
}

if (generalization.purpose !== 'independent_valid_generalization_evaluation' ||
    generalization.split !== 'heldout_test') fail('El banco válido no está marcado como held-out.');
if (!Array.isArray(generalization.cases) || generalization.cases.length !== generalization.count) fail('Conteo del banco válido inconsistente.');
if (!Array.isArray(generalization.intents) ||
    generalization.intents.some(intent => typeof intent !== 'string' || !intent.trim()) ||
    new Set(generalization.intents).size !== generalization.intents.length ||
    generalization.intents.length !== catalog.intents.length ||
    catalog.intents.some(intent => !generalization.intents.includes(intent))) {
  fail('El banco válido debe cubrir exactamente todas las intenciones del catálogo.');
}
if (generalization.cases.length !== generalization.intents.length) fail('El piloto válido debe declarar una intención única por caso.');
if (ood.purpose !== 'ood_evaluation_only') fail('Propósito OOD incorrecto.');
if (!Array.isArray(ood.cases) || ood.cases.length !== ood.count) fail('Conteo OOD inconsistente.');
if (!Array.isArray(ood.categories) || !ood.categories.length ||
    ood.categories.some(category => typeof category !== 'string' || !category.trim()) ||
    new Set(ood.categories).size !== ood.categories.length) fail('Categorías OOD inválidas.');
const validTexts = new Set();
const validIntents = new Set(generalization.intents);
const ids = new Set();
for (const item of generalization.cases) {
  const key = normalize(item.text || '');
  if (typeof item.id !== 'string' || !item.id.trim() || typeof item.text !== 'string' || !key || typeof item.expected_intent !== 'string' || !item.expected_intent || item.split !== 'test') fail('Caso válido incompleto: ' + (item.id || 'sin ID'));
  if (ids.has(item.id)) fail('ID repetido entre bancos: ' + item.id);
  if (!validIntents.has(item.expected_intent) || !catalog.intents.includes(item.expected_intent)) fail('Intención válida no declarada: ' + item.expected_intent);
  if (validTexts.has(key)) fail('Texto válido duplicado tras normalización: ' + item.id);
  if (catalogTexts.has(key)) fail('Fuga exacta normalizada: ' + item.id + ' coincide con el catálogo.');
  validTexts.add(key); ids.add(item.id);
}
if (new Set(generalization.cases.map(x => x.expected_intent)).size !== generalization.intents.length) fail('No hay exactamente un caso por intención.');

const oodTexts = new Set();
for (const item of ood.cases) {
  const rawText = typeof item.text === 'string' ? item.text.trim() : '';
  const key = normalize(rawText);
  const uniquenessKey = key || 'raw:' + rawText;
  if (typeof item.id !== 'string' || !item.id.trim() || !rawText || item.expected !== 'abstain' || typeof item.category !== 'string' || !item.category.trim() || !ood.categories.includes(item.category)) fail('Caso OOD inválido: ' + (item.id || 'sin ID'));
  if (ids.has(item.id)) fail('ID repetido entre bancos: ' + item.id);
  if (oodTexts.has(uniquenessKey)) fail('Texto OOD duplicado tras normalización: ' + item.id);
  if (key && catalogTexts.has(key)) fail('Fuga exacta normalizada OOD/catálogo: ' + item.id);
  if (key && validTexts.has(key)) fail('Colisión exacta normalizada OOD/generalización: ' + item.id);
  oodTexts.add(uniquenessKey); ids.add(item.id);
}

const report = {
  status: 'PASS',
  catalog_rows: catalog.rows.length,
  declared_intents: catalog.intents.length,
  heldout_valid_cases: generalization.cases.length,
  heldout_unique_intents: validIntents.size,
  ood_cases: ood.cases.length,
  ood_categories: ood.categories.length,
  exact_normalized_overlap_catalog_valid: 0,
  exact_normalized_overlap_catalog_ood: 0,
  exact_normalized_overlap_valid_ood: 0,
  limitations: [
    'La ausencia de coincidencias exactas normalizadas no descarta paráfrasis semánticamente similares.',
    'La auditoría no demuestra que las etiquetas sean correctas; requiere revisión humana.',
    'Los bancos sintéticos no equivalen a conversaciones humanas independientes.'
  ]
};
console.log(JSON.stringify(report, null, 2));
