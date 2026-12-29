import sys,json,os,pathlib,http.server,threading,functools
from playwright.sync_api import sync_playwright
ui=pathlib.Path(__file__).resolve().parents[1]/'ui'
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ui)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
 a=b.new_page(viewport={'width':360,'height':802})
 a.set_default_timeout(150000)
 errors=[]
 a.on('pageerror',lambda msg:errors.append(str(msg)))
 a.on('console',lambda m:print('Console',m.text[:260]) if m.type=='error' else None)
 a.goto(url);a.locator('#mic:enabled').wait_for()
 a.screenshot(path='/tmp/v30.png')
 a.click('#prefs');a.select_option('#faModel','raha');a.locator('#body textarea').first.fill('رها ویس\nتهران');a.click('#close')
 a.select_option('#mode','4');a.select_option('#language','fa')
 a.set_input_files('#media',sys.argv[1])
 a.locator('#mic').wait_for(state='visible')
 print('real audio',a.evaluate('[detected,words.length,out.value,$("status").textContent]'))
 assert a.evaluate('detected==="fa" && words.length>1 && $("status").textContent.includes("Raha")')
 a.click('#review');assert a.locator('.wordGrid button').count()>1
 assert a.locator('#body details').count()==2
 a.locator('.wordGrid button').first.click()
 a.locator('.inspect button').last.click();a.locator('.inspect button:last-child:enabled').wait_for()
 print('retry',a.locator('.inspect p').inner_text())
 assert 'ممکن نشد' not in a.locator('.inspect p').inner_text()
 a.click('#close')
 a.select_option('#style','raw');assert a.evaluate('out.value===join(words)')
 a.select_option('#style','sub')
 a.fill('#out','آزمون');a.click('#learn');a.locator('#body input').first.fill('رهاویس');a.locator('#body input').last.fill('رها ویس')
 a.locator('#body button').last.click()
 assert a.evaluate('opt.dict.startsWith("رهاویس = رها ویس")')
 assert a.evaluate('Farsi.mapping(opt.dict)("بهرهاویس رهاویس")==="بهرهاویس رها ویس"')
 assert not errors,errors
 print('PASS: adapted model, accurate mode, alternate, names, review, seek, retry, raw, subtitles, approved dictionary')
 b.close()
server.shutdown()
