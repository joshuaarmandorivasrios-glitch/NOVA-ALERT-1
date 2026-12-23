'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { validateOODDataset, validateGeneralizationDataset } = require('./validar_datasets_evaluacion');

const COLUMNS = ['dataset', 'id', 'text', 'expected', 'category', 'review_status', 'corrected_label', 'review_notes'];

function safeSpreadsheetText(value) {
  const text = value === null || value === undefined ? '' : String(value);
  // Prevent spreadsheet applications from interpreting untrusted cells as formulas.
  return /^(?:[\s]*[=+\-@]|[\t\r])/.test(text) ? "'" + text : text;
}

function csvCell(value) {
  const text = safeSpreadsheetText(value);
  return '"' + text.replace(/"/g, '""') + '"';
}

function buildReviewRows(generalization, ood) {
  validateGeneralizationDataset(generalization);
  validateOODDataset(ood);

  const validRows = generalization.cases.map(item => ({
    dataset: 'generalization',
    id: item.id,
    text: item.text,
    expected: item.expected_intent,
    category: '',
    review_status: 'PENDING',
    corrected_label: '',
    review_notes: ''
  }));
  const oodRows = ood.cases.map(item => ({
    dataset: 'ood',
    id: item.id,
    text: item.text,
    expected: item.expected,
    category: item.category,
    review_status: 'PENDING',
    corrected_label: '',
    review_notes: ''
  }));
  return [...validRows, ...oodRows];
}

function renderCsv(rows) {
  const lines = [COLUMNS.map(csvCell).join(',')];
  for (const row of rows) lines.push(COLUMNS.map(column => csvCell(row[column])).join(','));
  return lines.join('\r\n') + '\r\n';
}

function main(args = process.argv.slice(2)) {
  const [validPath = 'datasets/alert1_generalization_benchmark_v1.json',
    oodPath = 'datasets/alert1_ood_benchmark_v2.json',
    outputPath = 'reports/benchmark_review_template.csv'] = args;
  const generalization = JSON.parse(fs.readFileSync(validPath, 'utf8'));
  const ood = JSON.parse(fs.readFileSync(oodPath, 'utf8'));
  const rows = buildReviewRows(generalization, ood);
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });
  fs.writeFileSync(outputPath, renderCsv(rows), 'utf8');
  console.log('Plantilla de revisión creada:', outputPath);
  console.log('Casos:', rows.length, '| generalización:', generalization.cases.length, '| OOD:', ood.cases.length);
}

if (require.main === module) main();

module.exports = { COLUMNS, csvCell, buildReviewRows, renderCsv, main, safeSpreadsheetText };
