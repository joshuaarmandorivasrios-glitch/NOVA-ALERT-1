'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const validator = path.join(__dirname, 'validar_benchmarks.js');
const source = {
  catalog: path.join(root, 'datasets/alert1_intent_catalog_v1.json'),
  generalization: path.join(root, 'datasets/alert1_generalization_benchmark_v1.json'),
  ood: path.join(root, 'datasets/alert1_ood_benchmark_v2.json')
};

function fixture(mutator) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'alert1-audit-'));
  const paths = {};
  for (const [name, file] of Object.entries(source)) {
    const data = JSON.parse(fs.readFileSync(file, 'utf8'));
    paths[name] = path.join(dir, name + '.json');
    fs.writeFileSync(paths[name], JSON.stringify(mutator ? mutator(name, data) || data : data));
  }
  return { dir, paths };
}

function run(paths) {
  return spawnSync(process.execPath, [validator, paths.catalog, paths.generalization, paths.ood], {
    encoding: 'utf8'
  });
}

test('acepta los tres bancos oficiales sin colisiones exactas normalizadas', () => {
  const f = fixture();
  try {
    const result = run(f.paths);
    assert.equal(result.status, 0, result.stderr || result.stdout);
    const report = JSON.parse(result.stdout);
    assert.equal(report.status, 'PASS');
    assert.equal(report.catalog_rows, 1000);
    assert.equal(report.heldout_valid_cases, 50);
    assert.equal(report.ood_cases, 69);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza un conteo declarado incorrecto', () => {
  const f = fixture((name, data) => {
    if (name === 'catalog') data.count += 1;
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Conteo del catálogo inconsistente/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza una colisión normalizada entre catálogo y generalización', () => {
  const f = fixture((name, data) => {
    if (name === 'generalization') data.cases[0].text = '  HÓLA---NOVA  ';
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Fuga exacta normalizada/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza una intención que no pertenece al catálogo', () => {
  const f = fixture((name, data) => {
    if (name === 'generalization') data.cases[0].expected_intent = 'intencion_inventada';
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Intención válida no declarada/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza una expectativa OOD distinta de abstain', () => {
  const f = fixture((name, data) => {
    if (name === 'ood') data.cases[0].expected = 'answer';
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Caso OOD inválido/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza IDs repetidos entre generalización y OOD', () => {
  const f = fixture((name, data) => {
    if (name === 'ood') data.cases[0].id = 'GEN-001';
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /ID repetido entre bancos/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});


test('rechaza textos duplicados dentro del catálogo tras normalización', () => {
  const f = fixture((name, data) => {
    if (name === 'catalog') data.rows[1].text = data.rows[0].text.toUpperCase();
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /duplicado dentro del catálogo/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza un catálogo con distribución desigual por intención', () => {
  const f = fixture((name, data) => {
    if (name === 'catalog') data.rows[0].intent = data.intents[1];
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Distribución del catálogo desbalanceada/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza un banco válido que omite una intención del catálogo', () => {
  const f = fixture((name, data) => {
    if (name === 'generalization') {
      data.intents.pop();
      data.cases.pop();
      data.count--;
    }
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /cubrir exactamente todas las intenciones/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});

test('rechaza categorías OOD vacías o no textuales', () => {
  const f = fixture((name, data) => {
    if (name === 'ood') {
      data.categories[0] = '';
      data.cases[0].category = '';
    }
    return data;
  });
  try {
    const result = run(f.paths);
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Categorías OOD inválidas/);
  } finally {
    fs.rmSync(f.dir, { recursive: true, force: true });
  }
});
