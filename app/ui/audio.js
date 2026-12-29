// 16 kHz single-channel DSP. Time-preserving, one state per session.
const VoiceDSP=(()=>{
 const profiles={
  original:[0,1,1],meeting:[85,3,.70],interview:[65,2,.85],car:[160,2,.56],crowd:[115,2,.60]
 };
 function constraints(mode){
  return {channelCount:1,echoCancellation:mode!=='original',noiseSuppression:mode!=='original',autoGainControl:mode!=='original'&&mode!=='interview'};
 }
 function filter(mode){
  const [cut,cap,floor]=profiles[mode]||profiles.original;
  const coeff=Math.exp(-2*Math.PI*cut/16000);
  let last=0,hp=0,gain=1,noise=.0015,env=0;
  return data=>{
   if(!cut)return data;
   const out=new Float32Array(data.length);
   for(let i=0;i<data.length;i++){
    const x=data[i];
    hp=coeff*(hp+x-last);last=x;
    const abs=Math.abs(hp);
    env+=(abs-env)*(abs>env?.018:.0006);
    noise+=(env-noise)*(env<noise?.002:.000004);
    const lift=Math.min(cap,.11/Math.max(env,.008));
    const reduce=floor+(1-floor)*Math.min(1,Math.max(0,(env-noise*1.15)/(noise*3+.001)));
    const wanted=env<noise*1.6?reduce:Math.max(.65,lift)*reduce;
    gain+=(wanted-gain)*(wanted<gain?.012:.0006);
    const sample=hp*gain;
    out[i]=Math.abs(sample)<.88?sample:Math.sign(sample)*(.88+.12*Math.tanh((Math.abs(sample)-.88)/.12));
   }
   return out;
  }
 }
 function voiced(pcm){
  const chunks=[];let n=0;
  for(let i=0;i<pcm.length&&n<64000;i+=320){
   const x=pcm.subarray(i,i+320);let p=0;
   for(const v of x)p+=v*v;
   if(p>x.length*.000015){chunks.push(x);n+=x.length}
  }
  const result=new Float32Array(n);let i=0;
  for(const c of chunks){result.set(c,i);i+=c.length}
  return result;
 }
 return {filter,voiced,constraints}
})();
if(typeof module!=='undefined')module.exports=VoiceDSP;
