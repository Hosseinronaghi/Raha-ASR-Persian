"""Run with Playwright, Chromium, ffmpeg, espeak-ng. No network or real microphone."""
import os, subprocess, pathlib, tempfile, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
serv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ui)))
threading.Thread(target=serv.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%serv.server_port
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
 os.chdir(tmp)
 for lang,txt in [('en','Hello everyone. We are testing speech recognition. This is a beautiful day for a walk in the park.'),('fa','سلام، حال شما چطور است؟ امروز هوا خیلی خوب است و من می‌خواهم به خانه بروم.')]:
  subprocess.run(['espeak-ng','-v',lang,'-w',lang+'.wav',txt],check=True)
 subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=size=320x180:rate=15','-i','en.wav','-c:v','mpeg4','-c:a','aac','-shortest','en.mp4'],check=True)
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-audio-capture='+tmp+'/en.wav'])
 a=b.new_page(viewport={'width':390,'height':810})
 errors=[]
 a.on('pageerror',lambda m:errors.append(str(m)))
 a.on('console',lambda m:print(m.text[:300]) if m.type=='error' else None)
 a.goto(url)
 for width in (320,390,900,1440):
  a.set_viewport_size({'width':width,'height':820})
  assert a.evaluate('document.documentElement.scrollWidth<=innerWidth')
 for lang,f in [('en','en.wav'),('fa','fa.wav'),('auto','en.mp4')]:
  a.select_option('#language',lang)
  a.set_input_files('#media',f)
  a.locator('#mic').wait_for(state='visible',timeout=90000)
  text,lines,detected=a.evaluate('[out.value,cues,detected]')
  print(lang,detected,text)
  assert text and lines and detected==f[:2]
  if lang=='auto':assert 'park' in text.lower(),text
  assert all(c['end']>c['start']>=0 for c in lines)
  assert a.evaluate('audio.readyState')>0, 'Audio preview unsupported'
  if lang=='en':
   for ext in ('TXT','SRT','VTT','JSON'):
    a.select_option('#format',ext)
    with a.expect_download() as d:a.click('#save')
    s=d.value.path().read_text()
    if ext=='TXT':assert text==s
    if ext=='SRT':assert s.startswith('1\n00:') and ' --> ' in s
    if ext=='VTT':assert s.startswith('WEBVTT\n\n')
    if ext=='JSON':assert json.loads(s)['text']==text
   a.click('#cues');a.locator('#body textarea').first.fill('Edited cue');a.click('#close')
   assert 'Edited cue' in a.evaluate('subtitles(false)')
  a.evaluate('clearNote()')
 a.select_option('#language','en')
 a.click('#mic');a.wait_for_timeout(6500);a.click('#stop');a.locator('#mic').wait_for(state='visible',timeout=90000)
 print('Mic',a.evaluate('out.value'))
 assert len(a.evaluate('out.value'))>5
 assert a.evaluate('store("notes","getAll")')==[]
 a.click('#prefs');a.locator('input[type=checkbox]').first.check();a.click('#close')
 a.fill('#out','Test note');a.click('#fresh');a.click('#history');a.locator('#dialog').get_by_text('Test note').wait_for(timeout=5000)
 a.click('#close');a.click('#langUI');a.locator('html[lang=en]').wait_for()
 a.click('#theme');assert a.locator('html').get_attribute('dir')=='ltr'
 a.goto(url+'?ime');assert a.is_visible('#insert') and not a.is_visible('#pick')
 assert not errors,errors
 print('PASS: file, language ID, live, exports, timed edit, history, locales, layout, IME layout')
 b.close()
serv.shutdown()
