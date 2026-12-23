'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const validator=path.join(__dirname,'validar_triage_benchmark.js');
const source=path.join(__dirname,'../datasets/alert1_triage_benchmark_draft_v0_1.json');
function run(mutator){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'nova-triage-'));
 const d=JSON.parse(fs.readFileSync(source,'utf8'));if(mutator)mutator(d);
 const file=path.join(dir,'draft.json');fs.writeFileSync(file,JSON.stringify(d));
 return {dir,result:spawnSync(process.execPath,[validator,file,path.dirname(source)],{encoding:'utf8'})};
}
test('acepta el borrador balanceado sin aprobarlo ni habilitar entrenamiento',()=>{
 const x=run();try{assert.equal(x.result.status,0,x.result.stderr);const r=JSON.parse(x.result.stdout);assert.equal(r.count,24);assert.equal(r.training_allowed,false);assert.equal(r.human_review_required,true);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
test('rechaza etiquetas marcadas como revisadas automáticamente',()=>{
 const x=run(d=>{d.cases[0].review_status='APPROVED';});try{assert.notEqual(x.result.status,0);assert.match(x.result.stderr,/no debe aprobar/);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
test('rechaza acciones fuera del protocolo',()=>{
 const x=run(d=>{d.cases[0].expected_action_proposal='MAYBE';});try{assert.notEqual(x.result.status,0);assert.match(x.result.stderr,/Acción propuesta inválida/);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
test('rechaza duplicados normalizados',()=>{
 const x=run(d=>{d.cases[1].text=d.cases[0].text.toUpperCase();});try{assert.notEqual(x.result.status,0);assert.match(x.result.stderr,/Texto duplicado/);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
test('rechaza perfiles de capacidad inconsistentes',()=>{
 const x=run(d=>{d.cases[0].capability_profile='other';});try{assert.notEqual(x.result.status,0);assert.match(x.result.stderr,/Perfil inconsistente/);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
test('rechaza colisiones con los bancos de evaluación existentes',()=>{
 const x=run(d=>{d.cases[0].text='hola nova';});try{assert.notEqual(x.result.status,0);assert.match(x.result.stderr,/Colisión normalizada/);}finally{fs.rmSync(x.dir,{recursive:true,force:true});}
});
