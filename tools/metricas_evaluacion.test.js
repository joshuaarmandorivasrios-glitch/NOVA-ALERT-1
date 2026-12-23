'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { summarizeClassification, summarizeOod } = require('./metricas_evaluacion');

test('matriz de confusión conserva todas las predicciones, incluso etiquetas desconocidas', () => {
  const rows = [
    { expected_intent: 'a', predicted_intent: 'a', confidence: 0.9 },
    { expected_intent: 'b', predicted_intent: 'fuera_catalogo', confidence: 0.7 }
  ];
  const report = summarizeClassification(rows, ['a', 'b']);
  assert.deepEqual(report.confusion_matrix, {
    a: { a: 1, b: 0, fuera_catalogo: 0 },
    b: { a: 0, b: 0, fuera_catalogo: 1 },
    fuera_catalogo: { a: 0, b: 0, fuera_catalogo: 0 }
  });
  assert.equal(Object.values(report.confusion_matrix).flatMap(Object.values).reduce((a, b) => a + b, 0), 2);
});

test('accuracy y macro-F1 se calculan sobre etiquetas esperadas', () => {
  const rows = [
    { expected_intent: 'a', predicted_intent: 'a', confidence: 0.9 },
    { expected_intent: 'b', predicted_intent: 'a', confidence: 0.8 }
  ];
  const report = summarizeClassification(rows, ['a', 'b']);
  assert.equal(report.accuracy, 0.5);
  assert.equal(report.per_intent.find(x => x.intent === 'a').f1, 0.6667);
  assert.equal(report.per_intent.find(x => x.intent === 'b').f1, 0);
  assert.equal(report.macro_f1, 0.3333);
});

test('clase sin predicciones positivas produce precisión y F1 cero, no NaN', () => {
  const report = summarizeClassification([
    { expected_intent: 'a', predicted_intent: 'b', confidence: 0.6 }
  ], ['a', 'b']);
  const a = report.per_intent.find(x => x.intent === 'a');
  assert.equal(a.precision, 0);
  assert.equal(a.recall, 0);
  assert.equal(a.f1, 0);
});

test('ECE agrupa todas las filas y maneja confianza exactamente uno', () => {
  const report = summarizeClassification([
    { expected_intent: 'a', predicted_intent: 'a', confidence: 1 },
    { expected_intent: 'a', predicted_intent: 'b', confidence: 0.05 }
  ], ['a', 'b']);
  assert.equal(report.calibration_bins.reduce((sum, bin) => sum + bin.count, 0), 2);
  assert.equal(report.calibration_bins[9].count, 1);
  assert.ok(Number.isFinite(report.top_label_ece_exploratory));
});

test('conjunto de clasificación vacío devuelve métricas finitas y bins vacíos', () => {
  const report = summarizeClassification([], ['a', 'b']);
  assert.equal(report.accuracy, 0);
  assert.equal(report.macro_f1, 0);
  assert.equal(report.top_label_ece_exploratory, 0);
  assert.equal(report.calibration_bins.reduce((sum, bin) => sum + bin.count, 0), 0);
});

test('rechaza confianza no finita o fuera de rango', () => {
  assert.throws(() => summarizeClassification([{ expected_intent: 'a', predicted_intent: 'a', confidence: 1.1 }], ['a']), /Confianza/);
  assert.throws(() => summarizeOod([{ category: 'x', confidence: NaN }]), /Confianza/);
});

test('OOD calcula tasa y promedio por categoría', () => {
  const report = summarizeOod([
    { category: 'x', confidence: 0.9 },
    { category: 'x', confidence: 0.7 },
    { category: 'y', confidence: 0.2 }
  ], { threshold: 0.8, categories: ['x', 'y', 'z'] });
  assert.equal(report.high_confidence_ood, 1);
  assert.equal(report.high_confidence_rate, 0.3333);
  assert.deepEqual(report.by_category.x, { total: 2, high_confidence: 1, mean_confidence: 0.8 });
  assert.deepEqual(report.by_category.z, { total: 0, high_confidence: 0, mean_confidence: 0 });
});

test('OOD vacío no divide por cero y conserva categorías declaradas', () => {
  const report = summarizeOod([], { categories: ['sin_casos'] });
  assert.equal(report.high_confidence_rate, 0);
  assert.deepEqual(report.by_category.sin_casos, { total: 0, high_confidence: 0, mean_confidence: 0 });
});

test('rechaza umbral y etiquetas de clasificación inválidos', () => {
  assert.throws(() => summarizeOod([], { threshold: 2 }), /threshold/);
  assert.throws(() => summarizeClassification([], ['a', 'a']), /etiquetas de texto únicas/);
});


test('rechaza etiquetas esperadas vacías, no textuales o vacías de contenido', () => {
  assert.throws(() => summarizeClassification([], []), /no vacío/);
  assert.throws(() => summarizeClassification([], ['']), /no vacío/);
  assert.throws(() => summarizeClassification([], [1]), /no vacío/);
});

test('rechaza filas de clasificación incompletas antes de construir la matriz', () => {
  assert.throws(() => summarizeClassification([
    { expected_intent: 'no_declarada', predicted_intent: 'a', confidence: 0.5 }
  ], ['a']), /Etiqueta esperada inválida/);
  assert.throws(() => summarizeClassification([
    { expected_intent: 'a', predicted_intent: ' ', confidence: 0.5 }
  ], ['a']), /Etiqueta predicha inválida/);
  assert.throws(() => summarizeClassification([
    ['fila', 0.5]
  ], ['a']), /Fila inválida/);
});

test('rechaza categorías OOD vacías o no textuales', () => {
  assert.throws(() => summarizeOod([{ category: '', confidence: 0.4 }]), /Categoría OOD inválida/);
  assert.throws(() => summarizeOod([], { categories: [''] }), /nombres de texto/);
  assert.throws(() => summarizeOod([], { categories: [3] }), /nombres de texto/);
});
