// Raha Voice • GPL-3.0-or-later. TinyASR's C/WebAssembly API, single-threaded worker.
let api, heap, model, file, live, language, lid;
const buf=()=>new Uint8Array(heap.buffer);
function string(p) {
  if (!p) return '';
  let b=buf(), end=b.indexOf(0,p);
  return new TextDecoder().decode(b.subarray(p,end));
}
function block(array,fn) {
  const bytes=new Uint8Array(array.buffer,array.byteOffset,array.byteLength);
  const p=api.tinyasr_alloc(bytes.length);
  try {buf().set(bytes,p); return fn(p,bytes.length)}
  finally {api.tinyasr_dealloc(p,bytes.length)}
}
function checked(fn){
  return block(new Uint8Array(512),(p,n)=>{
    const value=fn(p,n); if(!value) throw Error(string(p)||'TinyASR'); return value;
  })
}
function identify(samples){
  const count=api.tinylid_num_languages(lid);
  return block(samples,p=>block(new Float32Array(count),q=>{
    if(api.tinylid_predict(lid,p,samples.length,16000,0,q)!==0) throw Error('TinyLID');
    return Array.from(new Float32Array(heap.buffer,q,count),(score,i)=>({lang:string(api.tinylid_language(lid,i)),score})).sort((a,b)=>b.score-a.score);
  }));
}
function drain(handle=file){
  let p, words=[];
  while((p=api.tinyasr_file_next(handle))) words.push(...JSON.parse(string(p)));
  return words.length?[{type:'commit',words}]:[];
}
async function request({op,code,weights,para,vad,lang,x,kind,hints,beam}){
  if(op==='whisper')return await loadWhisper(weights,kind,beam);
  if(typeof core!=='undefined'&&core){
    if(op==='push'||op==='finish')return whisperChunk(x,op==='finish');
    if(op==='retry'){
      pending=new Float32Array(0);elapsed=0;width=beam;
      return whisperChunk(x,true).flatMap(e=>e.words);
    }
  }
  if(op==='init'){
    const result=await WebAssembly.instantiate(code,{env:{now:()=>performance.now()/1000}});
    api=result.instance.exports; heap=api.memory;
  } else if(op==='detect'){
    if(!lid) lid=block(weights,(p,n)=>api.tinylid_load(p,n));
    if(!lid) throw Error('TinyLID');
    return identify(x);
  } else if(op==='start'){
    model=block(weights,(a,n)=>block(vad,(v,k)=>checked((p,m)=>api.tinyasr_load(a,n,v,k,p,m))));
    block(para,(a,n)=>block(new Uint8Array(256),(p,m)=>api.tinyasr_set_para(model,a,n,p,m)));
    block(new TextEncoder().encode(lang+'\0'),l=>{
      if(kind==='live') live=checked((p,m)=>api.tinyasr_session_new(model,l,api.tinyasr_clock(),beam,0,p,m));
      else file=checked((p,m)=>api.tinyasr_file_new(model,l,beam,p,m));
    });
    if(beam>1&&hints)block(new TextEncoder().encode(hints+'\0'),p=>{
      if(live)api.tinyasr_session_set_context(live,p,0,0,0.85);
      else api.tinyasr_file_set_context(file,p,0,0,0.85);
    });
  } else if(op==='push'){
    return block(x,p=>{
      if(live) return JSON.parse(string(api.tinyasr_session_push(live,p,x.length)));
      api.tinyasr_file_push(file,p,x.length); return drain();
    });
  } else if(op==='retry'){
    const f=block(new TextEncoder().encode(lang+'\0'),l=>checked((p,m)=>api.tinyasr_file_new(model,l,beam,p,m)));
    try{
      const result=[];
      for(let i=0;i<x.length;i+=32000){
        const ch=x.subarray(i,i+32000);
        block(ch,p=>api.tinyasr_file_push(f,p,ch.length));result.push(...drain(f));
      }
      api.tinyasr_file_finish(f);result.push(...drain(f));return result.flatMap(e=>e.words);
    }finally{api.tinyasr_file_free(f)}
  } else if(op==='finish'){
    if(live) return JSON.parse(string(api.tinyasr_session_finish(live)));
    api.tinyasr_file_finish(file); return drain();
  }
}
onmessage=async e=>{
  const id=e.data.id;
  try {postMessage({id,data:await request(e.data)})}
  catch(error){postMessage({id,error:String(error)})}
};
