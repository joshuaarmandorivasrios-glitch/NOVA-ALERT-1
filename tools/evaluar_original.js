// Uso: node evaluar.js pagina.html  (red sola, sistema completo y diccionario)
const fs=require('fs'),h=fs.readFileSync(process.argv[2],'utf8').split('<script>')[1].split('</script>')[0];
const el=()=>({value:'',style:{},classList:{add(){},remove(){}},append(){},remove(){},scrollIntoView(){}}),E={};
global.document={documentElement:el(),getElementById:i=>E[i]??=el(),createElement:el};global.localStorage={getItem:()=>null,setItem(){}};global.window={};
const P=JSON.parse(fs.readFileSync('pruebas_reservadas.json')),terms=JSON.parse(fs.readFileSync('ejemplos60.json')).terms;
const names=[...fs.readFileSync('variaciones.txt','utf8').trim().split('\n')].map(l=>l.split(':')[0]);
eval(h+`;const out={};for(const[set,L]of Object.entries(P)){let red=0,sis=0;const conf=[];for(const[q,i]of L){const k=think(expand(q))[0],r=answer(q)[0];if(k==i)red++;else conf.push(q+' -> '+M.ans[k].slice(0,30));if(r==M.ans[i])sis++}out[set]={total:L.length,red,sistema:sis,errores:conf}}
const F=[t=>'oye y que significa '+t,t=>'bro que es '+t,t=>'no se que quieren decir con '+t,t=>t+'??'];let ok=0,n=0;terms.forEach(([t,d],i)=>{n++;if(answer(F[i%4](t))[0].includes(d))ok++});out.diccionario={total:n,aciertos:ok};console.log(JSON.stringify(out))`);
