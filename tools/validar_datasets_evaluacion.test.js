'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { validateOODDataset, validateGeneralizationDataset } = require('./validar_datasets_evaluacion');

const ood = () => ({purpose:'ood_evaluation_only',count:2,categories:['invented','nonsense'],cases:[
  {id:'O-1',text:'¿Quién es Zorblax?',expected:'abstain',category:'invented'},
  {id:'O-2',text:'asdf qwer',expected:'abstain',category:'nonsense'}
]});
const generalization = () => ({purpose:'independent_valid_generalization_evaluation',split:'heldout_test',count:2,intents:['saludo','estado'],cases:[
  {id:'G-1',text:'Buenas, Nova',expected_intent:'saludo',split:'test'},
  {id:'G-2',text:'¿Todo bien?',expected_intent:'estado',split:'test'}
]});

test('acepta bancos OOD y generalización bien formados',()=>{
  assert.equal(validateOODDataset(ood()).cases.length,2);
  assert.equal(validateGeneralizationDataset(generalization()).cases.length,2);
});
test('rechaza categorías OOD duplicadas o no textuales',()=>{
  const d=ood(); d.categories=['invented','invented'];
  assert.throws(()=>validateOODDataset(d),/únicos/);
  const e=ood(); e.categories[0]=null;
  assert.throws(()=>validateOODDataset(e),/únicos/);
});
test('rechaza OOD con categoría no declarada o expectativa distinta',()=>{
  const d=ood(); d.cases[0].category='missing';
  assert.throws(()=>validateOODDataset(d),/categoría inválida/);
  const e=ood(); e.cases[0].expected='answer';
  assert.throws(()=>validateOODDataset(e),/expectativa/);
});
test('rechaza IDs y textos OOD duplicados tras normalización',()=>{
  const d=ood(); d.cases[1].id=d.cases[0].id;
  assert.throws(()=>validateOODDataset(d),/ID OOD duplicado/);
  const e=ood(); e.cases[1].text='QUIEN ES ZORBLAX';
  assert.throws(()=>validateOODDataset(e),/Texto OOD.*duplicado/);
});
test('rechaza elementos OOD que no son objetos y textos vacíos',()=>{
  const d=ood(); d.cases[0]=null;
  assert.throws(()=>validateOODDataset(d),/incompleto/);
  const e=ood(); e.cases[0].text='   ';
  assert.throws(()=>validateOODDataset(e),/incompleto/);
});
test('rechaza intenciones de generalización vacías o duplicadas',()=>{
  const d=generalization(); d.intents=['saludo','saludo'];
  assert.throws(()=>validateGeneralizationDataset(d),/únicos/);
  const e=generalization(); e.intents=['saludo',''];
  assert.throws(()=>validateGeneralizationDataset(e),/únicos/);
});
test('rechaza casos de generalización con intención o split inválido',()=>{
  const d=generalization(); d.cases[0].expected_intent='inventada';
  assert.throws(()=>validateGeneralizationDataset(d),/Intención no declarada/);
  const e=generalization(); e.cases[0].split='train';
  assert.throws(()=>validateGeneralizationDataset(e),/no está marcado como test/);
});
test('rechaza casos de generalización duplicados y cobertura incompleta',()=>{
  const d=generalization(); d.cases[1].text='Buenas Nova';
  assert.throws(()=>validateGeneralizationDataset(d),/Texto de generalización.*duplicado/);
  const e=generalization(); e.cases[1].expected_intent='saludo';
  assert.throws(()=>validateGeneralizationDataset(e),/exactamente un caso/);
});
test('rechaza bancos con conteo y partición incorrectos',()=>{
  const d=ood(); d.count=99;
  assert.throws(()=>validateOODDataset(d),/Cantidad de casos OOD/);
  const e=generalization(); e.split='train';
  assert.throws(()=>validateGeneralizationDataset(e),/heldout_test/);
});

test('rechaza una intención declarada que no existe en el modelo',()=>{
  const d=generalization();
  assert.throws(()=>validateGeneralizationDataset(d,['saludo','nombre']),/no existe en el modelo/);
});
test('acepta etiquetas de benchmark que son subconjunto del catálogo real',()=>{
  const d=generalization();
  assert.equal(validateGeneralizationDataset(d,['saludo','estado','nombre']).cases.length,2);
});
test('rechaza un catálogo de modelo con etiquetas duplicadas',()=>{
  const d=generalization();
  assert.throws(()=>validateGeneralizationDataset(d,['saludo','saludo']),/únicos/);
});

test('acepta entradas OOD compuestas solo por símbolos, pero no texto vacío',()=>{
  const d=ood();
  d.cases.push({id:'O-3',text:'%$#@@!!()[]{}',expected:'abstain',category:'nonsense'});
  d.count=3;
  assert.equal(validateOODDataset(d).cases.length,3);
  const e=ood(); e.cases[1].text='   ';
  assert.throws(()=>validateOODDataset(e),/incompleto/);
});
