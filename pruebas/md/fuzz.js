const {check}=require('./harness.js');
let seed=Number(process.argv[3]||1); const rnd=()=>{ seed=(seed*1103515245+12345)&0x7fffffff; return seed/0x7fffffff; };
const pick=a=>a[Math.floor(rnd()*a.length)];
const inline=['leer','agua','20','min','día','x','foo','bar',' ',' ',' ','*','**','***','_','__','~','~~','`','``','[',']','(',')','![',':smile:',':+1:',':tada:',':no_existe:',':','http://a.com','https://habitica.com/x_y','www.b.org','x@y.com','example.com','\\','\\*','&amp;','&copy;','&#65;','!','.',',','?','"',"'",'<','>','<http://z.io>','@usuario','#tag','$','%','á','ñ','😀','-','+','='];
const lines=['- ','* ','+ ','1. ','2) ','# ','## ','> ','    ','',''];
const N=Number(process.argv[2]||3000), multi=process.argv[4]==='multi';
let bad=0; const ex={};
for(let i=0;i<N;i++){
  let s='';
  const nl=multi?1+Math.floor(rnd()*4):1;
  for(let l=0;l<nl;l++){ if(l) s+=rnd()<0.3?'\n\n':'\n'; if(multi&&rnd()<0.4) s+=pick(lines); const n=1+Math.floor(rnd()*10); for(let k=0;k<n;k++) s+=pick(inline); }
  const r=check(s);
  if(!r.ok){ bad++; const kind=r.diffs.map(d=>d[0]).join('+'); ex[kind]=ex[kind]||[]; if(ex[kind].length<12) ex[kind].push([s,r.diffs]); }
}
for(const [k,v] of Object.entries(ex)){ console.log('=== '+k); for(const [s,d] of v) console.log(JSON.stringify(s),'\n   '+d.map(x=>x[0]+'\n      ref: '+x[1]+'\n      mío: '+x[2]).join('\n   ')); }
console.log(`\n${N-bad}/${N} iguales`);
