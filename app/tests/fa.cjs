const f=require('../ui/persian.js'),assert=require('node:assert/strict');
const pairs=[
 ['علي مي خواهم كتاب ها','علی می‌خواهم کتاب‌ها'],['نرم افزار خانه ی من','نرم‌افزار خانهٔ من'],['ساعت هشت و نیم','ساعت ۸:۳۰'],['بیست و پنج درصد','۲۵٪'],['چهار میلیون و سیصد هزار تومان','۴۳۰۰۰۰۰ تومان'],['هفتم دی هزار و چهارصد و پنج','۷ دی ۱۴۰۵'],['شماره صفر نه یک دو سه چهار پنج شش هفت هشت نه','شماره ۰۹۱۲۳۴۵۶۷۸۹'],['کد پستی یک دو سه چهار پنج شش هفت هشت نه صفر','کد پستی ۱۲۳۴۵۶۷۸۹۰'],['سلام ,Ali123 و https://test.io/42','سلام ,Ali123 و https://test.io/42'],['ایمیل test12@x.org درست است؟','ایمیل test12@x.org درست است؟'],['می روم،تو می آیی?','می‌روم، تو می‌آیی؟']];
for(const [a,b] of pairs){assert.equal(f.render(a),b);assert.equal(f.render(b),b);assert.equal(f.render(a,{style:'raw'}),a)}
console.log('Orthography, expressions and raw retention:',pairs.length*3);
const fix=f.mapping('رها = Raha\nرها ویس = Raha Voice\nRaha = Other\na.b = ONE');
assert.equal(fix('رها ویس مهربان رهایی رها a.b axb'),'Raha Voice مهربان رهایی Raha ONE axb');
assert.deepEqual(f.correction('امروز به خونه رفتم','امروز به خانه رفتم'),['خونه','خانه']);
assert.equal(f.context('رها ویس\nرها ویس','غلط=درست'),'رها ویس\nدرست');
const dsp=require('../ui/audio.js');
const x=Float32Array.from({length:16000},(_,i)=>.05*Math.sin(2*Math.PI*40*i/16000));
const energy=x=>x.reduce((s,v)=>s+v*v,0);
assert.equal(dsp.voiced(new Float32Array(64000)).length,0);
assert.equal(dsp.filter('original')(x),x);
for(const p of ['car','interview','crowd','meeting']){
 const filtered=dsp.filter(p)(x);
 assert.equal(filtered.length,x.length);
 assert(filtered.every(v=>Number.isFinite(v)&&Math.abs(v)<=1));
 if(p==='car')assert(energy(filtered)<energy(x)*.6);
}
assert.equal(f.render('من می خوام فردا برم خونه',{style:'formal'}),'من می‌خواهم فردا به خانه بروم.');
assert.equal(f.render('من می خوام فردا برم خونه',{style:'office'}),'من قصد دارم فردا به منزل بروم.');
assert.equal(f.render('من می خوام فردا برم خونه',{style:'casual'}),'من می‌خوام فردا برم خونه.');
assert.equal(f.render('سلام ویرگول خوبی علامت سوال خط بعد بله نقطه',{commands:true}),'سلام، خوبی؟\nبله.');
assert.equal(f.render('بابک پاراگراف جدید سلام',{commands:true}),'بابک\n\nسلام');
assert.equal(f.render('آدرس info ات raha دات ir و raha دات com'),'آدرس info@raha.ir و raha.com');
assert.equal(f.render('دو نقطه'),'دو نقطه');
assert.equal(f.render('سال ۱۹۷۶ ۳۰ درصد'),'سال ۱۹۷۶ ۳۰ درصد');
assert.equal(f.render('۱۴.۷ میلیارد دلار'),'۱۴.۷ میلیارد دلار');
assert.equal(f.render('تاریخ ۲۲ بهمن ۱۴۰۵'),'تاریخ ۲۲ بهمن ۱۴۰۵');
assert.equal(f.render('سال ۱۴۰۳ و ۱۴۰۴ و ۹.۷', {commands:true}),'سال ۱۴۰۳ و ۱۴۰۴ و ۹.۷');
