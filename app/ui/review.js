// Review stays local. The source is held only for the open recording.
const Review=(()=>{
 let source=null,backup='',alternate=[],pass=1,lastModel='stock';
 function reset(){source=null;backup='';alternate=[];pass=1}
 function wave(parts,samples){
  const h=new ArrayBuffer(44),v=new DataView(h);
  const str=(at,s)=>[...s].forEach((c,i)=>v.setUint8(at+i,c.charCodeAt(0)));
  str(0,'RIFF');str(8,'WAVEfmt ');str(36,'data');
  for(const [at,n] of [[4,36+samples*2],[16,16],[24,16000],[28,32000],[40,samples*2]])v.setUint32(at,n,true);
  for(const [at,n] of [[20,1],[22,1],[32,2],[34,16]])v.setUint16(at,n,true);
  return new Blob([h,...parts],{type:'audio/wav'});
 }
 function keep(j,x){
  if(ime)return;
  if(j.samples<=16000*60&&j.beam===4)j.retry.push(x.slice());else j.retry=[];
  if(j.kind==='live'){
   if(j.samples>16000*1200){j.liveAudio=null;return}
   j.liveAudio.push(Int16Array.from(x,v=>Math.round(Math.min(1,Math.max(-1,v))*32767)));
  }
 }
 async function finish(j){
  if(ime)return;
  source=j.input;
  pass=j.beam;lastModel=j.model;
  if(j.liveAudio?.length){
   source=wave(j.liveAudio,j.samples);
   audio.src=URL.createObjectURL(source);audio.hidden=false;
  }
  if(!j.retry.length||!j.started||detected!=='fa')return;
  msg(t('مقایسهٔ دو خوانش…','Comparing decodes…'));
  try{
   const result=await rpc(j,'retry',{lang:'fa',beam:1,x:combine(j.retry)});
   if(current===j)alternate=result;
  }catch(e){if(current===j)console.warn(e)}
 }
 function mark(w,i){
  if(!Number.isFinite(w.start)||!w.text.trim())return false;
  const key=s=>s.replace(/[^\p{L}\p{N}]/gu,'');
  return w.end-w.start>1.35||w.start-(words[i-1]?.end??0)>1.8||
   (alternate.length&&!alternate.some(q=>Math.abs(q.start-w.start)<.55&&key(q.text)===key(w.text)));
 }
 function play(start,end){
  if(audio.hidden)return;
  audio.currentTime=Math.max(0,start-.12);
  audio.ontimeupdate=()=>{if(audio.currentTime>=end+.12){audio.pause();audio.ontimeupdate=null}};
  audio.play().catch(()=>toast(t('پخش ممکن نیست','Playback failed')));
 }
 async function recheck(start,end){
  const parts=[],f=source;
  if(!f)throw Error('audio');
  for await(const [x] of decode(f,Math.max(0,start-.22),end+.22))parts.push(x);
  if(!parts.length)throw Error('empty');
  return AI.run(combine(parts),lastModel,pass===4?1:4,detected);
 }
 function show(){
  if(!words.length)return toast(t('ابتدا یک گفتار را به متن تبدیل کنید.','Transcribe a clip first.'));
  modal(t('بازبینی واژه‌ها','Review words'));
  body.append(make('small',t('رنگ نارنجی نشان‌دهندهٔ مکث، کشیدگی یا اختلاف دو خوانش است. برای شنیدن روی واژه بزنید.','Amber marks pauses, long words or differing decodes. Tap to replay.')));
  if(!source)body.append(make('p',t('صدای این متن در دسترس نیست.','Audio unavailable for this transcript.')));
  const raw=make('textarea');raw.dir='auto';raw.readOnly=true;raw.value=join(words);
  const det=make('details');det.append(make('summary',t('متن اولیهٔ موتور','Unedited transcript')),raw);body.append(det);
  if(alternate.length){
    const other=make('details');other.append(make('summary',t('خوانش دوم','Second decode')),make('p',join(alternate)));body.append(other)
  }
  const area=make('div','','wordGrid'),panel=make('div');body.append(panel,area);
  let i=0;
  const more=button(t('بیشتر','More'),()=>{
   const limit=Math.min(i+100,words.length);
   for(;i<limit;i++){
    const w=words[i];if(!w.text.trim()||!Number.isFinite(w.start))continue;
    const k=i,b=button(w.text,()=>{play(w.start,w.end);select(k,b)});
    b.className=mark(w,i)?'flag':'';b.title=stamp(w.start);area.append(b)
   }
   if(i<words.length)body.append(more);else more.remove();
  });more.click();
  function select(k,b){
   const seq=words.slice(Math.max(0,k-3),k+4).filter(x=>Number.isFinite(x.start));
   const start=seq[0].start,end=seq.at(-1).end;
   const box=make('div','','inspect');b.after(box);area.querySelectorAll('.inspect').forEach(d=>{if(d!==box)d.remove()});
   const txt=make('p',join(seq));
   const tryAgain=button(t('بازشناسی این بخش','Retry selection'),async()=>{
    tryAgain.disabled=true;
    try{txt.textContent=(await recheck(start,end))||t('گفتار یافت نشد','No speech')}
    catch{txt.textContent=t('خواندن مجدد ممکن نشد.','Could not recheck.')}
    finally{tryAgain.disabled=false}
   });tryAgain.disabled=!source||!languages[detected]||end-start>30;
   const near=button(t('پخش عبارت','Play context'),()=>play(start,end));near.disabled=!source;
   box.append(make('small',stamp(start)+' – '+stamp(end)),txt,near,tryAgain);
  }
 }
 return {keep,finish,reset,show};
})();
