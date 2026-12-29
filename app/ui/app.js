'use strict';
const $=id=>document.getElementById(id), ime=location.search==='?ime', native=window.Raha, win=window.chrome?.webview;
const opt=localStorage, en=opt.ui==='en', t=(fa,e)=>en?e:fa, num=n=>n.toLocaleString(en?'en':'fa');
const root=document.documentElement, out=$('out'), audio=$('audio');
root.lang=en?'en':'fa';root.dir=en?'ltr':'rtl';
root.classList.toggle('dark',opt.theme?opt.theme==='dark':matchMedia('(prefers-color-scheme:dark)').matches);
document.querySelectorAll('[data-t]').forEach(el=>el.textContent=t(...el.dataset.t.split('|')));
$('langUI').textContent=en?'فارسی':'EN';
$('langUI').onclick=()=>{opt.ui=en?'fa':'en';location.reload()};
$('theme').onclick=()=>opt.theme=root.classList.toggle('dark')?'dark':'light';
$('foot').textContent=t('پردازش روی دستگاه • بدون ارسال صدا','On-device processing • No audio uploads');
out.placeholder=t('گفتار شما اینجا به متن تبدیل می‌شود…','Your transcript will appear here…');
if(ime){root.classList.add('ime');$('imeButtons').hidden=false}
const msg=s=>$('status').textContent=s;
let timer;
function toast(s){clearTimeout(timer);$('toast').textContent=s;$('toast').hidden=false;timer=setTimeout(()=>$('toast').hidden=true,3600)}
const setReady=()=>msg(t('آمادهٔ ضبط یا انتخاب فایل','Ready to record or open a file'));
const make=(tag,text,cls)=>{const e=document.createElement(tag);e.textContent=text||'';if(cls)e.className=cls;return e};
function button(label,cb){let b=make('button',label);b.onclick=cb;return b}
const body=$('body'), dialog=$('dialog');
dialog.onclose=()=>{if(audio.ontimeupdate){audio.pause();audio.ontimeupdate=null}};
function modal(title){$('title').textContent=title;body.replaceChildren();if(!dialog.open)dialog.showModal();dialog.scrollTop=0}
$('close').onclick=()=>dialog.close();
const graph=Array.from({length:96},()=>{const a=make('b');$('wave').append(a);return a});
function draw(amp){graph.forEach((b,i)=>b.style.height=(4+(amp==null?0.56:amp)*Math.abs(Math.cos(i*.11)*Math.sin(i*.49)+.45*Math.cos(i*.85))*60)+'px')}
draw();
const db=new Promise((resolve,reject)=>{
 const r=indexedDB.open('RahaVoice',1);
 r.onupgradeneeded=()=>{r.result.createObjectStore('models');r.result.createObjectStore('notes')};
 r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);
});
async function store(table,op,...args){
 const database=await db;
 return new Promise((res,rej)=>{
 const tr=database.transaction(table,['put','delete','clear'].includes(op)?'readwrite':'readonly'),req=tr.objectStore(table)[op](...args);
 tr.oncomplete=()=>res(req.result);tr.onabort=()=>rej(tr.error);
 });
}
const builtin=f=>['fa.tzf.gz','en-ru-uk.tzf.gz'].includes(f);
let installed=[],languages={};
async function refresh(){
 installed=await store('models','getAllKeys').catch(()=>[]);
 languages={};const sel=$('language');sel.replaceChildren(new Option(t('تشخیص خودکار','Auto-detect'),'auto'));
 const names=new Intl.DisplayNames([root.lang],{type:'language'});
 for(const p of packs) if(builtin(p.file)||installed.includes(p.file)){
   for(const l of p.langs){
     let name;try{name=names.of(l)}catch{}
     languages[l]=p;sel.add(new Option(name||l,l));
   }
 }
 sel.value=languages[opt.lang]||opt.lang==='auto'?opt.lang:'fa';
}
$('profile').value=opt.profile||'original';
$('profile').onchange=()=>opt.profile=$('profile').value;
$('language').onchange=()=>{opt.lang=$('language').value;syncStyle()};
function syncStyle(){
 $('style').closest('label').hidden=!['auto','fa'].includes($('language').value)&&detected!=='fa';
}
$('mode').value=opt.mode||'1';$('mode').onchange=()=>opt.mode=$('mode').value;
async function install(p,blob){
 if(blob.size!==p.size)throw Error('size');
 const content=new Blob(['blob '+p.size+'\0',blob]);
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-1',await content.arrayBuffer())),v=>v.toString(16).padStart(2,'0')).join('');
 if(hash!==p.id)throw Error('integrity');
 await store('models','put',blob,p.file);await refresh();
}
const remote='https://raw.githubusercontent.com/dkaraush/tinyasr/39021c5372df3d311c9968583c60331e03ab097b/models/';
function models(){
 modal(t('مدیریت زبان‌ها','Speech packs'));
 body.append(make('p',t('فقط هنگام دانلود بسته به گیت‌هاب متصل می‌شوید. برای نصب محلی فایل tzf.gz را انتخاب کنید.','Downloads connect to GitHub. To install locally, select a matching tzf.gz file.')));
 const imp=make('input');imp.type='file';imp.onchange=async()=>{
   const f=imp.files[0],p=packs.find(p=>p.file===f?.name);
   try{if(!p||builtin(p.file))throw Error();await install(p,f);models()}catch{imp.after(make('p',t('فایل نامعتبر یا فضای ناکافی','Invalid pack or insufficient space')))}
 };body.append(imp);
 for(const p of packs){
  const row=make('div','','row'), exists=installed.includes(p.file);
  row.append(make('div',p.name+' · '+num(Math.round(p.size/1048576))+' MiB','grow'));
  if(builtin(p.file))row.append(make('small',t('همراه برنامه','Included')));
  else row.append(button(exists?t('حذف','Remove'):t('دانلود','Get'),async e=>{
   const b=e.target;b.disabled=true;b.textContent='…';
   try{
     if(exists){await store('models','delete',p.file);await refresh()}
     else {const r=await fetch(remote+p.file,{credentials:'omit',referrerPolicy:'no-referrer'});if(!r.ok)throw Error();await install(p,await r.blob())}
     if(dialog.open){const y=dialog.scrollTop;models();dialog.scrollTop=y}
   }catch{b.textContent=t('تلاش دوباره','Retry');b.disabled=false}
  }));body.append(row);
 }
}
$('prefs').onclick=()=>{
 modal(t('تنظیمات','Settings'));
 body.append(button(t('مدیریت مدل‌های فارسی','Persian models'),AI.show));
 body.append(button(t('بسته‌های زبان','Speech packs'),models));
 const label=make('label'),check=make('input');check.type='checkbox';check.checked=opt.keep==='yes';
 check.onchange=()=>{opt.keep=check.checked?'yes':'no';if(!check.checked)noteId=null};
 label.append(check,t('ذخیرهٔ خودکار متن روی دستگاه','Auto-save transcripts on this device'));body.append(label);
 body.append(make('p',t('صدا در سوابق ذخیره نمی‌شود. با خاموش کردن ذخیرهٔ خودکار، سوابق قبلی باقی می‌ماند.','History contains text only. Disabling auto-save keeps existing notes.')));
 for(const [k,fa,english,init] of [
   ['commands','فرمان صوتی نگارشی','Spoken punctuation',false],
   ['numbers','تبدیل عدد، ساعت و مبلغ فارسی','Persian digits, times and amounts',false]
 ]){
  const label=make('label'),c=make('input');c.type='checkbox';c.checked=opt[k]===undefined?init:opt[k]==='yes';
  c.onchange=()=>opt[k]=c.checked?'yes':'no';label.append(c,t(fa,english));body.append(label);
 }
 body.append(make('small',t('با فعال کردن فرمان‌ها، عبارت‌هایی مثل «نقطه»، «ویرگول»، «خط بعد» و «پاراگراف جدید» به نشانه یا فاصله تبدیل می‌شوند. تبدیل سبک قاعده‌محور است. متن اصلی در بازبینی می‌ماند.','With commands on, Persian punctuation words and line or paragraph commands are interpreted. Styles use rules. Review retains the original.')));
 const modelLabel=make('label'),modelSelect=make('select');modelSelect.id='faModel';
 for(const m of AI.available())modelSelect.add(new Option(m.name,m.id));
 modelSelect.value=AI.active();modelSelect.onchange=()=>AI.select(modelSelect.value);
 modelLabel.append(t('مدل فارسی','Persian model'),modelSelect);
 body.append(modelLabel,make('small',t('تغییر مدل از تبدیل بعدی اعمال می‌شود.','Changes apply to the next transcription.')));
 if(native) body.append(button(t('فعال‌سازی صفحه‌کلید صوتی','Enable voice keyboard'),()=>native.settings()));
 if(win) body.append(make('p',t('برای دیکته در برنامهٔ دیگر، در آن برنامه Ctrl + Alt + Space را بزنید. پس از پایان، متن را بررسی و «درج» را انتخاب کنید.','Press Ctrl + Alt + Space in the target app. Finish dictation, review and choose Insert.')));
 body.append(make('h3',t('نام‌ها و واژه‌های تخصصی','Names and technical terms')));
 const names=make('textarea');names.dir='auto';names.value=opt.names||'';names.placeholder=t('هر خط یک نام، حداکثر ۳۲ مورد','One name per line, up to 32 entries');
 names.onchange=()=>opt.names=names.value;body.append(names,make('small',t('در حالت متعادل و دقیق، نام‌ها در تشخیص فارسی اولویت می‌گیرند.','Balanced and Accurate prioritize hints in Persian.')));
 body.append(make('h3',t('واژه‌نامهٔ شخصی','Personal dictionary')));
 const d=make('textarea');d.placeholder=t('هر خط یک جایگزینی، مثلاً\nرهاویس = رها ویس','One replacement per line, e.g.\nRahaVoice = Raha Voice');d.value=opt.dict||'';
 d.onchange=()=>opt.dict=d.value;body.append(d);
 body.append(make('small','Raha Voice 0.4.0 · GPL-3.0+ · TinyASR (Telegram / dkaraush) · Silero VAD · Vazirmatn · Mediabunny · whisper.cpp 1.5.5 (MIT)'));
};
function correct(s){
 if(detected==='fa'){
  if($('style').value==='raw')return s;
  s=Farsi.render(s,{style:$('style').value,numbers:opt.numbers==='yes',commands:opt.commands==='yes'});
 }
 return Farsi.mapping(opt.dict||'')(s);
}
$('style').value=opt.faStyle||'edited';
$('style').onchange=()=>{
 const prev=opt.faStyle||'edited';
 if(detected==='fa'&&words.length){
   if((out.value!==savedText||cues.some(c=>c.edited))&&!confirm(t('سبک جدید متن و زیرنویس را از روی گفتار اولیه بازسازی می‌کند. تغییرات دستی جایگزین شود؟','Rebuild from original speech and replace manual edits?'))){$('style').value=prev;return}
   savedText=out.value=correct(join(words));cues=segment(words);count();persist();
 }
 opt.faStyle=$('style').value;
};
$('review').onclick=Review.show;
async function applyPersianModel(bytes,lang,id=AI.active()){
 if(lang==='fa'&&id!=='raha')return AI.patch(bytes,id);
 if(lang!=='fa'||id!=='raha')return;
 const meta=FaAdapt;
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
 if(bytes.byteLength!==meta.bytes||hash!==meta.base)throw Error('Persian base model mismatch');
 const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 for(const [token,delta] of Object.entries(meta.delta)){
    const offset=meta.offset+4*Number(token);
    view.setFloat32(offset,view.getFloat32(offset,true)+delta,true);
 }
}
$('learn').onclick=()=>{
 modal(t('ثبت اصلاح شخصی','Save correction'));
 const [left,right]=Farsi.correction(savedText,out.value);
 const a=make('input'),b=make('input');
 a.value=left;b.value=right;a.maxLength=100;b.maxLength=140;a.dir=b.dir='auto';
 const note=make('p',t('پس از تأیید، این جایگزینی فقط روی دستگاه اعمال می‌شود.','After confirmation this replacement applies locally.'));
 body.append(make('div',t('عبارت اشتباه','Heard')),a,make('div',t('شکل درست','Preferred')),b,note,button(t('تأیید و یادگیری','Confirm and learn'),()=>{
  const from=a.value.trim(),to=b.value.trim();
  if(!from||!to||from.includes('=')||from===to){note.textContent=t('دو عبارت متفاوت بنویسید.','Enter two different phrases.');return}
  opt.dict=[from+' = '+to,...(opt.dict||'').split('\n').filter(line=>line.trim()&&line.split('=')[0].trim()!==from)].slice(0,300).join('\n');
  dialog.close();toast(t('در واژه‌نامه ثبت شد','Added to dictionary'));
 }));
};
let words=[], cues=[], noteId=null, current=null, savedText='', saveTimer, detected='';
function count(){ $('count').textContent=num(out.value.trim().split(/\s+/).filter(Boolean).length)+t(' واژه',' words') }
function persist(){
 clearTimeout(saveTimer);
 if(ime||opt.keep!=='yes'||!out.value.trim())return;
 noteId=noteId||Date.now();
 store('notes','put',{id:noteId,text:out.value,cues,lang:detected,original:savedText,words},noteId).catch(()=>toast(t('ذخیره نشد','Save failed')));
}
out.oninput=()=>{count();clearTimeout(saveTimer);saveTimer=setTimeout(persist,500)};
function clearNote(){
 Review.reset();
 clearTimeout(saveTimer);noteId=null;out.value=savedText=detected='';words=[];cues=[];count();audio.pause();
 if(audio.src) URL.revokeObjectURL(audio.src);audio.removeAttribute('src');audio.hidden=true;$('clock').textContent='00:00';setReady();
}
function replaceOK(){return !out.value.trim()||opt.keep==='yes'||confirm(t('متن فعلی جایگزین شود؟','Replace current transcript?'))}
$('fresh').onclick=()=>{if(replaceOK()){persist();clearNote()}};
$('history').onclick=async()=>{
 persist();modal(t('سوابق محلی','Local history'));
 const notes=(await store('notes','getAll')).reverse(),q=make('input'),list=make('div');
 q.placeholder=t('جست‌وجو','Search');body.append(q,list);
 function render(){
  list.replaceChildren();for(const n of notes.filter(n=>n.text.toLowerCase().includes(q.value.toLowerCase()))){
   const row=make('div','','row');row.append(make('div',n.text.slice(0,80)+' · '+new Date(n.id).toLocaleDateString(root.lang),'grow'),
   button(t('باز کردن','Open'),()=>{if(!replaceOK())return;clearNote();noteId=n.id;out.value=n.text;detected=n.lang;cues=n.cues;words=n.words||[];savedText=n.original;count();dialog.close()}),
   button(t('حذف','Delete'),async()=>{await store('notes','delete',n.id);notes.splice(notes.indexOf(n),1);if(noteId===n.id)noteId=null;render()}));
   list.append(row)
  }
  if(!list.children.length)list.append(make('p',t('موردی پیدا نشد. ذخیرهٔ خودکار از تنظیمات فعال می‌شود.','No results. Enable auto-save in Settings.')));
 }q.oninput=render;render();
};
function stamp(time,sep='.'){
 const ms=Math.max(0,Math.round(time*1000)),pad=n=>String(Math.floor(n)).padStart(2,'0');
 return pad(ms/3600000)+':'+pad(ms/60000%60)+':'+pad(ms/1000%60)+sep+String(ms%1000).padStart(3,'0');
}
const join=w=>w.map((v,i)=>(!i||v.join||v.text.startsWith('\n')?'':' ')+v.text).join('').trim();
function segment(ws){
 const short=detected==='fa'&&$('style').value==='sub';
 let part=[],result=[];
 function flush(){
  if(!part.length)return;
  const start=Math.max(result.at(-1)?.end||0,part[0].start), end=Math.max(start+.05,part.at(-1).end);
  result.push({start,end,text:correct(join(part))});part=[];
 }
 for(const w of ws){
  if(!w.text.trim()){flush();continue}
  if(part.length&&(w.start-part.at(-1).end>.8||w.end-part[0].start>(short?4:5.5)||join(part).length+w.text.length>(short?38:68)))flush();
  part.push(w);if(/[.!?؟。！]$/.test(w.text))flush();
 }flush();return result;
}
function subtitles(vtt){
 const time=s=>stamp(s,vtt?'.':',');
 return (vtt?'WEBVTT\n\n':'')+cues.filter(c=>c.text.trim()).map((c,i)=>(vtt?'':i+1+'\n')+time(c.start)+' --> '+time(c.end)+'\n'+c.text.trim().replace(/\n+/g,' ').replace(/-->/g,'→').replace(/&/g,'&amp;').replace(/</g,'&lt;')+'\n').join('\n');
}
$('cues').onclick=()=>{
 if(!cues.length)return toast(t('ابتدا گفتاری را تبدیل کنید','Transcribe speech first'));
 modal(t('ویرایش زیرنویس','Edit subtitles'));body.append(make('p',t('متن هر قطعه برای SRT و VTT جداگانه ویرایش می‌شود.','SRT and VTT edits are independent of the transcript.')));
 let i=0;
 const next=button(t('بیشتر','More'),()=>{
  const stop=Math.min(cues.length,i+40);
  for(;i<stop;i++){
   const c=cues[i], a=make('textarea');a.value=c.text;a.dir='auto';a.oninput=()=>{c.text=a.value;c.edited=true;persist()};
   const seek=button(stamp(c.start)+' – '+stamp(c.end),()=>{audio.currentTime=c.start;audio.ontimeupdate=()=>{if(audio.currentTime>=c.end){audio.pause();audio.ontimeupdate=null}};audio.play().catch(()=>{})});seek.dir='ltr';seek.disabled=audio.hidden;
   body.append(seek,a);
  }if(i<cues.length)body.append(next);else next.remove();
 });next.click();
};
$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText(out.value)}catch{out.select();if(!document.execCommand('copy'))return}
 toast(t('کپی شد','Copied'));
};
$('save').onclick=()=>{
 const ext=$('format').value.toLowerCase(), sub=['srt','vtt'].includes(ext);
 if(sub&&!cues.length)return toast(t('زمان‌بندی موجود نیست','No timestamps'));
 if(sub&&out.value!==savedText&&!confirm(t('تغییرات متن اصلی به زیرنویس منتقل نمی‌شود. زیرنویس زمان‌بندی‌شده ذخیره شود؟','Transcript edits do not change timed subtitles. Export the subtitle track?')))return;
 const data=sub?subtitles(ext==='vtt'):ext==='json'?JSON.stringify({lang:detected,text:out.value,cues,words,raw:join(words)},null,2):out.value;
 if(!data)return;
 const name='RahaVoice-'+Date.now()+'.'+ext;
 if(native)return native.save(name,data);
 const a=make('a');a.href=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),20000);
};
async function unpack(name){
 const src=installed.includes(name)?await store('models','get',name):await fetch('data/'+name);
 if(src.ok===false)throw Error(name);
 const stream=src instanceof Blob?src.stream():src.body;
 return new Uint8Array(await new Response(stream.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}
function rpc(j,op,fields={}){
 return new Promise((res,rej)=>{
  if(j!==current)return rej(Error('cancel'));
  const id=++j.seq;j.calls.set(id,{res,rej});
  const transfers=Object.values(fields).filter(x=>x instanceof Uint8Array||x instanceof Float32Array).map(x=>x.buffer);
  j.worker.postMessage({op,id,...fields},transfers);
 });
}
function toggle(j){
 const live=j?.kind==='live';
 for(const id of ['ai','style','profile','review','learn','prefs','langUI','history','language','mode','fresh','copy','save','format','cues','insert'])$(id).disabled=!!j;
 out.readOnly=!!j;$('pick').hidden=$('mic').hidden=!!j;
 $('stop').hidden=$('pause').hidden=!live;$('pause').textContent=t('مکث','Pause');$('cancel').hidden=!j;
 $('progress').hidden=!j||live;
}
function release(j){
 if(j!==current)return;
 if(j.hot&&!j.completed)win.postMessage('reset');
 current=null;j.lock?.release().catch(()=>{});j.worker?.terminate();j.stream?.getTracks().forEach(v=>v.stop());j.ctx?.close().catch(()=>{});
 for(const c of j.calls.values())c.rej(Error('cancel'));j.calls.clear();toggle(null);draw();
}
function failed(j,e){
 if(j!==current)return;
 console.error(e);release(j);cues=segment(words);savedText=out.value;msg(e.name==='NotAllowedError'?t('دسترسی میکروفون را فعال کنید.','Allow microphone access.'):t('پردازش ناموفق بود. زبان، فرمت فایل و نسخهٔ WebView را بررسی کنید.','Check language, file format and WebView version.'));
}
function events(items){
 let temp=[];
 for(const e of items){
  if(e.type==='commit')words.push(...e.words);
  if(e.type==='replace')words=e.words;
  if(e.type==='partial')temp=[...e.open,...e.tail];
 }
 if(items.length){out.value=join(words.concat(temp));out.scrollTop=out.scrollHeight;count()}
}
function combine(arr){
 const a=new Float32Array(arr.reduce((n,x)=>n+x.length,0));let off=0;
 for(const x of arr){a.set(x,off);off+=x.length}return a;
}
async function feed(j,x,final=false){
 if(j!==current)return;
 if(x)x=j.filter(x);
 if(!j.started){
  if(x)j.first.push(x);
  let lang=$('language').value;
  if(lang==='auto'){
   if(!final&&j.first.reduce((n,a)=>n+a.length,0)<64000)return;
   const clip=combine(j.first);
   if(!clip.length)return;
   const speech=VoiceDSP.voiced(clip);
   if(!final&&speech.length<24000&&clip.length<160000)return;
   const scores=await rpc(j,'detect',{weights:await unpack('tinylid.bin.gz'),x:speech.length>=4000?speech:clip});
   const best=scores.find(s=>languages[s.lang]);lang=best?.lang||'fa';
   j.unsure=!best||best.score<.45||speech.length<16000;
  }
  const p=languages[lang]; if(!p)throw Error('language');
  const [op,args]=await AI.start(lang,j.model,j.kind,j.beam);
  await rpc(j,op,args);
  if(current!==j)return;
  detected=lang;j.started=true;
  msg((j.kind==='live'?t('در حال ضبط','Recording'):t('در حال تبدیل','Transcribing'))+' · '+(lang==='fa'?AI.label(j.model):lang));
  x=combine(j.first);j.first=[];
 }
 if(x?.length){for(let k=0;k<x.length;k+=32000){const ev=await rpc(j,'push',{x:x.slice(k,k+32000)});if(current===j)events(ev)}}
}
async function finish(j){
 if(j!==current)return;
 if(!j.started&&j.first.length)await feed(j,null,true);
 if(j.started){const result=await rpc(j,'finish');if(current!==j)return;events(result)}
 if(j!==current)return;
 await Review.finish(j);if(j!==current)return;
 cues=segment(words);savedText=out.value=correct(join(words));count();persist();j.completed=true;release(j);
 msg(out.value?t('انجام شد','Complete')+' · '+detected+(detected==='fa'?' · '+AI.label(j.model):'')+(j.unsure?t(' • زبان را بررسی کنید',' • Check detected language'):''):t('گفتاری تشخیص داده نشد','No speech detected'));
 if(j.hot){
   if(out.value&&confirm(t('متن در کلیپ‌بورد کپی و در پنجرهٔ قبلی درج شود؟','Copy to clipboard and insert into the previous window?')))win.postMessage('insert:'+out.value);
   else win.postMessage('reset');
 }
}
function meter(j,x){
 j.samples+=x.length;Review.keep(j,x);const s=stamp(j.samples/16000).split('.')[0];$('clock').textContent=s.startsWith('00:')?s.slice(3):s;
 let max=0;for(let i=0;i<x.length;i+=9)max=Math.max(max,Math.abs(x[i]));draw(Math.min(1,max*3));
}
async function record(j){
 const ctx=j.ctx=new AudioContext({sampleRate:16000});await ctx.resume();
 const stream=await navigator.mediaDevices.getUserMedia({audio:VoiceDSP.constraints($('profile').value)});
 if(current!==j||j.ending){stream.getTracks().forEach(v=>v.stop());return}
 j.stream=stream;
 const source=ctx.createMediaStreamSource(stream);let node;
 const receive=x=>{
   if(current!==j||j.paused||!x?.length)return;
   meter(j,x);
   j.queue=j.queue.then(()=>feed(j,x)).catch(e=>failed(j,e));
 };
 try{
   await ctx.audioWorklet.addModule('capture.js');
   node=new AudioWorkletNode(ctx,'raha-voice');
   node.port.onmessage=e=>{if(e.data===null)j.flushed?.();else receive(e.data)};
 }catch{
   node=ctx.createScriptProcessor(4096,1,1);
   node.onaudioprocess=e=>receive(e.inputBuffer.getChannelData(0).slice());
 }
 if(current!==j||j.ending){stream.getTracks().forEach(v=>v.stop());return}
 j.node=node;
 stream.getAudioTracks()[0].onended=()=>{if(current===j)stopMic()};
 source.connect(node);node.connect(ctx.destination);j.source=source;
 msg(t('در حال ضبط…','Recording…'));
}
async function stopMic(){
 const j=current;if(j?.kind!=='live'||j.ending)return;
 j.ending=true;
 j.source?.disconnect();j.stream?.getTracks().forEach(s=>s.stop());
 if(j.node?.port)await new Promise(resolve=>{j.flushed=resolve;j.node.port.postMessage('flush');setTimeout(resolve,300)});
 if(current!==j)return;
 j.node?.disconnect();msg(t('بازبینی نهایی…','Finalizing…'));
 j.queue.then(()=>finish(j)).catch(e=>failed(j,e));
}
$('stop').onclick=stopMic;
$('pause').onclick=()=>{const j=current;j.paused=!j.paused;$('pause').textContent=j.paused?t('ادامه','Resume'):t('مکث','Pause');msg(j.paused?t('ضبط متوقف است','Paused'):t('در حال ضبط','Recording'));if(j.paused)draw(0)};
$('cancel').onclick=()=>{release(current);clearNote()};
async function* decode(f,from=0,until=Infinity){
 let sent=false,input;
 try{
  const {Input,BlobSource,ALL_FORMATS,AudioBufferSink}=Mediabunny;
  input=new Input({source:new BlobSource(f),formats:ALL_FORMATS});
  const track=await input.getPrimaryAudioTrack();if(!track||!(await track.canDecode()))throw Error('decoder');
  const duration=await track.computeDuration();
  // Keep channel mixing and sample-rate conversion in the browser's audio engine.
  // Preserve gaps and discard overlapping frames using the source timeline.
  let rate,offset=0,n=0,block;
  async function resample(samples){
    if(rate===16000)return samples;
    const ctx=new OfflineAudioContext(1,Math.max(1,Math.round(samples.length*16000/rate)),16000);
    const src=ctx.createBufferSource();src.buffer=ctx.createBuffer(1,samples.length,rate);
    src.buffer.copyToChannel(samples,0);src.connect(ctx.destination);src.start();
    return (await ctx.startRendering()).getChannelData(0).slice();
  }
  for await(const {buffer,timestamp} of new AudioBufferSink(track).buffers(from,until)){
   if(!block){rate=buffer.sampleRate;offset=Math.round(from*rate);block=new Float32Array(5*rate)}
   if(buffer.sampleRate!==rate)throw Error('rate');
   const channels=Array.from({length:buffer.numberOfChannels},(_,i)=>buffer.getChannelData(i));
   const start=Math.round(timestamp*rate),end=Math.min(start+buffer.length,Math.round(until*rate));
   if(end-offset>rate*3600)throw Error('gap');
   while(offset<end){
    const k=offset++-start;
    if(k>=0)for(const c of channels)block[n]+=c[k]/channels.length;
    if(++n===block.length){
     const pcm=await resample(block);sent=true;yield [pcm,duration];
     block=new Float32Array(rate*5);n=0;
    }
   }
  }
  if(n){const pcm=await resample(block.slice(0,n));sent=true;yield [pcm,duration]}
  if(sent)return;
 }catch(e){if(sent||f.size>80000000)throw e}
 finally{input?.dispose?.()}
 if(f.size>80000000)throw Error('codec');
 const ctx=new OfflineAudioContext(1,1,16000), audioBuf=await ctx.decodeAudioData(await f.arrayBuffer());
 const data=audioBuf.getChannelData(0).subarray(Math.round(from*16000),Math.round(until*16000));
 for(let i=0;i<data.length;i+=48000)yield [data.slice(i,i+48000),audioBuf.duration];
}
async function begin(f=null,hot=false){
 if(current||!replaceOK())return;
 persist();clearNote();
 const j=current={model:AI.active(),since:performance.now(),kind:f?'file':'live',hot,filter:VoiceDSP.filter($('profile').value),input:f,retry:[],liveAudio:[],beam:Number($('mode').value),seq:0,calls:new Map(),samples:0,first:[],queue:Promise.resolve()};
 toggle(j);msg(t('آماده‌سازی موتور…','Loading engine…'));$('progress').value=0;
 try{
  const workerUrl=await AI.workerURL(j.model);
  if(current!==j){URL.revokeObjectURL(workerUrl);return}
  const w=j.worker=new Worker(workerUrl);
  URL.revokeObjectURL(workerUrl);
  w.onerror=e=>failed(j,e);
  w.onmessage=({data:r})=>{const c=j.calls.get(r.id);if(!c)return;j.calls.delete(r.id);r.error?c.rej(Error(r.error)):c.res(r.data)};
  const code=await (await fetch('data/tinyasr.wasm')).arrayBuffer();await rpc(j,'init',{code});
  if(!f){if(current===j&&!j.ending)await record(j);return}
  if(navigator.wakeLock)navigator.wakeLock.request('screen').then(lock=>{if(current===j)j.lock=lock;else lock.release()}).catch(()=>{});
  audio.src=URL.createObjectURL(f);audio.hidden=false;
  for await(const [x,duration] of decode(f)){
   if(current!==j)return;meter(j,x);$('progress').value=j.samples/16000/duration||0;
   if(j.samples>=160000&&duration>30){
    const eta=(performance.now()-j.since)/1000*Math.max(0,duration*16000/j.samples-1);
    msg(t('در حال تبدیل','Transcribing')+' · '+num(Math.floor($('progress').value*100))+'% · '+t('زمان تقریبی باقی‌مانده ','Est. remaining ')+stamp(eta).split('.')[0]);
   }
   await feed(j,x);
  }
  await finish(j);
 }catch(e){failed(j,e)}
}
$('mic').onclick=()=>begin();
$('pick').onclick=()=>$('media').click();
$('media').onchange=e=>{const f=e.target.files[0];e.target.value='';if(f)begin(f)};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&current?.kind==='live')stopMic()});
window.rvStop=stopMic;
window.rvKeyboardReset=()=>{if(current)release(current);clearNote();refresh()};
$('insert').onclick=()=>{if(out.value){native.insert(out.value);clearNote()}};
$('switch').onclick=()=>{if(current)release(current);native.switchKeyboard()};
win?.addEventListener('message',e=>{
 if(e.data==='stop'){if(current?.hot)stopMic();return}
 if(e.data!=='hotkey')return;
 if(current||dialog.open||$('mic').disabled){win.postMessage('reset');return}
 begin(null,true);if(!current)win.postMessage('reset');
});
$('mic').disabled=true;$('pick').disabled=true;
refresh().then(()=>{AI.sync();syncStyle();count();setReady();$('mic').disabled=false;$('pick').disabled=false});
