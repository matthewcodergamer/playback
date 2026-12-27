import subprocess,sys,time,socket,base64,platform
from playwright.sync_api import sync_playwright
s=socket.socket(); s.bind(('',0)); P=str(s.getsockname()[1]); s.close(); srv=subprocess.Popen([sys.executable,'-m','http.server',P,'-d','web'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
mac=platform.system()=='Darwin'
sets=[['--use-angle=metal','--ignore-gpu-blocklist','--enable-gpu']] if mac else [['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']]
if mac: sets.append(['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
with sync_playwright() as p:
  for a in sets:
    try:
      b=p.chromium.launch(channel='chrome',args=a); pg=b.new_page(viewport={'width':1920,'height':1080}); pg.set_default_timeout(280000); pg.on('pageerror',lambda e:print('ERR',e)); pg.on('console',lambda m:print('LOG',m.text[:300]) if m.type=='error' else None)
      pg.goto(f'http://127.0.0.1:{P}/lab/window3d.html?shot&life&q=high'); pg.wait_for_selector('body[data-ready],#err:not([hidden])',timeout=250000)
      print(a[1 if len(a)>3 else 0], pg.evaluate("""()=>{const g=document.querySelector('#view').getContext('webgl2'),e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e?e.UNMASKED_RENDERER_WEBGL:g.RENDERER)+' | '+document.querySelector('#err').textContent}"""),flush=True)
      print(pg.evaluate("""async()=>{const L=__lab,v=document.querySelector('#view'),o=[],m=document.createElement('video');for(let i=0;i<8;i++){const t=performance.now();L.still({c:[3.5,2.2,26-i*.1],yaw:-10,pitch:-3,free:true,time:3+i/30,lens:1.7,film:{focus:21,wide:.5}});const u=v.toDataURL('image/jpeg',.94);o.push(Math.round(performance.now()-t))}return [o,'h264 '+m.canPlayType('video/mp4; codecs="avc1.42E01E"'),'yard '+L.G.yard.live]}"""),flush=True)
      open('out.jpg','wb').write(base64.b64decode(pg.evaluate("document.querySelector('#view').toDataURL('image/jpeg',.94)").split(',')[1])) if False else pg.screenshot(path=f'out_{a[1][-6:]}.png'); b.close()
    except Exception as e: print(a,'FAIL',str(e)[:400],flush=True)
srv.kill()
