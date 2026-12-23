'use strict';
const { canonicalUrl } = require('./evidence-engine');
const MAX_RESPONSE_CHARS=20000,MAX_CLAIMS=100;
function clean(value,max=500){return typeof value==='string'?value.normalize('NFKC').replace(/\s+/g,' ').trim().slice(0,max):'';}
function key(value){return clean(value).toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();}
function validateGroundedResponse({response,context}={}){
 if(!response||typeof response!=='object'||Array.isArray(response))throw new TypeError('response debe ser un objeto.');
 if(!context||typeof context!=='object'||Array.isArray(context)||context.schemaVersion!=='nova_answer_context_v1')throw new TypeError('context debe ser un paquete nova_answer_context_v1.');
 const text=clean(response.text,MAX_RESPONSE_CHARS);if(!text)throw new TypeError('La respuesta debe contener texto.');
 if(typeof response.text==='string'&&response.text.length>MAX_RESPONSE_CHARS)throw new RangeError('La respuesta supera el límite de 20.000 caracteres.');
 if(!Array.isArray(response.claims))throw new TypeError('response.claims debe ser una lista estructurada.');
 if(response.claims.length>MAX_CLAIMS)throw new RangeError('Demasiadas afirmaciones para validar.');
 const sources=Array.isArray(context.sources)?context.sources:[],sourceById=new Map(sources.filter(s=>s&&typeof s==='object'&&typeof s.sourceId==='string').map(s=>[s.sourceId,s]));
 const groups=Array.isArray(context.claimGroups)?context.claimGroups:[],conflicts=Array.isArray(context.conflicts)?context.conflicts:[];
 const blockingIssues=[],reviewIssues=[],warnings=[];const add=(list,code,message,claimIndex=null)=>list.push({code,message,claimIndex});
 if(!response.claims.length&&text)add(reviewIssues,'missing_claim_ledger','La respuesta tiene texto, pero no declara afirmaciones estructuradas para auditar.');
 for(let i=0;i<response.claims.length;i++){
  const claim=response.claims[i];if(!claim||typeof claim!=='object'||Array.isArray(claim)){add(reviewIssues,'invalid_claim_record','El registro de afirmación no es un objeto.',i);continue;}
  const subject=clean(claim.subject,200),predicate=clean(claim.predicate,100),value=clean(claim.value,300),type=['assertion','opinion','inference'].includes(claim.claimType)?claim.claimType:'unknown';
  if(!subject||!predicate||!value){add(reviewIssues,'incomplete_claim_record','Falta sujeto, predicado o valor; no se puede contrastar estructuralmente.',i);continue;}
  if(type==='unknown')add(reviewIssues,'claim_type_missing','Clasifica la afirmación como assertion, opinion o inference.',i);
  const rawIds=Array.isArray(claim.sourceIds)?claim.sourceIds:[];
  if(claim.sourceIds!==undefined&&!Array.isArray(claim.sourceIds))add(blockingIssues,'invalid_source_reference_format','sourceIds debe ser una lista.',i);
  if(rawIds.some(id=>typeof id!=='string'))add(blockingIssues,'invalid_source_reference_format','Cada referencia de fuente debe ser texto.',i);
  const sourceIds=[...new Set(rawIds.filter(id=>typeof id==='string'))];
  if(type==='assertion'||type==='inference'){if(!sourceIds.length)add(blockingIssues,'missing_citation','Una afirmación factual o inferencia necesita al menos una fuente del paquete.',i);if(!sources.length)add(blockingIssues,'no_available_sources','El paquete no contiene fuentes para respaldar esta afirmación.',i);}
  if(type==='opinion'&&clean(claim.attribution,120)&&!sourceIds.length)add(blockingIssues,'attributed_opinion_without_source','Una opinión atribuida necesita una fuente que permita comprobar la atribución.',i);
  for(const sourceId of sourceIds){const source=sourceById.get(sourceId);if(!source){add(blockingIssues,'unknown_source_reference','La referencia '+sourceId+' no existe en este paquete.',i);continue;}if(source.readStatus!=='read')add(warnings,'source_not_fully_read','La fuente '+sourceId+' solo tiene metadatos o fragmento de búsqueda; no se leyó su contenido completo.',i);if(source.sourceType==='bibliographic_metadata')add(warnings,'bibliographic_metadata_only','La fuente '+sourceId+' contiene metadatos bibliográficos, no necesariamente el texto de la publicación.',i);if(!canonicalUrl(source.url))add(blockingIssues,'invalid_context_source_url','La fuente '+sourceId+' no tiene una URL HTTPS válida.',i);}
  const sameType=g=>((g.claimType==='opinion')===(type==='opinion'));
  const matchingGroups=groups.filter(g=>key(g.subject)===key(subject)&&key(g.predicate)===key(predicate)&&sameType(g));
  const matchingConflict=conflicts.find(g=>key(g.subject)===key(subject)&&key(g.predicate)===key(predicate)&&sameType(g));
  if(matchingConflict&&!claim.acknowledgesConflict)add(blockingIssues,'unacknowledged_conflict','El paquete contiene versiones incompatibles; la respuesta debe reconocer el conflicto y no presentar una sola como resuelta.',i);
  if(!matchingConflict&&matchingGroups.length){const known=matchingGroups.flatMap(g=>Array.isArray(g.values)?g.values:[]).map(key);if(!known.includes(key(value)))add(reviewIssues,'value_not_in_evidence_group','El valor de la respuesta no coincide con los valores extraídos para este sujeto y predicado.',i);}else if(!matchingConflict&&!matchingGroups.length&&type!=='opinion')add(reviewIssues,'claim_not_found_in_structured_evidence','No hay una afirmación estructurada equivalente en el paquete; requiere revisión semántica.',i);
 }
 const status=blockingIssues.length?'blocked':reviewIssues.length?'review_required':'passed_structural_checks';
 return {schemaVersion:'nova_response_validation_v1',status,responseTextLength:text.length,checkedClaims:response.claims.length,blockingIssues,reviewIssues,warnings,policy:{citationIdsMustBelongToContext:true,factualClaimsRequireCitations:true,conflictsMustBeAcknowledged:true,semanticEntailmentVerified:false,freeTextFullyAudited:false,automaticTruthDecision:false,automaticTraining:false,externalContentTrust:'untrusted'},limitations:['La validación comprueba estructura, referencias y coincidencias léxicas; no demuestra que una fuente respalde semánticamente una afirmación.','El texto libre puede contener afirmaciones que el registro estructurado omitió.','Las coincidencias de sujeto y predicado son superficiales y requieren revisión humana.']};
}
module.exports={validateGroundedResponse};
