class VoiceCapture extends AudioWorkletProcessor {
 constructor(){super();this.buf=new Float32Array(3200);this.i=0;
  this.port.onmessage=()=>{this.port.postMessage(this.buf.slice(0,this.i));this.i=0;this.port.postMessage(null)};
 }
 process(inputs){
  const ch=inputs[0][0];
  if(ch)for(const v of ch){
   this.buf[this.i++]=v;
   if(this.i===this.buf.length){this.port.postMessage(this.buf,[this.buf.buffer]);this.i=0;this.buf=new Float32Array(3200)}
  }
  return true;
 }
}
registerProcessor('raha-voice',VoiceCapture);
