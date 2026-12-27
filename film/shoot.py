# Films shots of the page, one picture after the other, into one file each: python3 film/shoot.py group.json out
import subprocess,sys,time,socket,base64,json,platform,os,traceback
from playwright.sync_api import sync_playwright
jobs=json.load(open('film/plan.json'))[sys.argv[1]]; out=sys.argv[2]; os.makedirs(out,exist_ok=True); mac=platform.system()=='Darwin'; W,H=1920,1080
GPU=['--use-angle=metal','--ignore-gpu-blocklist','--enable-gpu'] if mac else ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']; KW=dict(channel='chrome') if mac or os.environ.get('CI') else {}
s=socket.socket(); s.bind(('',0)); P=s.getsockname()[1]; s.close(); srv=subprocess.Popen([sys.executable,'-m','http.server',str(P),'--bind','127.0.0.1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for _ in range(120):
    try: socket.create_connection(('127.0.0.1',P),1).close(); break
    except OSError: time.sleep(.5)
def writer(path,w=W,h=H): return subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-c:v','mjpeg','-framerate','30','-i','-','-vf',f'scale={w}:{h}:flags=lanczos,format=yuv420p','-c:v','libx264','-crf','18','-maxrate','24M','-bufsize','36M','-preset','fast','-r','30',path],stdin=subprocess.PIPE)
RUN=open('film/run.js').read()
with sync_playwright() as p:
  pages={}
  def page(src,q='ultra',size=(W,H),dpr=1):
    key=(src,q,size,dpr)
    if key not in pages:
      b=p.chromium.launch(args=GPU,**KW); pg=b.new_context(viewport={'width':size[0],'height':size[1]},device_scale_factor=dpr).new_page(); pg.set_default_timeout(280000); pg.on('pageerror',lambda e:print('ERR',str(e)[:400],flush=True)); pg.on('console',lambda m:print('LOG',m.text[:300],flush=True) if m.type=='error' and '404' not in m.text else None)
      pg.goto(f'http://127.0.0.1:{P}/web/lab/window3d.html?shot&life&q={q}' if src=='now' else f'http://127.0.0.1:{P}/old/{src}/web/lab/window3d.html?shot&q=high'); pg.wait_for_selector('body[data-ready],#err:not([hidden])',timeout=270000); pg.evaluate(RUN); pg.evaluate("([a,b])=>{window.X=eval(a);window.OLD=eval(b)}",[open('film/extras.js').read(),open('film/old.js').read()]); pg.evaluate('(p)=>{window.PTS=p;window.YARD={fps:15,n:48}}',json.load(open('film/points.json'))); pages[key]=pg
    return pages[key]
  for j in jobs:
    t0=time.time(); n=j['id']; tmp=f'{out}/{n}.part.mp4'; done=f'{out}/{n}.mp4'
    try:
      if j['kind']=='skeleton':
        json.dump(page('now').evaluate("()=>FILM.skeleton()"),open(f'{out}/{n}.json','w')); print(n,'ok',flush=True); continue
      if j['kind']=='phone':
        pg=page('now','high',(844,390),2); k=pg.evaluate("()=>FILM.phoneStart()"); w=writer(tmp,1688,780); i=0
        while pg.evaluate("()=>FILM.phoneStep()"): w.stdin.write(pg.screenshot(type='jpeg',quality=95)); i+=1
        log=pg.evaluate("()=>FILM.log")
      elif j['kind']=='play':
        pg=page('now','ultra',(960,540),2); pg.evaluate(open('film/play.js').read()) if not pg.evaluate("()=>!!window.PLAY") else None; pg.evaluate("(n)=>PLAY.ready(n)",j['shot']); w=writer(tmp); i=0
        while pg.evaluate("()=>PLAY.step()"):
          if pg.evaluate("()=>PLAY.rolling"): w.stdin.write(pg.screenshot(type='jpeg',quality=95)); i+=1
        log=pg.evaluate("()=>PLAY.log")
      elif j['kind']=='old':
        pg=page(j['old']); N=round(j['len']*30); w=writer(tmp)
        for i in range(N): w.stdin.write(base64.b64decode(pg.evaluate("([n,t])=>FILM.old(n,t)",[j['shot'],i/30])))
        i=N; log=None
      else:
        pg=page('now',j.get('q','ultra')); N=pg.evaluate("([k,n,l])=>FILM.ready(k,n,l)",[j['kind'],j['shot'],j.get('len')]); w=writer(tmp)
        for i in range(N): w.stdin.write(base64.b64decode(pg.evaluate("(k)=>FILM.next(k)",j.get('scale',1.3 if mac else 1))))
        i=N; log=pg.evaluate("()=>FILM.log")
      w.stdin.close(); assert w.wait()==0; os.replace(tmp,done)
      if log: json.dump(log,open(f'{out}/{n}.json','w'))
      print(n,i,'pictures',round(time.time()-t0,1),'s',flush=True)
    except Exception: print(n,'FAILED',flush=True); traceback.print_exc()
srv.kill()
