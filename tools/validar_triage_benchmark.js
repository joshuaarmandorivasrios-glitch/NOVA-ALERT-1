#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const input=process.argv[2]||'datasets/alert1_triage_benchmark_draft_v0_1.json';
const base=process.argv[3]||'datasets';
const fail=m=>{throw new Error(m)};
const norm=s=>String(s).normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const d=JSON.parse(fs.readFileSync(input,'utf8'));
if(d.purpose!=='decision_policy_pilot_draft_only')fail('Propósito de triage incorrecto.');
if(d.status!=='DRAFT_REQUIRES_HUMAN_REVIEW')fail('El banco debe permanecer en borrador.');
if(!Array.isArray(d.actions)||d.actions.join(',')!=='ANSWER,CLARIFY,ABSTAIN')fail('Acciones inválidas.');
if(!d.capability_profile||!d.capability_profile.profile_id)fail('Falta perfil de capacidades.');
if(!Array.isArray(d.cases)||d.count!==d.cases.length||!d.count)fail('Conteo de casos inconsistente.');
const ids=new Set(),texts=new Set(),counts={ANSWER:0,CLARIFY:0,ABSTAIN:0};
for(const [i,c] of d.cases.entries()){
 if(!c||typeof c.id!=='string'||!c.id.trim()||typeof c.text!=='string'||!norm(c.text))fail('Caso incompleto en índice '+i+'.');
 if(ids.has(c.id))fail('ID duplicado: '+c.id);
 const key=norm(c.text);if(texts.has(key))fail('Texto duplicado: '+c.id);
 ids.add(c.id);texts.add(key);
 if(!Object.hasOwn(counts,c.expected_action_proposal))fail('Acción propuesta inválida: '+c.id);
 counts[c.expected_action_proposal]++;
 if(c.capability_profile!==d.capability_profile.profile_id)fail('Perfil inconsistente: '+c.id);
 if(c.review_status!=='PENDING'||c.reviewer_label!==null)fail('El banco no debe aprobar etiquetas automáticamente: '+c.id);
 if(typeof c.rationale_proposal!=='string'||!c.rationale_proposal.trim())fail('Falta justificación: '+c.id);
}
if(Object.values(counts).some(n=>n===0))fail('Cada acción debe tener casos.');
for(const file of ['alert1_intent_catalog_v1.json','alert1_generalization_benchmark_v1.json','alert1_ood_benchmark_v2.json']){
 const p=path.join(base,file);if(!fs.existsSync(p))continue;
 const src=JSON.parse(fs.readFileSync(p,'utf8'));
 const rows=src.rows||src.cases||[];
 const existing=new Set(rows.map(x=>norm(x.text)).filter(Boolean));
 for(const c of d.cases)if(existing.has(norm(c.text)))fail('Colisión normalizada con '+file+': '+c.id);
}
console.log(JSON.stringify({status:'PASS',draft_only:true,human_review_required:true,count:d.count,proposed_action_counts:counts,exact_normalized_collisions:0,training_allowed:false},null,2));
