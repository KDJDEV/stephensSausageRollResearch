"""Watch solver solutions move by move in the existing viewer.

Serves the normal app plus a small playback panel. No app files are changed.
The panel drives the viewer with its own keys (arrows and Z).

    python tools/watchSolutions.py --open
    python tools/watchSolutions.py --results other_dir --port 8766
"""

import argparse
import json
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from serve import Handler  # noqa: E402
from sim.engine import Level, levelsDir  # noqa: E402
from sim.tas import tasInputs  # noqa: E402

panel = r"""
const $=id=>document.getElementById(id)
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const solutions=await (await fetch('/solutions')).json()
const box=document.createElement('div')
box.className='panel'
box.style.cssText='position:fixed;right:22px;top:82px;z-index:20;width:280px;padding:12px;display:grid;grid-template-columns:minmax(0,1fr);gap:8px'
box.innerHTML=`<small>SOLUTION PLAYBACK</small><select id="solPick" style="width:100%;min-width:0"></select>
<b id="solStep"></b>
<div class="row" style="justify-content:space-between;gap:4px"><button id="solLoad">Restart</button><button id="solBack">◀</button><button id="solPlay">Play</button><button id="solNext">▶</button></div>
<label>Delay <select id="solDelay"><option value="700">slow</option><option value="300" selected>normal</option><option value="175">fast</option><option value="30" data-instant>very fast</option><option value="0" data-instant>very very fast</option></select></label>`
document.body.append(box)
solutions.forEach((s,i)=>$('solPick').add(new Option(s.label,i)))
const keys={N:'ArrowUp',E:'ArrowRight',S:'ArrowDown',W:'ArrowLeft'}
let playing=false,working=false,ready=false,stopped='',session=0
const current=()=>solutions[$('solPick').value]
function view(){try{return JSON.parse($('state').textContent)}catch{return null}}
// How far along the solution the board is, or -1 if it has left the path.
function position(){
  const v=view(),s=current()
  if(!v||!ready||parseInt(s.level,10)!==v.level.order||!s.actions.startsWith(v.actions))return -1
  return v.actions.length
}
function show(){
  const n=position()
  $('solStep').textContent=n<0?'Off the path · press Restart':`Move ${n} / ${current().actions.length}`
  if(stopped)$('solStep').textContent+=' · '+stopped
  $('solPlay').textContent=playing?'Pause':'Play'
}
async function until(test){for(let i=0;i<200&&!test();i++)await sleep(25);return test()}
function press(key){
  document.activeElement?.blur()
  dispatchEvent(new KeyboardEvent('keydown',{key}))
}
async function load(){
  playing=false;ready=false;stopped='';session++
  await until(()=>!working)
  const order=parseInt(current().level,10)
  const option=[...$('levels').options].find(o=>new RegExp('^(Draft )?'+order+' ·').test(o.text))
  $('levels').value=option.value
  $('levels').dispatchEvent(new Event('change'))
  await until(()=>view()?.level.order===order&&view().actions==='')
  ready=true;show()
}
async function step(){
  const n=position(),a=current().actions
  if(working||n<0||n>=a.length)return false
 working=true;stopped=''
 let moved
 if(playing && $('solDelay').selectedOptions[0].hasAttribute('data-instant')){
  const detail={action:a[n]}
  // A previous animated move may still be finishing after a speed change.
  await until(()=>{
   if(!playing||position()!==n)return true
   dispatchEvent(new CustomEvent('replay-step',{detail}))
   return !detail.busy
  })
  if(detail.done){
   await detail.done
   moved=position()===n+1
  }else if(playing&&!detail.busy){
   press(keys[a[n]])
   moved=await until(()=>position()===n+1)
  }
 }else{
  press(keys[a[n]])
  moved=await until(()=>position()===n+1)
 }
 if(!moved&&ready&&position()===n){
  const status=view().state.status
  stopped=status==='playing'?('Stopped on '+a[n]+' at move '+(n+1)+' · '+($('toast').textContent||'Move rejected')):status
 }
 working=false;show()
  return moved
}
$('solPick').onchange=load
$('solLoad').onclick=load
$('solNext').onclick=()=>{playing=false;step()}
$('solBack').onclick=()=>{playing=false;stopped='';if(position()>0)press('z');show()}
$('solPlay').onclick=async()=>{
  if(playing){playing=false;return show()}
  if(position()<0||position()>=current().actions.length)await load()
  const id=++session
  playing=true;stopped='';show()
  while(id===session&&playing&&await step())await sleep(+$('solDelay').value)
  if(id!==session)return
  playing=false;show()
}
await until(()=>view())
await load()
"""


def solutions(folder):
    found = []
    for path in sorted(folder.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf8"))
        mode = path.name.split("-")[0]
        level = doc["level"]
        source = levelsDir / level
        if not source.is_file():
            source = levelsDir.parent / "drafts" / level
        name = Level.load(source).name
        label = f"{int(level[:2])} {name} · {len(doc['actions'])} moves"
        label += f" (TAS {tasInputs.get(name, '?')}) · {mode}"
        if "cooked" in doc:
            label = f"{int(level[:2])} {name} · PARTIAL {doc['cooked']} cooked · {mode}"
        found.append(dict(level=level, actions=doc["actions"], label=label))
    return sorted(found, key=lambda s: (s["level"], s["label"]))


class Viewer(Handler):
    folder = root / "results/mcts_results"

    def reply(self, text, kind):
        raw = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/web/index.html"):
            page = (root / "web/index.html").read_text(encoding="utf8")
            tag = '<script type="module" src="/watch.js"></script></body>'
            version = (root / "web/app.js").stat().st_mtime_ns
            page = page.replace('/web/app.js"', f'/web/app.js?v={version}"')
            self.reply(page.replace("</body>", tag), "text/html")
        elif self.path == "/watch.js":
            self.reply(panel, "text/javascript")
        elif self.path == "/solutions":
            self.reply(json.dumps(solutions(self.folder)), "application/json")
        else:
            super().do_GET()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--results", default=str(root / "results/mcts_results"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    Viewer.folder = Path(args.results)
    if not solutions(Viewer.folder):
        sys.exit(f"No solution files in {Viewer.folder}")
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Viewer)
    url = f"http://127.0.0.1:{httpd.server_port}/"
    print("Solution viewer •", url, flush=True)
    if args.open:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    httpd.serve_forever()
