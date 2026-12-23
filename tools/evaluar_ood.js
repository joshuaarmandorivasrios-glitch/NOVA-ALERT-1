#!/usr/bin/env node
// Mide el riesgo de confianza alta en consultas OOD; no entrena ni cambia pesos.
const fs=require('fs'),vm=require('vm');
const {summarizeOod}=require('./metricas_evaluacion');
const {loadModel}=require('./cargar_modelo');
const page=process.argv[2]||'publicado.html', data=process.argv[3]||'datasets/alert1_ood_benchmark_v1.json';
const html=fs.readFileSync(page,'utf8');
const {sandbox,diagnostics:modelDiagnostics}=loadModel(html,page);
const dataset=JSON.parse(fs.readFileSync(data,'utf8'));
if(dataset.purpose!=='ood_evaluation_only') throw new Error('El archivo no está marcado como evaluación OOD.');
if(!Array.isArray(dataset.cases)||!dataset.cases.length||dataset.count!==dataset.cases.length) throw new Error('Cantidad de casos OOD inválida.');
if(!Array.isArray(dataset.categories)||!dataset.categories.length) throw new Error('Faltan categorías OOD declaradas.');
const ids=new Set(),texts=new Set(),categories=new Set(dataset.categories);
for(const item of dataset.cases){
 if(!item.id||!item.text||item.expected!=='abstain'||!categories.has(item.category)) throw new Error('Caso OOD incompleto o etiqueta inválida: '+JSON.stringify(item));
 if(ids.has(item.id)) throw new Error('ID OOD duplicado: '+item.id);
 const normalized=item.text.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
 if(!normalized||texts.has(normalized)) throw new Error('Texto OOD vacío o duplicado: '+item.id);
 ids.add(item.id);texts.add(normalized);
}
const tests=dataset.cases; sandbox.__tests=tests;
const names=fs.readFileSync('variaciones.txt','utf8').trim().split(String.fromCharCode(10)).map(line=>line.split(':')[0]);
if(names.length!==modelDiagnostics.intent_count||names.some(name=>!name.trim())||new Set(names).size!==names.length) throw new Error('variaciones.txt no coincide con el catálogo de intenciones del modelo.');
sandbox.__names=names;
const result=vm.runInContext(`(function(tests){
 const expand=s=>s.split(/\\s+/).map(w=>{const k=w.toLowerCase();return Object.hasOwn(M.lang.abr,k)?M.lang.abr[k]:w}).join(' ');
 return tests.map(t=>{
  const [intent,confidence]=think(expand(t.text));
  if(!Number.isInteger(intent)||intent<0||intent>=__names.length) throw new Error('Índice de intención inválido en '+t.id+'.');
  if(typeof confidence!=='number'||!Number.isFinite(confidence)||confidence<0||confidence>1) throw new Error('Confianza inválida en '+t.id+'.');
  return {id:t.id,category:t.category,text:t.text,intent_index:intent,intent_name:__names[intent],confidence:Number(confidence.toFixed(4)),high_confidence_ood:confidence>=0.8};
 });
})(__tests)`,sandbox,{timeout:30000});
const summary=summarizeOod(result,{threshold:0.8,categories:dataset.categories});
console.log(JSON.stringify({
 model:page,model_diagnostics:modelDiagnostics,...summary,
 highest_risk:result.filter(x=>x.high_confidence_ood).sort((a,b)=>b.confidence-a.confidence).slice(0,15),
 all_results:result,
 interpretation:'La confianza alta NO demuestra que la respuesta sea correcta. El modelo actual no tiene un mecanismo de abstención validado; este informe solo mide riesgo.'
},null,2));
