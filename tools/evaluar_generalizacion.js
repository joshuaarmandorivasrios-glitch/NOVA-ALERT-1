#!/usr/bin/env node
// Evalúa generalización en preguntas válidas reservadas. No entrena ni modifica pesos.
const fs=require('fs'),vm=require('vm');
const {summarizeClassification}=require('./metricas_evaluacion');
const {loadModel}=require('./cargar_modelo');
const page=process.argv[2]||'publicado.html';
const data=process.argv[3]||'datasets/alert1_generalization_benchmark_v1.json';
const html=fs.readFileSync(page,'utf8');
const {sandbox,diagnostics:modelDiagnostics}=loadModel(html,page);
const dataset=JSON.parse(fs.readFileSync(data,'utf8'));
if(dataset.purpose!=='independent_valid_generalization_evaluation') throw new Error('El archivo no está marcado como benchmark de generalización.');
if(!Array.isArray(dataset.cases)||!dataset.cases.length||dataset.count!==dataset.cases.length) throw new Error('Cantidad de casos inválida.');
if(dataset.split!=='heldout_test'||!Array.isArray(dataset.intents)||new Set(dataset.intents).size!==dataset.intents.length) throw new Error('Metadatos de partición o intenciones inválidos.');
if(dataset.cases.length!==dataset.intents.length) throw new Error('El piloto debe contener exactamente un caso por intención.');
const intentCounts=new Map(dataset.intents.map(x=>[x,0]));
const names=fs.readFileSync('variaciones.txt','utf8').trim().split(String.fromCharCode(10)).map(line=>line.split(':')[0]);
if(names.length!==modelDiagnostics.intent_count||names.some(name=>!name.trim())||new Set(names).size!==names.length) throw new Error('variaciones.txt no coincide con el catálogo de intenciones del modelo.');
const nameToIndex=new Map(names.map((name,index)=>[name,index]));
const ids=new Set(),texts=new Set();
for(const item of dataset.cases){
 if(!item.id||!item.text||!item.expected_intent) throw new Error('Caso incompleto: '+JSON.stringify(item));
 if(item.split!=='test') throw new Error('El caso '+item.id+' no está marcado como test.');
 if(ids.has(item.id)) throw new Error('ID duplicado: '+item.id);
 const normalized=item.text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
 if(texts.has(normalized)) throw new Error('Texto duplicado: '+item.id);
 if(!nameToIndex.has(item.expected_intent)) throw new Error('Intención desconocida: '+item.expected_intent);
 if(!intentCounts.has(item.expected_intent)) throw new Error('Intención no declarada en el benchmark: '+item.expected_intent);
 intentCounts.set(item.expected_intent,intentCounts.get(item.expected_intent)+1);
 ids.add(item.id);texts.add(normalized);
}
for(const [intent,count] of intentCounts) if(count!==1) throw new Error('Se esperaba exactamente un caso para '+intent+', se encontraron '+count+'.');
sandbox.__tests=dataset.cases;
sandbox.__names=names;
const result=vm.runInContext(`(function(tests){
 const expand=s=>s.split(/\\s+/).map(w=>{const k=w.toLowerCase();return Object.hasOwn(M.lang.abr,k)?M.lang.abr[k]:w}).join(' ');
 return tests.map(t=>{
  const [intent,confidence]=think(expand(t.text));
  if(!Number.isInteger(intent)||intent<0||intent>=__names.length) throw new Error('Índice de intención inválido en '+t.id+'.');
  if(typeof confidence!=='number'||!Number.isFinite(confidence)||confidence<0||confidence>1) throw new Error('Confianza inválida en '+t.id+'.');
  return {id:t.id,text:t.text,expected_intent:t.expected_intent,predicted_intent:__names[intent],confidence:Number(confidence.toFixed(6))};
 });
})(__tests)`,sandbox,{timeout:30000});
const metrics=summarizeClassification(result,dataset.intents);
console.log(JSON.stringify({
 model:page,model_diagnostics:modelDiagnostics,dataset:data,total:metrics.total,correct:metrics.correct,
 accuracy:metrics.accuracy,macro_f1:metrics.macro_f1,
 top_label_ece_exploratory:metrics.top_label_ece_exploratory,
 calibration_note:'ECE top-label exploratorio con 10 intervalos y muestra pequeña; no usar como garantía de calibración.',
 per_intent:metrics.per_intent,confusion_matrix:metrics.confusion_matrix,
 calibration_bins:metrics.calibration_bins,
 errors:result.filter(x=>x.expected_intent!==x.predicted_intent),
 all_results:result,
 warning:'Este banco piloto sintético debe revisarse por una persona. No incorporarlo al entrenamiento ni usarlo para ajustar hiperparámetros.'
},null,2));
