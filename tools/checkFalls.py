"""Sample the Three.js meshes at deterministic times with real engine states.

Run python tools/checkFalls.py [optional-frame-directory] with Playwright.
The test page serves only bundled modules and advances the scene manually.
"""

from pathlib import Path
import base64
import os
import sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from sim.bridge import viewState
from sim.engine import Level, Game

frames = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if frames:
    frames.mkdir(exist_ok=True, parents=True)

# This probe is appended to the test response only.
probe = """
window.sample=({level,before,after,key,save})=>{
 layout({walls:[],ladders:[],...level},false)
 show(before)
 show(after,true,key)
 const poses=[],images=[]
 for(let n=0;n<=100;n++){
  drawPose(n/100)
  const positions=[chef,food[0],deckMeshes[0],forkMesh].map(g=>g?.position.toArray())
  if(positions[2])positions[2]=deckMeshes[0].position.clone().add(vector(...after.platforms[0].cells[0])).toArray()
  poses.push([...positions,food[0].children[0].rotation.x])
  if(save&&[0,25,50,75,100].includes(n)){
   renderer.render(scene,camera)
   images.push(el.toDataURL().split(',')[1])
  }
 }
 return {poses,images}
}
"""


def serve(route):
    file = route.request.url.rsplit("/", 1)[-1]
    if not file:
        return route.fulfill(
            content_type="text/html",
            body="""
        <style>body{margin:0}#view{height:100vh}</style><div id="view"></div><div id="side" hidden></div>
        <script>window.requestAnimationFrame=()=>0</script>
        <script type="module" src="scene.js"></script>""",
        )
    if file not in ("scene.js", "rounded.js", "three.js"):
        return route.abort()
    script = (root / "web" / file).read_text(encoding="utf8")
    route.fulfill(
        content_type="text/javascript",
        body=script + (probe if file == "scene.js" else ""),
    )


def check(page, level, keys, targets):
    g = Game(level)
    g.replay(keys[:-1])
    old = viewState(level, g.state)
    new = viewState(level, g.step(keys[-1]))

    def sample(a, b, key):
        result = page.evaluate(
            "args=>sample(args)",
            dict(
                level=level.data, before=a, after=b, key=key, save=bool(frames and key)
            ),
        )
        for i, raw in enumerate(result["images"]):
            (frames / f"{level.name}-{i}.png").write_bytes(base64.b64decode(raw))
        return result["poses"]

    forward = sample(old, new, keys[-1])
    reverse = sample(new, old, None)
    for i in targets:
        first, last = forward[0][i], forward[-1][i]
        assert first[1] > last[1] and first[0] != last[0], level.name
        assert 0 < abs(forward[25][i][0] - first[0]) < abs(first[0] - last[0])
        assert last[1] < forward[75][i][1] < first[1]
        for a, b in zip(forward, reversed(reverse)):
            if a[i][1] < first[1] - 1e-8:
                assert abs(a[i][0] - last[0]) < 1e-8 and abs(a[i][2] - last[2]) < 1e-8
                if i == 1:
                    assert abs(a[4] - forward[-1][4]) < 1e-8
            assert all(abs(x - y) < 1e-8 for x, y in zip(a[i], b[i]))
    print(level.name, "passed")


with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"), args=["--enable-unsafe-swiftshader"]
    )
    page = browser.new_page(viewport=dict(width=620, height=480))
    page.route("**/*", serve)
    page.goto("http://localhost/")
    page.wait_for_function("typeof window.sample==='function'", polling=50)
    check(page, Level.load(next((root / "levels").glob("02-*.json"))), "SSW", [1])
    check(page, Level.load(root / "levels/lab-fork-drop.json"), "E", [0, 1])
    check(page, Level.load(root / "drafts/60-sea-dragon.json"), "NNWW", [2])
    check(
        page,
        Level(
            dict(
                name="Rider",
                terrain=[[0, 0, 0]],
                grills=[],
                player=dict(pos=[0, 0, 1], facing="E"),
                sausages=[dict(pos=[0, 0, 0], axis="Y")],
            )
        ),
        "E",
        [0, 1],
    )
    check(
        page,
        Level(
            dict(
                name="Loose fork",
                terrain=[[0, 0, 0], [1, 0, 0], [4, 0, 0]],
                grills=[],
                player=dict(pos=[0, 0, 0], facing="W"),
                looseFork=dict(pos=[1, 0, 0], facing="E"),
                sausages=[dict(pos=[4, 0, 0], axis="Y")],
            )
        ),
        "E",
        [3],
    )
    browser.close()
