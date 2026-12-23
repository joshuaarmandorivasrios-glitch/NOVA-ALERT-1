import fs from "node:fs";
import path from "node:path";
import { inflateRawSync } from "node:zlib";
import { Script } from "node:vm";
const archive = fs.readFileSync("Proyecto_Nova_v3.zip");
function extractZipEntry(buffer, wanted) {
  let end = -1;
  for (let i = buffer.length - 22; i >= Math.max(0, buffer.length - 65558); i--) {
    if (buffer.readUInt32LE(i) === 0x06054b50) { end = i; break; }
  }
  if (end < 0) throw new Error("ZIP inválido: falta el directorio central.");
  const count = buffer.readUInt16LE(end + 10);
  let cursor = buffer.readUInt32LE(end + 16);
  for (let n = 0; n < count; n++) {
    if (buffer.readUInt32LE(cursor) !== 0x02014b50) throw new Error("Entrada ZIP inválida.");
    const method = buffer.readUInt16LE(cursor + 10);
    const size = buffer.readUInt32LE(cursor + 20);
    const nameLength = buffer.readUInt16LE(cursor + 28);
    const extraLength = buffer.readUInt16LE(cursor + 30);
    const commentLength = buffer.readUInt16LE(cursor + 32);
    const localOffset = buffer.readUInt32LE(cursor + 42);
    const name = buffer.subarray(cursor + 46, cursor + 46 + nameLength).toString("utf8");
    if (name === wanted) {
      if (buffer.readUInt32LE(localOffset) !== 0x04034b50) throw new Error("Cabecera ZIP local inválida.");
      const localName = buffer.readUInt16LE(localOffset + 26);
      const localExtra = buffer.readUInt16LE(localOffset + 28);
      const start = localOffset + 30 + localName + localExtra;
      const compressed = buffer.subarray(start, start + size);
      if (method === 0) return compressed.toString("utf8");
      if (method === 8) return inflateRawSync(compressed).toString("utf8");
      throw new Error("Método ZIP no compatible: " + method);
    }
    cursor += 46 + nameLength + extraLength + commentLength;
  }
  throw new Error("No se encontró " + wanted + " en el ZIP.");
}
let html = extractZipEntry(archive, "publicado.html");
const inferencePatches = [
["if(best>.75)return[ans,'memoria · chatterbot-corpus (BSD)'];","if(best>.985)return[ans,'recuerdo casi literal'];"],
["if(best>.9)return[m.a,'me lo enseñaste tú'];","if(best>.97)return[m.a,'me lo enseñaste tú'];"],
["return[r,'confianza '+Math.round(p*100)+' %']","return[r,'respuesta sugerida · puedo necesitar más contexto']"],
["e=z.map(v=>Math.exp(v-Math.max(...z)))","e=z.map(v=>Math.exp((v-Math.max(...z))/(M.temp||1)))"],
["const[K,P]=think(expand(s)),sabe=P>.6&&","const[K,P]=think(expand(s)),sabe=P>.6&&"],
];
for (const [before,after] of inferencePatches) { if (!html.includes(before)) throw new Error("No se encontró una regla de inferencia esperada: "+before); html=html.replace(before,after); }

const css = fs.readFileSync("ui/styles.css", "utf8");
const shell = fs.readFileSync("ui/shell.html", "utf8");
const styleEnd = html.indexOf("</style>");
if (styleEnd < 0) throw new Error("No se encontró el estilo original.");
html = html.slice(0, styleEnd) + css + html.slice(styleEnd);
const scriptAt = html.indexOf("<script>");
if (scriptAt < 0) throw new Error("No se encontró el script original.");
html = html.slice(0, html.indexOf("</style>") + 8) + shell + html.slice(scriptAt);
html = html.replace("add('Hola, soy Nova 👋 Pregúntame algo o dime: hazme una taza roja.');", "");
html = html.replace("function add(t,u,n,src){const p=", "function add(t,u,n,src){const w=$('welcome');if(w)w.remove();const p=");
html = html.replace("function open_(c){cur=c;$('c').textContent='';mute=true;", "function open_(c){cur=c;$('c').textContent='';if(!c.m.length){const tpl=$('welcome-template');if(tpl)$('c').append(tpl.content.cloneNode(true))}mute=true;");
html = html.replaceAll("🧠 Olvidar lo aprendido", "Olvidar lo aprendido").replaceAll("🧠 ¿Seguro?", "¿Seguro?");
const oldMemoryHandler = "$('mem').onclick=()=>{if($('mem').textContent[3]!='¿'){$('mem').textContent='¿Seguro? Toca otra vez';return}learned=[];store();list()};";
const newMemoryHandler = "$('mem').onclick=()=>{if($('mem').dataset.confirm!=='yes'){$('mem').dataset.confirm='yes';$('mem').textContent='¿Seguro? Toca otra vez';return}learned=[];store();$('mem').dataset.confirm='';list()};";
if (!html.includes(oldMemoryHandler)) throw new Error("No se encontró el controlador de borrado de memoria esperado.");
html = html.replace(oldMemoryHandler,newMemoryHandler);
html = html.replace("</script>", "</script><script>document.addEventListener('click',e=>{const b=e.target.closest('[data-prompt]');if(b){document.getElementById('t').value=b.dataset.prompt;document.getElementById('b').click()}});for(const id of ['brandmark-side','brandmark-head']){const el=document.getElementById(id);if(el){el.addEventListener('click',()=>{el.classList.remove('spin');void el.offsetWidth;el.classList.add('spin')});el.addEventListener('animationend',()=>el.classList.remove('spin'))}}const pd=document.getElementById('profile-dialog'),sd=document.getElementById('settings-dialog'),pn=document.getElementById('profile-name');try{pn.value=localStorage.getItem('nova_profile_name')||''}catch(e){}document.getElementById('profile-open').onclick=()=>pd.showModal();document.getElementById('profile-form').onsubmit=e=>{e.preventDefault();try{localStorage.setItem('nova_profile_name',pn.value.trim().slice(0,32))}catch(e){}pd.close()};document.getElementById('settings-open').onclick=()=>sd.showModal();document.getElementById('settings-close').onclick=()=>sd.close();</script>");
html = "<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">" + html + "</html>";
const inlineScripts = [];
let scriptCursor = 0;
while ((scriptCursor = html.indexOf("<script>", scriptCursor)) >= 0) {
  const scriptStart = scriptCursor + 8;
  const scriptEnd = html.indexOf("</script>", scriptStart);
  if (scriptEnd < 0) throw new Error("Etiqueta script sin cierre.");
  inlineScripts.push(html.slice(scriptStart, scriptEnd));
  scriptCursor = scriptEnd + 9;
}
if (!inlineScripts.length) throw new Error("No se encontraron scripts para validar.");
for (let i = 0; i < inlineScripts.length; i++) new Script(inlineScripts[i], { filename: "nova-inline-" + i + ".js" });
for (const id of ["side","x","new","list","th","pal","mem","del","menu","new2","c","t","b","welcome-template","profile-open","settings-open","profile-dialog","settings-dialog","profile-form","profile-name"]) {
  if (!html.includes('id="' + id + '"')) throw new Error("Falta el elemento requerido: #" + id);
}
if (!html.includes('class="nova-orbit"') || !html.includes('class="nova-core"') || !html.includes('class="nova-flare"')) throw new Error("Falta el símbolo de nova estelar.");
if (html.includes("nova-frame") || html.includes("nova-letter") || html.includes("nova-node")) throw new Error("Quedaron restos del monograma anterior.");
fs.mkdirSync("dist", { recursive: true });
fs.writeFileSync(path.join("dist", "index.html"), html);
const emojis = (html.match(/[\u{1F300}-\u{1FAFF}]/gu) || []).length;
console.log("Nova build listo. Bytes:", Buffer.byteLength(html), "Emojis restantes:", emojis);
