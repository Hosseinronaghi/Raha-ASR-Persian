import os,sys,subprocess,time,threading,http.server,pathlib,functools,tempfile
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
class Server(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Server,directory=str(ui)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
 wav=tmp+'/long.wav'
 subprocess.run(['ffmpeg','-v','error','-y','-i',sys.argv[1],'-filter_complex','[0:a]asplit=2[a][b];[a]apad=whole_dur=3575[a1];[a1][b]concat=n=2:v=0:a=1,apad=whole_dur=3600','-ar','16000','-ac','1','-t','3600',wav],check=True)
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
 a=b.new_page();a.goto(url);a.wait_for_selector('#mic:enabled')
 a.select_option('#language','fa');a.evaluate('AI.select("lite850")')
 t=time.time();a.set_input_files('#media',wav)
 for i in range(180):
  a.wait_for_timeout(5000);print(round(time.time()-t,1),a.evaluate('[$("clock").textContent,$("status").textContent,words.length]'))
  if a.is_visible('#mic'):break
 c=a.evaluate('cues');print(c[:1],c[-1:])
 assert c and c[0]['start']<20 and c[-1]['end']>3575
 print('PASS: 1h WAV, long silence between two speech sections, correct timeline')
 b.close()
server.shutdown()
