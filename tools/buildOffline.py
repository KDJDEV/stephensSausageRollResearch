"""Package a single-file portable demo using Pyodide 0.27.7 from npm."""

from pathlib import Path
from base64 import b64encode
import sys, json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from serve import catalogue

runtime = Path(sys.argv[1])
web = root / "web"
catalog = catalogue()
if "--worlds23" in sys.argv[3:]:
    for key in ("levels", "refs", "replays"):
        catalog[key] = [item for item in catalog[key] if 17 <= item["order"] <= 40]
if "--world2" in sys.argv[3:]:
    for key in ("levels", "refs", "replays"):
        catalog[key] = [item for item in catalog[key] if 17 <= item["order"] <= 26]
if "--world3" in sys.argv[3:]:
    for key in ("levels", "refs", "replays"):
        catalog[key] = [
            item for item in catalog[key]
            if 27 <= item["order"] <= 40 or item["order"] in (17, 18, 21)
        ]
        catalog[key].sort(key=lambda item: (bool(item.get("partial")), item["order"] in (17, 18, 21)))
if "--stills-only" in sys.argv[3:]:
    for ref in catalog["refs"]:
        for field in ("clipSeconds", "hdStart"):
            ref.pop(field, None)
orders = {str(ref["order"]) for ref in catalog["refs"]}
videoOrders = {str(ref["order"]) for ref in catalog["refs"] if "clipSeconds" in ref}



def encode(path):
    return b64encode(path.read_bytes()).decode()


def script(src):
    return "<script>" + src.replace("</script", "<\\/script") + "</script>"


def dump(data):
    return json.dumps(data).replace("</", "<\\/")


def read(path):
    return path.read_text(encoding="utf8")


page = read(web / "index.html").replace(
    '<link rel="stylesheet" href="/web/style.css">',
    "<style>" + read(web / "style.css") + "</style>",
)
code = script(read(runtime / "pyodide.js") + "\n") + script(
    read(runtime / "pyodide.asm.js") + "\n"
)
files = {
    k: encode(runtime / k)
    for k in ["pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
}
stills = {
    p.name: "data:image/jpeg;base64," + encode(p)
    for p in sorted((root / "reference").glob("*.jpg"))
    if p.stem.split("-")[0] in orders
}
# Run the source modules unchanged inside the in-memory Python filesystem.
sources = {
    name: read(root / "sim" / name)
    for name in ("__init__.py", "engine.py", "physics.py", "bridge.py")
}
kernel = f"""
import sys
from pathlib import Path
folder=Path('/app/sim')
folder.mkdir(parents=True, exist_ok=True)
for name,source in {sources!r}.items():
    (folder / name).write_text(source, encoding='utf8')
sys.path.insert(0, '/app')
from sim.bridge import dispatch
"""
bundle = {k: read(web / (k + ".js")) for k in ["three", "rounded", "scene", "app"]}
js = """
(async()=>{
 const files=FILES,original=window.fetch
 window.fetch=async (url,opts)=>{
   const name=String(url.url||url).split('/').pop()
   if(!files[name])throw Error('Unexpected external request '+name)
   const data=Uint8Array.from(atob(files[name]),c=>c.charCodeAt(0))
   const type=name.endsWith('.wasm')?'application/wasm':name.endsWith('.json')?'application/json':'application/zip'
   return new Response(data,{headers:{'Content-Type':type}})
 }
 const py=await loadPyodide({indexURL:'https://offline.invalid/'})
 window.fetch=original
 py.runPython(KERNEL)
 window.kernel=py.globals.get('dispatch')
 window.catalogue=CATALOGUE
 window.stills=STILLS
 window.clips=EMBEDDED_CLIPS
 const scripts=BUNDLE,urls={}
 for(let key of Object.keys(scripts)){
   let src=scripts[key]
   for(let [dep,url] of Object.entries(urls))src=src.replaceAll('./'+dep+'.js',url)
   urls[key]=URL.createObjectURL(new Blob([src],{type:'text/javascript'}))
 }
 await import(urls.app)
})().catch(e=>{console.error(e);document.getElementById('name').textContent='Load failed'
 document.getElementById('toast').hidden=false;document.getElementById('toast').textContent=e.message})
"""
for k, v in [
    ("FILES", files),
    ("KERNEL", kernel),
    ("CATALOGUE", catalog),
    ("STILLS", stills),
    (
        "EMBEDDED_CLIPS",
        {
            p.stem: "data:video/webm;base64," + encode(p)
            for p in sorted((root / "reference").glob("*.webm"))
            if p.stem in videoOrders
        },
    ),
    ("BUNDLE", bundle),
]:
    js = js.replace(k, dump(v), 1)
page = page.replace(
    '<script type="module" src="/web/app.js"></script>', code + script(js)
)
notice = (
    "Three.js\n"
    + read(web / "THREE-LICENSE.txt")
    + "\nPyodide 0.27.7, Mozilla Public License 2.0, https://github.com/pyodide/pyodide/tree/0.27.7\nPython https://docs.python.org/3/license.html\n"
)
notice += read(root / "tools/MPL-2.0.txt") + read(root / "tools/PYTHON-LICENSE.txt")
notice = notice.replace("-->", "-- >")
page += "\n<!-- " + notice + " -->\n"
Path(sys.argv[2]).write_text(page, encoding="utf8")
