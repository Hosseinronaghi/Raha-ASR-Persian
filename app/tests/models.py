"""Run with CHROMIUM set. Pass a Persian WAV, its reference, a Lite pack and both GGML model files."""
import os,sys,time,threading,http.server,pathlib,functools,zipfile,tempfile
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
class Server(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Server,directory=str(ui)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
wav,ref,lite,base,small=sys.argv[1:6]
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
 a=b.new_page(viewport={'width':360,'height':800});a.set_default_timeout(600000)
 errors=[];external=[]
 a.on('pageerror',lambda e:errors.append(str(e)))
 a.on('console',lambda m:print(m.type,m.text[:180]) if m.type=='error' else None)
 a.on('request',lambda r:external.append(r.url) if r.url.startswith('http') and not r.url.startswith(url) else None)
 a.goto(url);a.wait_for_selector('#mic:enabled');a.click('#ai')
 a.screenshot(path=tmp+'/models.png')
 assert a.evaluate('AI.wer("علی کتاب دارد","علی کتاب داشت")===33.3')
 assert a.evaluate('dialog.scrollWidth<=dialog.clientWidth+1')
 a.set_input_files('#importModel',wav);a.locator('[role=status]').filter(has_text='نشد').wait_for()
 path=tmp+'/model.zip'
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:z.write(lite,'models/fa.tzf.gz')
 for file,model in [(path,'lite-'),(base,'base'),(small,'small')]:
  a.set_input_files('#importModel',file)
  a.locator('[data-id^="'+model+'"] button').filter(has_text='انتخاب').first.wait_for()
  print('Imported',model)
 a.locator('[data-id="lite850"] button').first.click()
 a.click('#close');a.reload();a.wait_for_selector('#mic:enabled')
 print(a.evaluate('AI.available().map(m=>m.name)'));assert a.evaluate('AI.active()')=='lite850'
 a.select_option('#language','fa')
 for i in ('lite850','lite800','stock','lite-','base','small'):
  a.evaluate('id=>{clearNote();AI.select(AI.available().find(m=>m.id.startsWith(id)).id)}',i)
  t=time.time();a.set_input_files('#media',wav);a.wait_for_selector('#mic:visible')
  text,status,cues,wer=a.evaluate('ref=>[out.value,$("status").textContent,cues,AI.wer(ref,out.value)]',ref)
  print(i,round(time.time()-t,2),text,status,wer)
  assert text and cues and all(w['end']>w['start']>=0 for w in cues),status
 a.click('#ai');a.click('#compare');a.fill('#body textarea',ref);a.set_input_files('#compareFile',wav)
 for c in a.locator('.choices input').all():c.set_checked(c.get_attribute('value') in ('stock','lite800','lite850'))
 a.click('#runCompare');a.wait_for_selector('#runCompare:enabled')
 print(a.locator('#scores').inner_text())
 assert a.locator('#scores p').count()==3
 assert not errors and not external,(errors,external)
 print('PASS: offline, invalid model rejection, ZIP and GGML import, persistence, variants, comparisons, timing')
 b.close()
server.shutdown()
