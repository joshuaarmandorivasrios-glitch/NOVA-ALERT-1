#!/usr/bin/env node
// Evalúa generalización en preguntas válidas reservadas. No entrena ni modifica pesos.
const fs=require('fs'),vm=require('vm');
const page=process.argv[2]||'publicado.html';
const data=process.argv[3]||'datasets/alert1_generalization_benchmark_v1.json';
const html=fs.readFileSync(page,'utf8');
const script=html.split('<script>')[1]?.split('</script>')[0];
if(!script) throw new Error('No se encontró el script principal en '+page);
const el=()=>({value:'',style:{},classList:{add(){},remove(){}},append(){},remove(){},scrollIntoView(){}});
const E={};
const sandbox={console,Math,JSON,Array,Object,String,Number,Set,Map,RegExp,Date,Intl,localStorage:{getItem:()=>null,setItem(){}},window:{},document:{documentElement:el(),getElementById:id=>E[id]??=el(),createElement:el}};
vm.createContext(sandbox);
vm.runInContext(script,sandbox,{timeout:15000});
const dataset=JSON.parse(fs.readFileSync(data,'utf8'));
if(dataset.purpose!=='independent_valid_generalization_evaluation') throw new Error('El archivo no está marcado como benchmark de generalización.');
if(!Array.isArray(dataset.cases)||!dataset.cases.length||dataset.count!==dataset.cases.length) throw new Error('Cantidad de casos inválida.');
if(dataset.split!=='heldout_test'||!Array.isArray(dataset.intents)||new Set(dataset.intents).size!==dataset.intents.length) throw new Error('Metadatos de partición o intenciones inválidos.');
if(dataset.cases.length!==dataset.intents.length) throw new Error('El piloto debe contener exactamente un caso por intención.');
const intentCounts=new Map(dataset.intents.map(x=>[x,0]));
const names=fs.readFileSync('variaciones.txt','utf8').trim().split(String.fromCharCode(10)).map(line=>line.split(':')[0]);
const nameToIndex=new Map(names.map((name,index)=>[name,index]));
const ids=new Set(),texts=new Set();
for(const item of dataset.cases){
 if(!item.id||!item.text||!item.expected_intent) throw new Error('Caso incompleto: '+JSON.stringify(item));
 if(item.split!=='test') throw new Error('El caso '+item.id+' no está marcado como test.');
 if(ids.has(item.id)) throw new Error('ID duplicado: '+item.id);
 const normalized=item.text.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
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
  return {id:t.id,text:t.text,expected_intent:t.expected_intent,predicted_intent:__names[intent]||'desconocida',confidence:Number(confidence.toFixed(6))};
 });
})(__tests)`,sandbox,{timeout:30000});
const labels=[...new Set(dataset.cases.map(x=>x.expected_intent))].sort();
const matrix=Object.fromEntries(labels.map(label=>[label,Object.fromEntries(labels.map(other=>[other,0]))]));
for(const row of result) if(matrix[row.expected_intent]&&matrix[row.expected_intent][row.predicted_intent]!==undefined) matrix[row.expected_intent][row.predicted_intent]++;
const stats=labels.map(label=>{
 const tp=result.filter(x=>x.expected_intent===label&&x.predicted_intent===label).length;
 const fp=result.filter(x=>x.expected_intent!==label&&x.predicted_intent===label).length;
 const fn=result.filter(x=>x.expected_intent===label&&x.predicted_intent!==label).length;
 const precision=tp+fp?tp/(tp+fp):0,recall=tp+fn?tp/(tp+fn):0;
 return {intent:label,support:tp+fn,correct:tp,precision:Number(precision.toFixed(4)),recall:Number(recall.toFixed(4)),f1:Number((precision+recall?2*precision*recall/(precision+recall):0).toFixed(4))};
});
const accuracy=result.filter(x=>x.expected_intent===x.predicted_intent).length/result.length;
const macroF1=stats.reduce((sum,x)=>sum+x.f1,0)/stats.length;
const bins=Array.from({length:10},(_,i)=>({range:`${(i/10).toFixed(1)}-${((i+1)/10).toFixed(1)}`,count:0,mean_confidence:0,accuracy:0}));
for(const row of result){const index=Math.min(9,Math.floor(row.confidence*10));bins[index].count++;bins[index].mean_confidence+=row.confidence;bins[index].accuracy+=row.expected_intent===row.predicted_intent?1:0;}
for(const bin of bins)if(bin.count){bin.mean_confidence=Number((bin.mean_confidence/bin.count).toFixed(4));bin.accuracy=Number((bin.accuracy/bin.count).toFixed(4));}
const ece=bins.reduce((sum,bin)=>sum+bin.count/result.length*Math.abs(bin.accuracy-bin.mean_confidence),0);
console.log(JSON.stringify({
 model:page,dataset:data,total:result.length,correct:result.filter(x=>x.expected_intent===x.predicted_intent).length,
 accuracy:Number(accuracy.toFixed(4)),macro_f1:Number(macroF1.toFixed(4)),
 top_label_ece_exploratory:Number(ece.toFixed(4)),
 calibration_note:'ECE top-label exploratorio con 10 intervalos y muestra pequeña; no usar como garantía de calibración.',
 per_intent:stats,confusion_matrix:matrix,errors:result.filter(x=>x.expected_intent!==x.predicted_intent),
 all_results:result,
 warning:'Este banco piloto sintético debe revisarse por una persona. No incorporarlo al entrenamiento ni usarlo para ajustar hiperparámetros.'
},null,2));
