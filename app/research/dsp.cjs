const filter=require('../ui/audio.js').filter(process.argv[2]);
const input=require('node:fs').readFileSync(0);
const pcm=new Float32Array(input.buffer,input.byteOffset,input.length/4);
process.stdout.write(Buffer.from(filter(pcm).buffer));
