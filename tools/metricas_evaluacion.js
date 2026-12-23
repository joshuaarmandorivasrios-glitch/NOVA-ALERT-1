'use strict';

function round(value, digits = 4) {
  return Number(value.toFixed(digits));
}

function validateRows(rows, type) {
  if (!Array.isArray(rows)) throw new TypeError(type + ' debe ser un arreglo.');
  for (const [index, row] of rows.entries()) {
    if (!row || typeof row !== 'object' || Array.isArray(row)) throw new TypeError('Fila inválida en índice ' + index + '.');
    if (typeof row.confidence !== 'number' || !Number.isFinite(row.confidence) || row.confidence < 0 || row.confidence > 1) {
      throw new RangeError('Confianza fuera de [0, 1] en índice ' + index + '.');
    }
  }
}

function summarizeClassification(rows, expectedLabels, binCount = 10) {
  validateRows(rows, 'Clasificación');
  if (!Array.isArray(expectedLabels) || expectedLabels.length === 0 ||
      expectedLabels.some(label => typeof label !== 'string' || !label.trim()) ||
      new Set(expectedLabels).size !== expectedLabels.length) {
    throw new TypeError('expectedLabels debe ser un arreglo no vacío de etiquetas de texto únicas.');
  }
  if (!Number.isInteger(binCount) || binCount < 1) throw new RangeError('binCount debe ser un entero positivo.');
  for (const [index, row] of rows.entries()) {
    if (typeof row.expected_intent !== 'string' || !expectedLabels.includes(row.expected_intent)) {
      throw new Error('Etiqueta esperada inválida o no declarada en índice ' + index + '.');
    }
    if (typeof row.predicted_intent !== 'string' || !row.predicted_intent.trim()) {
      throw new Error('Etiqueta predicha inválida en índice ' + index + '.');
    }
  }

  const labels = [...new Set([...expectedLabels, ...rows.map(row => row.predicted_intent)])].sort();
  const matrix = Object.fromEntries(labels.map(actual => [actual, Object.fromEntries(labels.map(predicted => [predicted, 0]))]));
  for (const row of rows) {
    matrix[row.expected_intent][row.predicted_intent]++;
  }

  const rawF1 = [];
  const perIntent = expectedLabels.map(intent => {
    const tp = matrix[intent][intent] || 0;
    const fp = rows.filter(row => row.expected_intent !== intent && row.predicted_intent === intent).length;
    const fn = rows.filter(row => row.expected_intent === intent && row.predicted_intent !== intent).length;
    const precision = tp + fp ? tp / (tp + fp) : 0;
    const recall = tp + fn ? tp / (tp + fn) : 0;
    const f1 = precision + recall ? 2 * precision * recall / (precision + recall) : 0;
    rawF1.push(f1);
    return { intent, support: tp + fn, correct: tp, precision: round(precision), recall: round(recall), f1: round(f1) };
  });
  const correct = rows.filter(row => row.expected_intent === row.predicted_intent).length;
  const bins = Array.from({ length: binCount }, (_, index) => ({
    range: index === binCount - 1
      ? (index / binCount).toFixed(1) + '-1.0'
      : (index / binCount).toFixed(1) + '-' + ((index + 1) / binCount).toFixed(1),
    count: 0, mean_confidence: 0, accuracy: 0
  }));
  for (const row of rows) {
    const index = Math.min(binCount - 1, Math.floor(row.confidence * binCount));
    bins[index].count++;
    bins[index].mean_confidence += row.confidence;
    bins[index].accuracy += row.expected_intent === row.predicted_intent ? 1 : 0;
  }
  let ece = 0;
  for (const bin of bins) {
    if (bin.count) {
      const meanConfidence = bin.mean_confidence / bin.count;
      const binAccuracy = bin.accuracy / bin.count;
      ece += bin.count / (rows.length || 1) * Math.abs(binAccuracy - meanConfidence);
      bin.mean_confidence = round(meanConfidence);
      bin.accuracy = round(binAccuracy);
    }
  }
  const macroF1 = rawF1.length ? rawF1.reduce((sum, value) => sum + value, 0) / rawF1.length : 0;
  return {
    total: rows.length,
    correct,
    accuracy: round(rows.length ? correct / rows.length : 0),
    macro_f1: round(macroF1),
    top_label_ece_exploratory: round(ece),
    per_intent: perIntent,
    confusion_matrix: matrix,
    calibration_bins: bins
  };
}

function summarizeOod(rows, options = {}) {
  validateRows(rows, 'OOD');
  const threshold = options.threshold === undefined ? 0.8 : options.threshold;
  if (typeof threshold !== 'number' || !Number.isFinite(threshold) || threshold < 0 || threshold > 1) {
    throw new RangeError('threshold debe estar entre 0 y 1.');
  }
  const declared = options.categories === undefined ? [] : options.categories;
  if (!Array.isArray(declared) || declared.some(name => typeof name !== 'string' || !name.trim()) ||
      new Set(declared).size !== declared.length) {
    throw new TypeError('categories debe contener nombres de texto únicos y no vacíos.');
  }
  for (const [index, row] of rows.entries()) {
    if (typeof row.category !== 'string' || !row.category.trim()) {
      throw new TypeError('Categoría OOD inválida en índice ' + index + '.');
    }
  }
  const categoryNames = [...new Set([...declared, ...rows.map(row => row.category)])].sort();
  const groups = Object.fromEntries(categoryNames.map(name => [name, rows.filter(row => row.category === name)]));
  const high = rows.filter(row => row.confidence >= threshold);
  const byCategory = Object.fromEntries(categoryNames.map(name => {
    const group = groups[name];
    const count = group.filter(row => row.confidence >= threshold).length;
    const mean = group.length ? group.reduce((sum, row) => sum + row.confidence, 0) / group.length : 0;
    return [name, { total: group.length, high_confidence: count, mean_confidence: round(mean) }];
  }));
  return {
    total: rows.length,
    high_confidence_ood: high.length,
    high_confidence_rate: round(rows.length ? high.length / rows.length : 0),
    confidence_threshold: threshold,
    by_category: byCategory
  };
}

module.exports = { summarizeClassification, summarizeOod };
