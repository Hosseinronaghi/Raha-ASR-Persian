// Persian text transformations. Always retain the untouched recognition separately.
const Farsi=(()=>{
 const digits='۰۱۲۳۴۵۶۷۸۹', ordinal='اول دوم سوم چهارم پنجم ششم هفتم هشتم نهم دهم یازدهم دوازدهم سیزدهم چهاردهم پانزدهم شانزدهم هفدهم هجدهم نوزدهم بیستم'.split(' ');
 const digit=s=>String(s).replace(/[0-9٠-٩]/g,c=>digits[c.charCodeAt(0)%16]);
 const ascii=s=>s.replace(/[۰-۹٠-٩]/g,c=>String(c.charCodeAt(0)%16));
 const K='[\\p{L}\\p{M}\\p{N}_‌]';
 const token=p=>new RegExp('(?<!'+K+')('+p+')(?!'+K+')','gu');
 const escape=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 const canonical=s=>s.normalize('NFC').replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/ـ/g,'');
 const outside=(s,fn)=>s.split(/((?:https?:\/\/|www\.)[^\s،؛؟]+|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|[a-zA-Z][\w-]*(?:\.[\w-]+)*|\d+(?:\.\d+){2,})/giu).map((p,i)=>i%2?p:fn(p)).join('');
 function polish(s){
  s=canonical(s)
   .replace(/(?<=[آ-ی])[ \t]*?\u200c[ \t]*?(?=[آ-ی])/g,'‌')
   .replace(/(?<![آ-ی‌])(ن?می)[ \t]+(?=[آ-ی])/g,'$1‌')
   .replace(/(?<=[آ-ی])[ \t]+(ها(?:ی(?:م|ت|ش|مان|تان|شان|ی)?)?|تر(?:ین)?)(?![آ-ی‌])/g,'‌$1')
   .replace(/ه[ \t]+ی(?![آ-ی‌])/g,'هٔ')
   .replace(/(?<![آ-ی])((?:نرم|سخت))[ \t]+افزار/g,'$1‌افزار')
   .replace(/(?<=[آ-ی])\?/g,'؟').replace(/(?<=[آ-ی]),/g,'،').replace(/(?<=[آ-ی]);/g,'؛');
  return s.replace(/[ \t]+([،؛؟!:.])/g,'$1').replace(/([،؛؟!:.])(?=[آ-ی])/g,'$1 ').replace(/[ \t]+/g,' ');
 }
 const vals={صفر:0,یه:1,یک:1,دو:2,سه:3,چهار:4,پنج:5,شش:6,هفت:7,هشت:8,نه:9,ده:10,یازده:11,دوازده:12,سیزده:13,چهارده:14,پانزده:15,شانزده:16,هفده:17,هجده:18,نوزده:19,بیست:20,سی:30,چهل:40,پنجاه:50,شصت:60,هفتاد:70,هشتاد:80,نود:90,صد:100,یکصد:100,دویست:200,سیصد:300,چهارصد:400,پانصد:500,ششصد:600,هفتصد:700,هشتصد:800,نهصد:900,هزار:1000,میلیون:1000000,میلیارد:1000000000};
 const key=Object.keys(vals).sort((a,b)=>b.length-a.length).join('|');
 const single='(?:'+key+'|[0-9۰-۹٠-٩]+)';
 const multi=single+'(?: +(?:و +)?'+single+'){0,15}';
 function parse(s){
  const w=ascii(s).trim().split(/ +/);let sum=0,chunk=0,prev=Infinity,scale=Infinity,connector=true;
  for(const v of w){
   if(v==='و'){connector=true;continue}
   const n=vals[v]??Number(v);if(!Number.isFinite(n))return NaN;
   if(n>=1000&&v in vals){if(n>=scale)return NaN;sum+=(chunk||1)*n;scale=n;chunk=0;prev=Infinity;connector=false}
   else{if(!connector||n>=prev)return NaN;chunk+=n;connector=false;prev=n>=100?100:n>=20?10:0}
  }return sum+chunk;
 }
 function numbers(s){
  const rx=pattern=>new RegExp('(?<!'+K+')'+pattern+'(?!'+K+')','gu');
  s=s.replace(rx('(شماره(?: تلفن| همراه| موبایل)?|تلفن|موبایل|کد پستی|کدپستی) +('+multi+')'),(m,l,v)=>{
   const parts=ascii(v).split(/ +/).filter(w=>w!=='و').map(w=>vals[w]??w);
   if(parts.some(w=>Number(w)>=100&&typeof w==='number'))return m;
   const code=parts.join('');if(/پستی/.test(l)&&code.length!==10)return m;
   return code.length>=3&&code.length<=15?l+' '+code:m;
  });
  s=s.replace(rx('ساعت +('+single+'(?: +و +(?:یک|دو|سه))?) +و +(نیم|ربع|'+multi+')(?: +دقیقه)?'),(m,h,min)=>{
   let a=parse(h),b=min==='نیم'?30:min==='ربع'?15:parse(min);
   return a<24&&b<60?'ساعت '+a+':'+String(b).padStart(2,'0'):m;
  });
  const months='فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند';
  s=s.replace(rx('('+multi+'|(?:بیست|سی) و (?:یکم|دوم|سوم|چهارم|پنجم|ششم|هفتم|هشتم|نهم)|یکم|'+ordinal.join('|')+') +('+months+')(?: +(?:سال +)?('+multi+'))?'),(m,d,month,year)=>{
   const day=parse(d.replace(/یکم$/,'یک').replace(token(ordinal.join('|')),v=>String(ordinal.indexOf(v)+1)));
   const yr=year&&parse(year);
   if(!(day>=1&&day<=(months.split('|').indexOf(month)<6?31:30))||year&&!(yr>=1000&&yr<=1600))return m;
   return day+' '+month+(yr?' '+yr:'');
  });
  s=s.replace(rx('('+multi+') +(درصد|ریال|تومان|دلار|یورو|کیلومتر|متر|سانتی‌متر|کیلوگرم|گرم|لیتر|دقیقه|ثانیه|درجه|مگابایت|گیگابایت)'),(m,v,u)=>{
    if(/(?:هزار|میلیون|میلیارد)/.test(v)&&/[۰-۹0-9٠-٩]/.test(v))return m;
    const n=parse(v);
    if(!Number.isFinite(n))return m;
    return String(n)+(u==='درصد'?'٪':' '+u);
  });
  return digit(s).replace(/([۰-۹]) *%/g,'$1٪');
 }
 function commands(s){
  const commandMap={'پاراگراف جدید':'\n\n','بند جدید':'\n\n','خط بعد':'\n','خط جدید':'\n','ویرگول':'،','علامت سؤال':'؟','علامت سوال':'؟','علامت تعجب':'!','دو نقطه':':','نقطه ویرگول':'؛','نقطه':'.','کاما':'،'};
  const cmd=Object.keys(commandMap).sort((a,b)=>b.length-a.length).join('|');
  return s.replace(new RegExp('(?<!'+K+')(?:فرمان +)?('+cmd+')(?!'+K+')[،.!؟]?','gu'),(_,c)=>commandMap[c])
   .replace(/[ \t]*\n[ \t]*/g,'\n').replace(/[ \t]+([،؛؟!:.])/g,'$1')
   .replace(/([،؛؟!:.])[ \t]*(?=[آ-ی])/gu,'$1 ');
 }
 function addresses(s){
  // Only Latin handles and explicit spoken separators are eligible.
  return s.replace(/([A-Za-z0-9._+-]+) +(اَت|ات ساین|at|ات) +([a-zA-Z0-9-]+) +(دات|dot) +([a-zA-Z]{2,12})\b/gi,'$1@$3.$5')
   .replace(/\b([a-zA-Z0-9-]+) +(دات|dot) +(com|org|net|ir|co|io|ai|dev)\b/gi,'$1.$3');
 }
 function formal(s,office){
  const words={'می‌خوام':'می‌خواهم','می‌خوای':'می‌خواهی','می‌خواد':'می‌خواهد','می‌خوایم':'می‌خواهیم','می‌خواین':'می‌خواهید','می‌خوان':'می‌خواهند','نمی‌خوام':'نمی‌خواهم','می‌تونم':'می‌توانم','نمی‌تونم':'نمی‌توانم','می‌تونی':'می‌توانی','می‌تونیم':'می‌توانیم','می‌شه':'می‌شود','میشه':'می‌شود','نمی‌شه':'نمی‌شود','می‌دونم':'می‌دانم','نمی‌دونم':'نمی‌دانم','می‌رم':'می‌روم','میام':'می‌آیم','می‌آم':'می‌آیم','می‌گم':'می‌گویم','می‌گه':'می‌گوید','خونه':'خانه','اونا':'آن‌ها','اینا':'این‌ها','اینجوری':'این‌گونه','چطوری':'چگونه','همین‌جوری':'همین‌گونه','واسه':'برای','اگه':'اگر','بهمون':'به ما','لطفا':'لطفاً','باشه':'باشد','اینکه':'اینکه'};
  let v=s.replace(token(Object.keys(words).map(escape).join('|')),a=>words[a])
   .replace(token('برم خانه'),'به خانه بروم').replace(token('برم'),'بروم')
   .replace(token('می‌روم خانه'),'به خانه می‌روم').replace(token('می‌خواهم بدونم'),'می‌خواهم بدانم');
  if(office)v=v.replace(token('می‌خواهم'),'قصد دارم').replace(token('به خانه'),'به منزل').replace(token('لطفاً'),'خواهشمند است').replace(token('خبر بدهید'),'اطلاع دهید');
  return v;
 }
 function render(text,o={}){
  if(o.style==='raw')return text;
  const style=o.style||'edited';
  let input=addresses(text);
  let v=outside(input,s=>{
   let z=canonical(s);
   if(o.commands)z=commands(z);
   z=polish(z);
   if(o.numbers!==false)z=numbers(z);else z=digit(z);
   if(['formal','office'].includes(style))z=formal(z,style==='office');
   return z;
  }).trim();
  if(['formal','office','casual'].includes(style)&&/[آ-ی]$/u.test(v))v+='.';
  return v;
 }
 function mapping(source){
  const map=new Map();
  for(const line of source.split('\n').slice(0,300)){
   const split=line.indexOf('=');if(split<1)continue;
   const from=canonical(line.slice(0,split).trim()),to=line.slice(split+1).trim();
   if(from&&to&&from.length<=100&&to.length<=140)map.set(from,to)
  }
  if(!map.size)return s=>s;
  const rx=token([...map.keys()].sort((a,b)=>b.length-a.length).map(escape).join('|'));
  return s=>s.split(/((?:https?:\/\/|www\.)\S+|[\w.+-]+@[\w.-]+)/giu).map((v,i)=>i%2?v:v.replace(rx,k=>map.get(k))).join('');
 }
 function correction(a,b){
  const before=a.trim().split(/\s+/),after=b.trim().split(/\s+/);
  let i=0,x=before.length,y=after.length;
  while(i<x&&i<y&&before[i]===after[i])i++;
  while(x>i&&y>i&&before[x-1]===after[y-1]){x--;y--}
  if(Math.max(x-i,y-i)>7)return ['',''];
  return [before.slice(i,x),after.slice(i,y)].map(v=>v.join(' ').replace(/[،.؟!]+$/,''));
 }
 function context(names,dict){
  return [...new Set([...names.split('\n'),...dict.split('\n').map(v=>v.includes('=')?v.slice(v.indexOf('=')+1):'')].map(v=>canonical(v.trim())).filter(v=>v&&v.length<=80))].slice(0,32).join('\n');
 }

 return {render,mapping,correction,context,canonical,token,escape,parse,digit};
})();
if(typeof module!=='undefined')module.exports=Farsi;
