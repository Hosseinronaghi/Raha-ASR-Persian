"""Test downloads against a deterministic local response for the approved model URL."""
import sys,os,pathlib,threading,http.server,functools
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
class Server(http.server.SimpleHTTPRequestHandler):
 def translate_path(self,path):
  if path=='/model-fixture.bin':return base
  return super().translate_path(path)
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Server,directory=str(ui)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
wav,base,pack=sys.argv[1:4]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
 a=b.new_page(viewport={'width':320,'height':780});a.set_default_timeout(165000)
 errors=[];a.on('pageerror',lambda e:errors.append(str(e)))
 a.add_init_script('''const localFetch=window.fetch;window.fetch=(url,options)=>localFetch(
 url==="https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin"?"/model-fixture.bin":url,options)''')
 a.goto(url);a.wait_for_selector('#mic:enabled');a.click('#ai')
 a.locator('[data-id=base] button').click()
 for i in range(12):
  a.wait_for_timeout(1500)
  print(a.locator('#body [role=status]').text_content())
  if a.evaluate('AI.available().some(m=>m.id==="base")'):break
 a.locator('[data-id=base] button').filter(has_text='انتخاب').click(timeout=20000)
 assert a.evaluate('AI.active()')=='base'
 a.on('dialog',lambda d:d.accept())
 a.locator('[data-id=base] button').filter(has_text='حذف').click()
 a.locator('[data-id=base] button').filter(has_text='دانلود').wait_for()
 assert a.evaluate('AI.active()')=='stock'
 print('PASS: pinned download (fixture), verify, select, remove, default fallback')
 a.set_input_files('#importModel',pack)
 a.locator('[data-id^="lite-"] button').filter(has_text='انتخاب').first.wait_for()
 print('PASS: raw Lite import')
 a.click('#compare');a.fill('#body textarea','کشتی گیران همکار نیز به لونا ادای احترام کردند.')
 a.set_input_files('#compareFile',wav)
 assert a.evaluate('dialog.scrollWidth<=dialog.clientWidth+1')
 a.click('#runCompare');a.wait_for_selector('#runCompare:enabled')
 print(a.locator('#scores').inner_text())
 assert a.locator('#scores p').count()==3 and not errors,errors
 assert a.evaluate('AI.wer("کتاب ها ۱","کتاب‌ها 1")===0')
 print('PASS: comparison and WER normalization')
 b.close()
server.shutdown()
