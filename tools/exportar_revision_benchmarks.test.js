'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { csvCell, buildReviewRows, renderCsv, safeSpreadsheetText } = require('./exportar_revision_benchmarks');

function valid() {
  return {
    purpose: 'independent_valid_generalization_evaluation',
    split: 'heldout_test',
    count: 1,
    intents: ['saludo'],
    cases: [{ id: 'GEN-1', text: '¿Qué tal, "Nova"?', expected_intent: 'saludo', split: 'test' }]
  };
}
function ood() {
  return {
    purpose: 'ood_evaluation_only',
    count: 1,
    categories: ['nonsense'],
    cases: [{ id: 'OOD-1', text: 'asdf !!!', expected: 'abstain', category: 'nonsense' }]
  };
}

test('escapa comillas según CSV', () => {
  assert.equal(csvCell('dijo "hola"'), '"dijo ""hola"""');
});
test('genera una fila por caso y conserva columnas de revisión vacías', () => {
  const rows = buildReviewRows(valid(), ood());
  assert.equal(rows.length, 2);
  assert.equal(rows[0].expected, 'saludo');
  assert.equal(rows[0].review_status, 'PENDING');
  assert.equal(rows[1].expected, 'abstain');
  assert.equal(rows[1].category, 'nonsense');
  assert.equal(rows[1].corrected_label, '');
});
test('rechaza bancos inválidos antes de exportar', () => {
  const bad = valid();
  bad.cases[0].split = 'train';
  assert.throws(() => buildReviewRows(bad, ood()), /no está marcado como test/);
});
test('produce CSV determinista con encabezados y CRLF', () => {
  const csv = renderCsv(buildReviewRows(valid(), ood()));
  assert.match(csv, /^"dataset","id","text"/);
  assert.match(csv, /"¿Qué tal, ""Nova""?"/);
  assert.ok(csv.endsWith('\r\n'));
});


test('neutraliza celdas que podrían ejecutarse como fórmulas de hoja de cálculo', () => {
  assert.equal(safeSpreadsheetText('=1+1'), "'=1+1");
  assert.equal(safeSpreadsheetText('  @SUM(A1:A2)'), "'  @SUM(A1:A2)");
  assert.equal(safeSpreadsheetText('+cmd'), "'+cmd");
  assert.equal(safeSpreadsheetText('-1+2'), "'-1+2");
  assert.equal(safeSpreadsheetText('\tcmd'), "'\tcmd");
  assert.equal(safeSpreadsheetText('\rcmd'), "'\rcmd");
  assert.equal(safeSpreadsheetText(' \t=1+1'), "' \t=1+1");
  assert.equal(safeSpreadsheetText('texto normal'), 'texto normal');
  assert.match(csvCell('=HYPERLINK("https://example.com")'), /^"'=HYPERLINK/);
});
