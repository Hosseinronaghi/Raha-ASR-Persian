// A separate instance per job keeps native memory isolated and reclaimable on cancellation.
let core, pending=new Float32Array(0), elapsed=0, limit=24*16000, width;
async function loadWhisper(bytes,kind,beam){
 core=await WhisperCore({printErr:()=>{}});
 const p=core._malloc(bytes.length);
 if(!p)throw Error('memory');
 try{
  core.HEAPU8.set(bytes,p);
  if(!core._boot(p,bytes.length))throw Error('Whisper model');
 }finally{core._free(p)}
 limit=(kind==='live'?8:24)*16000;width=beam;
}
function recognize(x,offset,beam){
 let energy=0;
 for(let i=0;i<x.length;i++)energy+=x[i]*x[i];
 if(x.length<1600||energy<1e-7*x.length)return [];
 const p=core._malloc(x.byteLength);
 if(!p)throw Error('memory');
 try{
  core.HEAPF32.set(x,p>>2);
  const q=core._transcribe(p,x.length,beam);
  if(!q)throw Error('Whisper decode');
  const out=[], duration=x.length/16000;
  for(const line of core.UTF8ToString(q).split('\n')){
   const m=/^(\d+) (\d+) (.+)$/.exec(line);
   if(!m||!m[3].trim())continue;
   const tokens=m[3].trim().split(/\s+/);
   const start=Math.min(duration-.01,+m[1]/100),end=Math.min(duration,Math.max(start+.01,+m[2]/100));
   const step=(end-start)/tokens.length;
   tokens.forEach((text,i)=>out.push({text,start:offset+start+i*step,end:offset+start+(i+1)*step,join:false}));
  }
  return out;
 }finally{core._free(p)}
}
function whisperChunk(x,last){
 if(x){
  const arr=new Float32Array(pending.length+x.length);
  arr.set(pending);arr.set(x,pending.length);pending=arr;
 }
 const events=[];
 while(pending.length>=limit||(last&&pending.length)){
  let cut=Math.min(limit,pending.length);
  if(cut===limit&&!last){
   let best=Infinity;
   for(let i=limit-32000;i<=limit;i+=800){
    let e=0;for(let j=i-800;j<i;j++)e+=pending[j]*pending[j];
    if(e<=best){best=e;cut=i}
   }
  }
  const words=recognize(pending.subarray(0,cut),elapsed,width);
  if(words.length)events.push({type:'commit',words});
  elapsed+=cut/16000;pending=pending.slice(cut);
 }
 return events;
}
