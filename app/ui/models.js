'use strict';
// Model entries use the existing profile. Store only the changed layers for imported Lite models.
const AI=(()=>{
 const options=[
  {id:'stock',name:'TinyASR',ver:'v2',size:35815700},
  {id:'lite800',name:'Raha Lite · 800',ver:'800',size:Lite.models.lite800.bytes},
  {id:'lite850',name:'Raha Lite · 850',ver:'850',size:Lite.models.lite850.bytes},
  {id:'base',name:'Raha Base',ver:'Whisper Base Q5_1',size:59707625,hash:'422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898'},
  {id:'small',name:'Raha Small',ver:'Whisper Small Q5_1',size:190085487,hash:'ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb'},
  {id:'raha',name:'Raha 0.3',ver:'159 Δ',size:2496}
 ];
 const whisper=id=>id==='base'||id==='small';
 const local=id=>/^lite-[a-f0-9]{64}$/.test(id);
 const key=id=>'ai/'+id;
 const all=()=>options.concat(installed.filter(k=>k.startsWith('ai/')&&local(k.slice(3))).map(k=>({id:k.slice(3),name:'Raha Lite · '+k.slice(8,16),ver:'SHA-256',size:547008})));
 const ready=m=>!m.hash||installed.includes(key(m.id));
 const available=()=>all().filter(ready);
 const active=()=>available().find(m=>m.id===opt.faModel)?.id||'stock';
 const label=id=>all().find(m=>m.id===id)?.name||'TinyASR';
 function sync(){
  $('ai').textContent=t('مدل فارسی','Persian model')+'   ·   '+label(active())+'   ▾';
  $('ai').onclick=show;
 }
 function select(id){opt.faModel=id;sync()}
 const digest=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
 async function inflate(blob,limit,format='gzip'){
  const r=blob.stream().pipeThrough(new DecompressionStream(format)).getReader(),bytes=new Uint8Array(limit);
  let n=0;
  try{for(;;){const {done,value}=await r.read();if(done)break;bytes.set(value,n);n+=value.length}}
  finally{await r.cancel().catch(()=>{})}
  return bytes.subarray(0,n);
 }
 // Read only fa.tzf.gz from a conventional single-disk ZIP. Never extract paths to disk.
 async function fromZip(file){
  const tail=new DataView(await file.slice(Math.max(0,file.size-65557)).arrayBuffer());
  let p=tail.byteLength-22;
  while(p>=0&&tail.getUint32(p,true)!==0x06054b50)p--;
  if(p<0)throw Error('ZIP');
  const count=tail.getUint16(p+10,true),size=tail.getUint32(p+12,true),pos=tail.getUint32(p+16,true);
  if(count>2048||size>2e6)throw Error('ZIP');
  const d=new DataView(await file.slice(pos,pos+size).arrayBuffer());
  for(let i=0,k=0;i<count;i++){
   if(d.getUint32(k,true)!==0x02014b50)throw Error('ZIP');
   const len=d.getUint16(k+28,true),name=new TextDecoder().decode(new Uint8Array(d.buffer,k+46,len));
   if(/(^|\/)fa\.tzf\.gz$/.test(name)){
    const meth=d.getUint16(k+10,true),bytes=d.getUint32(k+20,true),start=d.getUint32(k+42,true);
    const h=new DataView(await file.slice(start,start+30).arrayBuffer());
    if(h.getUint32(0,true)!==0x04034b50||bytes>45e6||![0,8].includes(meth))throw Error('ZIP');
    const off=start+30+h.getUint16(26,true)+h.getUint16(28,true);
    const payload=file.slice(off,off+bytes);
    return meth===0?payload:new Blob([await inflate(payload,45e6,'deflate-raw')]);
   }
   k+=46+len+d.getUint16(k+30,true)+d.getUint16(k+32,true);
  }
  throw Error('fa.tzf.gz');
 }
 async function importModel(file){
  if(!file||file.size>300e6)throw Error('size');
  const m=options.find(v=>v.hash&&v.size===file.size);
  let id,blob;
  if(m){
   if(await digest(await file.arrayBuffer())!==m.hash)throw Error('SHA-256');
   id=m.id;blob=new Blob([file]);
  }else{
   const f=(await file.slice(0,2).text())==='PK'?await fromZip(file):file;
   if(f.size>45e6)throw Error('size');
   const x=await inflate(f,FaAdapt.bytes);
   if(x.length!==FaAdapt.bytes)throw Error('size');
   const hash=await digest(x),{w,s,b}=Lite;
   const view=new DataView(x.buffer);
   for(let i=0;i<1056;i++){
    const scale=view.getUint16(s+2*i,true),bias=view.getFloat32(b+4*i,true);
    if(!scale||scale>=0x7c00||!Number.isFinite(bias)||Math.abs(bias)>1e4)throw Error('weights');
   }
   blob=new Blob([x.slice(w,s+2112),x.slice(b,b+4224)]);
   x.fill(0,w,s+2112);x.fill(0,b,b+4224);
   if(await digest(x)!==Lite.masked)throw Error('TinyASR');
   id='lite-'+hash;
  }
  await store('models','put',blob,key(id));await refresh();sync();return id;
 }
 async function patch(bytes,id){
  if(id==='stock')return;
  const info=Lite.models[id],{w,s,b}=Lite;
  const delta=info?await unpack(id+'.gz'):new Uint8Array(await (await store('models','get',key(id))).arrayBuffer());
  if(delta.length!==547008)throw Error('Lite size');
  bytes.set(delta.subarray(0,s+2112-w),w);bytes.set(delta.subarray(s+2112-w),b);
  if(await digest(bytes)!==(info?.hash||id.slice(5)))throw Error('Lite integrity');
 }
 async function workerURL(id){
  const files=whisper(id)?['whisper.js','whisper-worker.js','engine.js']:['engine.js'];
  return URL.createObjectURL(new Blob(await Promise.all(files.map(async f=>(await (await fetch(f)).text())+'\n')),{type:'text/javascript'}));
 }
 async function start(lang,id,kind,beam){
  if(lang==='fa'&&whisper(id)){
   const weights=new Uint8Array(await (await store('models','get',key(id))).arrayBuffer());
   if(await digest(weights)!==options.find(m=>m.id===id).hash)throw Error('Whisper integrity');
   return ['whisper',{weights,kind,beam}];
  }
  const [weights,vad,para]=await Promise.all([languages[lang].file,'silero_vad.onnx.gz','tinypar.tpar.gz'].map(unpack));
  await applyPersianModel(weights,lang,id);
  return ['start',{weights,vad,para,kind,beam,lang,hints:lang==='fa'?Farsi.context(opt.names||'',opt.dict||''):''}];
 }
 async function run(samples,id,beam=1,lang='fa',signal){
  const url=await workerURL(id),w=new Worker(url);URL.revokeObjectURL(url);
  let rejectCall;
  const stop=()=>{w.terminate();rejectCall?.(Error('cancel'))};
  signal?.addEventListener('abort',stop);
  const send=(op,args={})=>new Promise((resolve,reject)=>{
   if(signal?.aborted)return reject(Error('cancel'));
   rejectCall=reject;w.onmessage=e=>e.data.error?reject(Error(e.data.error)):resolve(e.data.data);w.onerror=reject;
   w.postMessage({op,...args},Object.values(args).filter(x=>ArrayBuffer.isView(x)).map(x=>x.buffer));
  });
  try{
   if(lang!=='fa'||!whisper(id))await send('init',{code:await(await fetch('data/tinyasr.wasm')).arrayBuffer()});
   await send(...await start(lang,id,'file',beam));
   const ev=await send('push',{x:samples.slice()});
   return join(ev.concat(await send('finish')).flatMap(e=>e.words||[]));
  }finally{signal?.removeEventListener('abort',stop);w.terminate()}
 }
 function wer(reference,hypothesis){
  const tokens=x=>x.normalize('NFKC').toLowerCase().replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/[\u064b-\u065f]/g,'').replace(/\u200c/g,' ').replace(/[۰-۹]/g,d=>String(d.charCodeAt(0)-1776)).replace(/[٠-٩]/g,d=>String(d.charCodeAt(0)-1632)).match(/[\p{L}\p{N}]+/gu)||[];
  const a=tokens(reference),b=tokens(hypothesis);
  if(!a.length)return null;
  let row=Array.from({length:b.length+1},(_,j)=>j);
  for(let i=0;i<a.length;i++){
   const next=[i+1];
   for(let j=0;j<b.length;j++)next.push(Math.min(next[j]+1,row[j+1]+1,row[j]+Number(a[i]!==b[j])));
   row=next;
  }
  return Math.round(row[b.length]/a.length*1000)/10;
 }
 function compare(){
  modal(t('مقایسهٔ مدل‌ها','Compare models'));
  body.append(make('p',t('تا ۲۰ ثانیه از ابتدای فایل در حالت سریع بررسی می‌شود. برای محاسبهٔ درصد خطای واژه‌ها، متن دقیق همان بخش را وارد کنید. فاصله و نیم‌فاصله یکسان‌اند. خطای کمتر بهتر است.','Tests the first 20 seconds in Fast mode. Enter the matching reference for word error rate. Half-spaces count as spaces. Lower is better.')));
  const ref=make('textarea'),pick=make('input'),list=make('div','','choices'),res=make('div');
  ref.maxLength=3000;ref.placeholder=t('متن مرجع (اختیاری)','Reference (optional)');pick.type='file';pick.id='compareFile';pick.hidden=true;
  const choose=button(t('انتخاب صدا یا ویدئو','Choose audio or video'),()=>pick.click());
  choose.className='chooseSample';pick.onchange=()=>{choose.textContent=pick.files[0]?.name||t('انتخاب فایل','Choose file')};
  for(const m of available()){
   const l=make('label'),c=make('input');c.type='checkbox';c.value=m.id;c.checked=m.id!=='raha'&&!local(m.id)||m.id===active();
   l.append(c,m.name);list.append(l);
  }
  const go=button(t('آغاز مقایسه','Run comparison'),async()=>{
   const f=pick.files[0],ids=[...list.querySelectorAll(':checked')].map(c=>c.value);
   if(!f||!ids.length){res.textContent=t('فایل و مدل را انتخاب کنید.','Choose audio and models.');return}
   const ctl=new AbortController(),stop=()=>ctl.abort();
   dialog.addEventListener('close',stop,{once:true});go.disabled=choose.disabled=pick.disabled=ref.disabled=true;back.onclick=stop;
   back.textContent=t('توقف','Stop');res.replaceChildren();
   try{
    const parts=[];for await(const [x] of decode(f,0,20))parts.push(x);
    const samples=combine(parts).slice(0,320000);if(!samples.length)throw Error();
    for(const id of ids){
     if(ctl.signal.aborted)break;
     const card=make('div','','modelcard'),note=make('small',t('در حال اجرا…','Running…'));
     card.append(make('strong',label(id)),note);res.append(card);
     const begin=performance.now();
     try{
      const text=await run(samples,id,1,'fa',ctl.signal),ms=performance.now()-begin,rate=wer(ref.value,text);
      note.textContent=num(Math.round(ms)/1000)+' s · '+num(Math.round(samples.length/16/ms*100)/100)+'× · WER '+(rate==null?'—':num(rate)+'%');
      card.append(make('p',text||t('بدون نتیجه','No speech')));
     }catch{note.textContent=ctl.signal.aborted?t('لغو شد','Canceled'):t('اجرا ناموفق بود. حافظه و WebView را بررسی کنید.','Failed. Check memory and WebView.')}
    }
   }catch{res.textContent=t('خواندن فایل ممکن نشد','Unable to decode file')}
   finally{
    dialog.removeEventListener('close',stop);go.disabled=choose.disabled=pick.disabled=ref.disabled=false;
    back.onclick=show;back.textContent=t('بازگشت','Back');
   }
  }),back=button(t('بازگشت','Back'),show);
  go.id='runCompare';go.className='primary';res.id='scores';
  body.append(list,ref,pick,choose,go,back,res);
 }
 function show(){
  modal(t('مدل‌های فارسی','Persian models'));
  const intro=make('p',t('تبدیل صدا روی دستگاه انجام می‌شود. نسخه‌های Lite آزمایشی‌اند. Base و Small از وزن‌های اصلی Whisper استفاده می‌کنند، کندترند و به حافظهٔ بیشتری نیاز دارند. برای فایل طولانی ابتدا Lite را امتحان کنید.','Audio stays on this device. Lite builds are experimental. Base and Small use original Whisper weights and can be slow and memory-intensive. Try Lite for long recordings.'));
  const imp=make('input');imp.type='file';imp.hidden=true;imp.id='importModel';
  const toolbar=make('div','','modelTools'),status=make('small'),cards=make('div');
  const add=button(t('نصب از فایل','Import file'),()=>imp.click()),test=button(t('مقایسهٔ سرعت و دقت','Compare speed and accuracy'),compare);
  test.id='compare';test.className='primary';toolbar.append(test,add);
  body.append(intro,toolbar,imp,make('small',t('برای به‌روزرسانی Lite فایل fa.tzf.gz یا بستهٔ ZIP خروجی آموزش را انتخاب کنید. نسخه‌های قبلی برای بازگشت می‌مانند. دانلود Whisper از Hugging Face تنها یک بار لازم است.','Import Lite via fa.tzf.gz or the exported ZIP. Previous versions stay available. Download Whisper once from Hugging Face or import matching Q5_1 .bin files.')),status,cards);
  status.setAttribute('role','status');status.setAttribute('aria-live','polite');
  async function installTask(get){
   const ctl=new AbortController(),stop=()=>ctl.abort(),cancel=button(t('لغو','Cancel'),stop);
   dialog.addEventListener('close',stop,{once:true});
   const disable=[...body.querySelectorAll('button:enabled')];disable.forEach(b=>b.disabled=true);
   toolbar.append(cancel);status.textContent=t('آماده‌سازی…','Preparing…');status.scrollIntoView({block:'nearest'});
   try{
    const file=await get(ctl.signal);if(ctl.signal.aborted)return;
    cancel.remove();status.textContent=t('در حال بررسی مدل…','Checking model…');
    const id=await importModel(file);
    if(cards.isConnected&&dialog.open){show();body.querySelector('[role=status]').textContent=label(id)+' · '+t('نصب شد. برای استفاده انتخابش کنید.','Installed. Select to use.')}
   }catch(e){
    status.textContent=ctl.signal.aborted?t('لغو شد','Canceled'):t('نصب نشد. فایل، اینترنت یا فضای خالی را بررسی کنید.','Install failed. Check file, network or storage.')+' '+e.message;
   }finally{cancel.remove();dialog.removeEventListener('close',stop);disable.forEach(b=>b.disabled=false)}
  }
  imp.onchange=()=>{const f=imp.files[0];imp.value='';if(f)installTask(()=>f)};
  for(const m of all()){
   const used=m.id===active(),ok=ready(m),card=make('section','','modelcard'+(used?' chosen':''));
   card.dataset.id=m.id;
   const name=make('strong',m.name);name.dir='auto';
   const desc=m.id==='stock'?t('اصلی · پیش‌فرض','Original · Default'):m.id==='lite800'?t('بهترین ذخیره تا گام ۸۵۰','Best checkpoint through step 850'):m.id==='lite850'?t('آخرین ذخیره · آموزش ناتمام','Latest checkpoint · Training incomplete'):m.id==='raha'?t('تنظیم قدیمی ۱۵۹ پارامتر','Legacy 159-bias adjustment'):local(m.id)?t('نسخهٔ واردشده','Imported version'):m.ver;
   let size=m.id==='raha'?'2.5 KiB':num(Math.round(m.size/1048576*100)/100)+' MiB';
   if(m.id.startsWith('lite'))size='+'+size;
   card.append(name,make('small',desc+' · '+size+' · '+(m.hash||local(m.id)?(ok?t('نصب‌شده','Installed'):t('اختیاری','Optional')):t('همراه برنامه','Included'))));
   const actions=make('div','','modelTools');
   if(ok){
    const use=button(used?t('فعال','Active'):t('انتخاب','Select'),()=>{select(m.id);show()});use.disabled=used;actions.append(use);
    if(m.hash||local(m.id))actions.append(button(t('حذف','Remove'),async()=>{
     if(!confirm(t('این نسخه حذف شود؟','Remove this version?')))return;
     await store('models','delete',key(m.id));if(used)select('stock');await refresh();sync();show();
    }));
   }else actions.append(button(t('دانلود','Download'),()=>installTask(async signal=>{
    const r=await fetch('https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-'+m.id+'-q5_1.bin',{credentials:'omit',referrerPolicy:'no-referrer',signal});
    if(!r.ok)throw Error('HTTP '+r.status);
    const reader=r.body.getReader(),parts=[];let n=0;
    for(;;){
     const {value,done}=await reader.read();if(done)break;
     n+=value.length;if(n>m.size){await reader.cancel();throw Error('size')}
     parts.push(value);status.textContent=m.name+' · '+num(Math.floor(n*100/m.size))+'%';
    }
    if(n!==m.size)throw Error('size');return new Blob(parts);
   })));
   card.append(actions);cards.append(card);
  }
  body.append(make('small',t('زمان واژه‌ها در Whisper تقریبی است. خطای واژه فقط برای نمونهٔ انتخابی در مقایسه محاسبه می‌شود.','Whisper word timing is approximate. WER applies only to the comparison clip.')));
 }
 return {active,select,sync,show,available,label,workerURL,start,patch,run,wer,importModel};
})();
