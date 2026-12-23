#!/usr/bin/env node
// Mide el riesgo de confianza alta en consultas OOD; no entrena ni cambia pesos.
const fs=require('fs'),vm=require('vm');
const page=process.argv[2]||'publicado.html', data=process.argv[3]||'datasets/alert1_ood_benchmark_v1.json';
const html=fs.readFileSync(page,'utf8'), script=html.split('<script>')[1]?.split('</script>')[0];
if(!script) throw new Error('No se encontró el script principal en '+page);
const el=()=>({value:'',style:{},classList:{add(){},remove(){}},append(){},remove(){},scrollIntoView(){}}), E={};
const sandbox={console,Math,JSON,Array,Object,String,Number,Set,Map,RegExp,Date,Intl,localStorage:{getItem:()=>null,setItem(){}},window:{},document:{documentElement:el(),getElementById:id=>E[id]??=el(),createElement:el}};
vm.createContext(sandbox); vm.runInContext(script,sandbox,{timeout:15000});
const dataset=JSON.parse(fs.readFileSync(data,'utf8'));
if(dataset.purpose!=='ood_evaluation_only') throw new Error('El archivo no está marcado como evaluación OOD.');
if(!Array.isArray(dataset.cases)||!dataset.cases.length||dataset.count!==dataset.cases.length) throw new Error('Cantidad de casos OOD inválida.');
if(!Array.isArray(dataset.categories)||!dataset.categories.length) throw new Error('Faltan categorías OOD declaradas.');
const ids=new Set(),texts=new Set(),categories=new Set(dataset.categories);
for(const item of dataset.cases){
 if(!item.id||!item.text||item.expected!=='abstain'||!categories.has(item.category)) throw new Error('Caso OOD incompleto o etiqueta inválida: '+JSON.stringify(item));
 if(ids.has(item.id)) throw new Error('ID OOD duplicado: '+item.id);
 const normalized=item.text.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
 if(!normalized||texts.has(normalized)) throw new Error('Texto OOD vacío o duplicado: '+item.id);
 ids.add(item.id);texts.add(normalized);
}
const tests=dataset.cases; sandbox.__tests=tests;
const names=fs.readFileSync('variaciones.txt','utf8').trim().split(String.fromCharCode(10)).map(line=>line.split(':')[0]); sandbox.__names=names;
const result=vm.runInContext('(function(tests){const expand=s=>s.split(/\\s+/).map(w=>{const k=w.toLowerCase();return Object.hasOwn(M.lang.abr,k)?M.lang.abr[k]:w}).join(" ");return tests.map(t=>{const [intent,confidence]=think(expand(t.text));return {id:t.id,category:t.category,text:t.text,intent_index:intent,intent_name:__names[intent]||'desconocida',confidence:Number(confidence.toFixed(4)),high_confidence_ood:confidence>=0.8};});})(__tests)',sandbox,{timeout:30000});
const groups={}; for(const r of result)(groups[r.category]??=[]).push(r);
const high=result.filter(x=>x.high_confidence_ood);
console.log(JSON.stringify({model:page,total:result.length,high_confidence_ood:high.length,high_confidence_rate:Number((high.length/result.length).toFixed(4)),confidence_threshold:0.8,by_category:Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,{total:v.length,high_confidence:v.filter(x=>x.high_confidence_ood).length,mean_confidence:Number((v.reduce((a,x)=>a+x.confidence,0)/v.length).toFixed(4))}])),highest_risk:high.sort((a,b)=>b.confidence-a.confidence).slice(0,15),all_results:result,interpretation:'La confianza alta NO demuestra que la respuesta sea correcta. El modelo actual no tiene un mecanismo de abstención validado; este informe solo mide riesgo.'},null,2));
