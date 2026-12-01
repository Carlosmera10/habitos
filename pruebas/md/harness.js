// Compara el Markdown de la app con el de Habitica (habitica-markdown 4.1.0 / markdown-it 14)
// Requisitos: npm install jsdom habitica-markdown@4.1.0 en la carpeta que indique HMD (por defecto /tmp/hmd/node_modules)
const path=require('path');
const HMD=process.env.HMD||'/tmp/hmd/node_modules';
const {JSDOM}=require(path.join(HMD,'jsdom'));
const md=require(path.join(HMD,'habitica-markdown'));
const fs=require('fs');
const dom=new JSDOM('<!doctype html><body></body>',{runScripts:'outside-only'}); const w=dom.window;
/* Se prueba el código tal y como está en index.html: la sección «Markdown de Habitica» (con EMOJI_DATA) */
const html=fs.readFileSync(process.env.HABITOS_HTML||path.join(__dirname,'..','..','index.html'),'utf8');
const i0=html.indexOf('/* ================= Markdown de Habitica'), i1=html.indexOf('/* ================= Habitica (fase 4)');
const e0=html.indexOf('const EMOJI_DATA='), e1=html.indexOf('\n',e0);
const sec=html.slice(i0,i1);
const code=(sec.includes('const EMOJI_DATA=')?'':html.slice(e0,e1)+'\n')+sec
 +'\nwindow.__md={mdPlain,mdFrag,mdEl,mdInline,mdBlocks};';
w.el=(tag,cls,txt)=>{ const e=w.document.createElement(tag); if(cls) e.className=cls; if(txt!=null) e.textContent=txt; return e; };
w.eval(code);
const {mdPlain,mdEl,mdFrag}=w.__md;
const norm=s=>s.replace(/\s+/g,' ').trim();
function canon(node,mode){ // mode: 'ref' | 'mine'
  let out='';
  for(const n of node.childNodes){
    if(n.nodeType===3){ out+=n.textContent.replace(/\s+/g,' '); continue; }
    if(n.nodeType!==1) continue;
    const t=n.tagName.toLowerCase(), cls=n.className||'';
    if(mode==='ref'&&t==='span'&&cls.includes('emoji-native')){ out+=n.textContent; continue; }
    if(t==='a'&&(cls.includes('markdown-img-link')||cls.includes('md-img'))){ const alt=mode==='ref'?(n.querySelector('img')?n.querySelector('img').getAttribute('alt'):''):n.textContent; out+=`[IMG:${alt||'imagen'}]`; continue; }
    if(t==='img'){ out+=`[EMO:${n.getAttribute('alt')}]`; continue; }
    let tag=t;
    if(/^h[1-6]$/.test(t)) tag='h';
    if(t==='p'&&cls.includes('md-h')) tag='h';
    if(t==='del') tag='s';
    if(t==='span') { out+=canon(n,mode); continue; }
    let attr='';
    if(t==='a'){ let h=n.getAttribute('href')||''; h=h.replace(/^(https?:\/\/|ftp:\/\/|mailto:[^@]*@)?([^/?#]+)/,(m0,pre,host)=>(pre||'')+host.split('.').map(x=>x.startsWith('xn--')?require('url').domainToUnicode(x)||x:x).join('.')); try{ h=decodeURI(h); }catch(e){} attr=' '+h.replace(/^http:\/\//,'').replace(/\/$/,''); }
    if(t==='ol'&&n.getAttribute('start')) attr=' start='+n.getAttribute('start');
    if(t==='pre'){ out+=`<pre>${n.textContent.replace(/\n$/,'')}</pre>`; continue; }
    if(t==='code'){ out+=`<code>${n.textContent}</code>`; continue; }
    out+=`<${tag}${attr}>`+canon(n,mode)+`</${tag}>`;
  }
  return out;
}
const tidy=s=>s.replace(/ *<br><\/br> */g,'<br><\/br>').replace(/ *(<\/?(?:p|h|ul|ol|li|blockquote|hr|pre)[^>]*>) */g,'$1').replace(/\s+/g,' ').trim();
function refPlain(div){ // texto como lo deja mdPlain: listas numeradas con su número, imágenes con su alt
  const c=div.cloneNode(true);
  c.querySelectorAll('span.emoji-native').forEach(s=>s.replaceWith(s.textContent));
  c.querySelectorAll('img').forEach(i=>i.replaceWith(i.getAttribute('alt')==='melior'?'':(i.getAttribute('alt')||'')));
  c.querySelectorAll('ol').forEach(o=>{ let k=Number(o.getAttribute('start')||1); for(const li of o.children){ li.prepend(`${k++}. `); } });
  c.querySelectorAll('p,li,h1,h2,h3,h4,h5,h6,blockquote,pre,br').forEach(e=>{ e.append(' '); });
  return norm(c.textContent);
}
function check(text){
  const res={text,ok:true,diffs:[]};
  const r=w.document.createElement('div'); r.innerHTML=md.render(text);
  const mine=mdEl('div','',text,true);
  const a=tidy(canon(r,'ref')), b=tidy(canon(mine,'mine'));
  if(a!==b){ res.ok=false; res.diffs.push(['estructura',a,b]); }
  const pa=refPlain(r), pb=mdPlain(text);
  if(pa!==pb){ res.ok=false; res.diffs.push(['texto',pa,pb]); }
  // Una línea (títulos): mismo texto que el texto limpio y sin símbolos sueltos de más
  const f=w.document.createElement('div'); f.append(mdFrag(text));
  const ft=norm(f.textContent.replace(/^• /,'').replace(/ • /g,' '));
  if(ft!==pb.replace(/ • /g,' ')&&!(f.querySelector('img'))){ res.ok=false; res.diffs.push(['título',pb,ft]); }
  return res;
}
module.exports={check,md,w};
if(require.main===module){
  const cases=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  let bad=0; for(const c of cases){ const r=check(c); if(!r.ok){ bad++; if(bad<=60) console.log(JSON.stringify(c), '\n   ', r.diffs.map(d=>d[0]+':\n      ref : '+d[1]+'\n      mío : '+d[2]).join('\n    ')); } }
  console.log(`\n${cases.length-bad}/${cases.length} iguales`);
}
