const F=require('../ui/persian.js'),fs=require('node:fs');
for(const row of fs.readFileSync(process.argv[2],'utf8').trim().split('\n')){
 const r=JSON.parse(row);r[3]=F.render(r[3],{numbers:false});console.log(JSON.stringify(r))
}
