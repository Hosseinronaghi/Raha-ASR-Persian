"""Read the first four WAV files in sorted FLEURS fa_ir/test order, 60.84 s of real recordings."""
import os,sys,subprocess,time,threading,http.server,pathlib,functools,tempfile
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
class Server(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Server,directory=str(ui)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
root=pathlib.Path(sys.argv[1])
refs={line.split('\t')[1]:line.split('\t')[2] for line in (root/'test.tsv').read_text().splitlines()}
files=sorted((root/'test').glob('*.wav'))[:4]
with sync_playwright() as p,tempfile.TemporaryDirectory() as tmp:
 wav=tmp+'/minute.wav'
 args=['ffmpeg','-v','error','-y']
 for f in files:args+=['-i',str(f)]
 subprocess.run(args+['-filter_complex','concat=n=4:v=0:a=1','-ar','16000','-ac','1',wav],check=True)
 ref=' '.join(refs[f.name] for f in files)
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
 a=b.new_page();a.set_default_timeout(360000);a.goto(url);a.wait_for_selector('#mic:enabled')
 a.select_option('#language','fa');a.select_option('#mode','1')
 for m in ('lite850','lite800','stock'):
  a.evaluate('m=>{clearNote();AI.select(m)}',m)
  t=time.time();a.set_input_files('#media',wav);a.wait_for_selector('#mic:visible')
  metrics=a.evaluate('ref=>[words.length,cues.at(-1).end,AI.wer(ref,join(words)),out.value.length]',ref)
  print(m,'elapsed',round(time.time()-t,2),'words / last cue / normalized WER % / chars',metrics)
  assert metrics[0]>35 and metrics[1]>52
 print('PASS: speech over one minute')
 b.close()
server.shutdown()
