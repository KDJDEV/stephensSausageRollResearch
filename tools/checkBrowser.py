"""Optional Playwright desktop integration check. Supply the URL or an HTML file."""

import sys, os, json
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765/"
if not url.startswith(("file:", "http:", "https:")):
    url = Path(url).resolve().as_uri()
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.environ.get("CHROMIUM"), args=["--enable-unsafe-swiftshader"]
    )
    p = b.new_page(viewport={"width": 1280, "height": 800})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    if url.startswith("file:"):
        p.context.set_offline(True)
    p.goto(url)
    p.wait_for_function('document.getElementById("name").textContent==="Southjaunt"')
    p.keyboard.press("w")
    p.wait_for_function('document.getElementById("moves").textContent==="1"')
    p.wait_for_timeout(300)
    p.keyboard.press("z")
    assert p.inner_text("#moves") == "0"
    # Turn a sausage into the water from the bank in Southjaunt.
    p.wait_for_timeout(240)
    for i, key in enumerate(("ArrowDown", "ArrowDown", "ArrowLeft"), 1):
        p.keyboard.press(key)
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=str(i)
        )
        p.wait_for_timeout(410 if i == 3 else 260)
    loss = json.loads(p.text_content("#state"))["state"]
    assert loss["status"] == "lost" and loss["sausages"][0]["lost"]
    assert loss["playerLost"] is False and loss["pos"] == [1, 1, 0]
    assert p.inner_text("#message") == "Sausage lost in the water"
    p.click("#again")
    assert p.inner_text("#moves") == "2" and p.is_hidden("#result")
    p.click("#restart")
    p.wait_for_function('document.getElementById("moves").textContent==="0"')
    p.click("#edit")
    p.mouse.click(941, 620)
    assert p.is_enabled("#back")
    p.click("#back")
    with p.expect_download() as download:
        p.click("#export")
    assert download.value.suggested_filename == "Southjaunt.json"
    p.click("#test")
    p.wait_for_selector("#playing", state="visible")
    p.click("#debug")
    p.set_input_files("#replay", str(root / "replays/southjaunt.json"))
    p.wait_for_function('document.getElementById("moves").textContent==="34"')
    assert p.inner_text("#message") == "Puzzle complete"
    p.click("#close")
    p.click("#undo")
    assert p.inner_text("#moves") == "33"
    p.click("#restart")
    p.wait_for_function('document.getElementById("moves").textContent==="0"')
    p.click("#edit")
    p.set_input_files("#file", str(root / "levels/01-lachrymose-head.json"))
    p.wait_for_function(
        'document.getElementById("name").textContent==="Lachrymose Head"'
    )
    p.click("#test")
    p.wait_for_selector("#playing", state="visible")
    p.click("#ref")
    for index, n in [(2, "32"), (15, "112"), (24, "50")]:
        p.select_option("#refList", str(index))
        p.locator("#marks button").last.click()
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=n
        )
        assert p.inner_text("#message") == "Puzzle complete"
        p.wait_for_function("width=>document.querySelector('#still').naturalWidth===width",arg=960 if index==24 else 640)
    p.click("#close")
    p.select_option("#levels", label="Lab · Lift workshop")
    p.wait_for_function('document.getElementById("name").textContent==="Lift workshop"')
    p.keyboard.press("a")
    p.wait_for_timeout(300)
    held = json.loads(p.text_content("#state"))
    assert held["state"]["skewered"] == 0
    for key, y in [("s", 4), ("w", 3)]:
        p.keyboard.press(key)
        p.wait_for_timeout(425)
        state = json.loads(p.text_content("#state"))["state"]
        assert state["pos"] == [2, y, 0] and state["facing"] == "W"
        assert state["skewered"] == 0 and state["sausages"][0]["pos"] == [1, y, 0]
    assert state == held["state"] and p.inner_text("#moves") == "3"
    for key in "dddw":
        p.keyboard.press(key)
        p.wait_for_timeout(420)
    assert p.inner_text("#moves") == "7"
    assert json.loads(p.text_content("#state"))["state"]["facing"] == "W"

    # The lower post catches the free half during retraction.
    fixture = {
        "name": "Skewer release",
        "order": 0,
        "terrain": [[x, y, 0] for x in range(4) for y in range(2)],
        "grills": [],
        "walls": [[3, 0, 0], [1, 1, 0], [2, -1, 0]],
        "ladders": [],
        "player": {"pos": [0, 0, 0], "facing": "E"},
        "sausages": [{"pos": [2, 0, 0], "axis": "Y"}],
        "experimentalSkewer": True,
    }
    p.click("#edit")
    p.set_input_files(
        "#file",
        {
            "name": "release.json",
            "mimeType": "application/json",
            "buffer": json.dumps(fixture).encode(),
        },
    )
    p.wait_for_function(
        'document.getElementById("name").textContent==="Skewer release"'
    )
    p.click("#test")
    p.wait_for_selector("#playing", state="visible")
    for key, index, facing in [
        ("d", 0, "E"),
        ("w", 0, "E"),
        ("a", None, "E"),
        ("w", None, "N"),
    ]:
        p.keyboard.press(key)
        p.wait_for_timeout(480)
        state = json.loads(p.text_content("#state"))["state"]
        assert (state["skewered"], state["facing"]) == (index, facing)
    assert p.inner_text("#moves") == "3"
    p.select_option("#levels", label="Draft 41 · Wretch's Retreat")
    p.wait_for_function(
        'document.getElementById("name").textContent.startsWith("Wretch")'
    )
    assert p.inner_text("#version") == "v0.22"
    for key in ["Down", "Up", "Left", "Left", "Left"]:
        p.keyboard.press("Arrow" + key)
        p.wait_for_timeout(480)
    assert p.inner_text("#holdLabel") == "Skewered · Facing west"
    assert p.inner_text("#moves") == "5"
    for method in ("button", "keyboard"):
        for step, direction, y in [("stepB", "Down", 4), ("stepA", "Up", 3)]:
            if method == "button":
                p.click("#" + step)
            else:
                p.keyboard.press("Arrow" + direction)
            p.wait_for_timeout(480)
            state = json.loads(p.text_content("#state"))["state"]
            assert state["pos"] == [5, y, 0] and state["facing"] == "W"
            assert state["skewered"] == 1
            assert state["sausages"][1]["pos"] == [3, y, 0]
    p.keyboard.press("ArrowLeft")
    p.wait_for_selector("#toast")
    assert "(2, 3, 0)" in p.inner_text("#toast")
    assert p.inner_text("#moves") == "9"
    for label, key, expected in [
        ("Barrel crossing", "Left", [4, 2, 1]),
        ("Fork drop", "Right", [3, 2, 1]),
    ]:
        p.select_option("#levels", label="Lab · " + label)
        p.wait_for_function(
            'n=>document.getElementById("name").textContent===n', arg=label
        )
        before = json.loads(p.text_content("#state"))["state"]
        p.keyboard.press("Arrow" + key)
        p.wait_for_function('document.getElementById("moves").textContent==="1"')
        p.wait_for_timeout(410)
        after = json.loads(p.text_content("#state"))["state"]
        assert (
            after["pos"] == expected and after["riding"] == 0 and after["facing"] == "E"
        )
        assert after["sausages"][0]["down"] == 1
        if label == "Fork drop":
            assert after["looseFork"]["pos"] == [
                4,
                2,
                2,
            ] and "Fork detached" in p.inner_text("#pose")
        else:
            assert after["sausages"][0]["heat"] == [0, 0, 1, 1]
        p.keyboard.press("z")
        assert json.loads(p.text_content("#state"))["state"] == before
    p.click("#ref")
    for ref, steps in [(19, 13), (59, 1), (17, 14), (50, 5), (83, 40)]:
        p.select_option("#refList", str(ref))
        p.wait_for_function("document.querySelector('#movie').readyState>=1")
        p.click("#nextFrame")
        p.wait_for_function("document.querySelector('#movie').currentTime>0")
        p.evaluate("document.querySelector('#movie').play()")
        p.wait_for_function("document.querySelector('#movie').currentTime>0.12")
        p.evaluate("document.querySelector('#movie').pause()")
        p.locator("#marks button").last.click()
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=str(steps)
        )
        assert json.loads(p.text_content("#state"))["level"]["order"] == ref + 1
    for i in range(16,40):
        p.select_option("#refList", str(i))
        p.wait_for_function("()=>!document.querySelector('#hdPoints').disabled")
        assert p.inner_text('label[for=hdPoints]') == f"World {2 if i < 26 else 3} recording"
        p.select_option("#hdPoints", index=2)
        p.wait_for_function("""()=>{
            const m=document.querySelector('#movie')
            const f=document.querySelector('#hdPoints').options[2].value
            return !m.seeking && m.videoWidth===960 && m.videoHeight===540 &&
                document.querySelector('#hdStamp').textContent.endsWith('· '+f)
        }""")
    p.select_option("#refList", "16")
    p.locator("#marks button").filter(has_text="77 ·").first.click()
    p.wait_for_function("document.getElementById('moves').textContent==='77'")
    p.keyboard.press("ArrowRight")
    p.wait_for_function("document.getElementById('moves').textContent==='78'")
    pose = json.loads(p.text_content("#state"))["state"]
    assert pose["pos"] == [4,-6,0] and pose["facing"] == "S"
    assert pose["sausages"][0]["pos"] == [6,-5,0]
    p.wait_for_timeout(380)
    p.keyboard.press("z")
    assert json.loads(p.text_content("#state"))["state"]["sausages"][0]["pos"] == [5,-5,0]
    for board, count in [(17,179), (24,100), (25,50)]:
        p.select_option("#refList", str(board-1))
        p.locator("#marks button").last.click()
        p.wait_for_function(
            "n=>document.getElementById('moves').textContent===n",arg=str(count))
        assert p.inner_text("#message") == "Puzzle complete"
    # These shots are well past the old opening-only clips.
    for order, later in [(26, 627.9), (72, 2526.92), (75, 2704.63), (86, 3337.37)]:
        p.select_option("#refList", str(order - 1))
        p.click("#laterView")
        p.wait_for_function(
            """target=>{
            const movie=document.getElementById('movie')
            return movie.paused && !movie.seeking && movie.readyState>=2 &&
               Math.abs(parseFloat(document.getElementById('stamp').textContent)-target)<.04
        }""",
            arg=later,
        )
        p.click("#exitView")
        p.wait_for_function(
            "()=>{const m=document.getElementById('movie'); return !m.seeking && Math.abs(m.currentTime-m.duration+2)<.05}"
        )
        p.click("#openingView")
        p.wait_for_function(
            "()=>{const m=document.getElementById('movie');return !m.seeking && m.currentTime < 5}"
        )
    p.select_option("#refList", "26")
    p.locator("#marks button").last.click()
    p.wait_for_function('document.getElementById("moves").textContent==="10"')
    assert json.loads(p.text_content("#state"))["state"]["pos"] == [0, 3, 0]
    p.wait_for_function('document.getElementById("still").naturalWidth===960')
    p.select_option("#refList", "18")
    for step, link in [(26, 1), (63, 0)]:
        p.locator("#marks button").filter(has_text=f"{step} ·").click()
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=str(step)
        )
        before = json.loads(p.text_content("#state"))["state"]
        p.keyboard.press("ArrowLeft")
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=str(step + 1)
        )
        p.wait_for_timeout(580)
        t = json.loads(p.text_content("#state"))["state"]
        assert t["pos"] == before["pos"] == [6, 1, 0] and t["skewered"] == link
        assert (
            t["sausages"][link]["pos"] == [5, 0, 0]
            and t["sausages"][link]["heat"] == [1] * 4
        )
        assert t["sausages"][1 - link] == before["sausages"][1 - link]
        assert p.inner_text("#holdLabel") == "Skewered · Facing west"
        p.keyboard.press("z")
        assert json.loads(p.text_content("#state"))["state"] == before
    p.locator("#marks button").last.click()
    p.wait_for_function('document.getElementById("moves").textContent==="84"')
    assert p.inner_text("#message") == "Puzzle complete"
    p.click("#close")
    p.click("#edit")
    fixture.update(
        name="Side climb",
        terrain=[[x, y, int(y == 0)] for x in range(4) for y in range(3)],
        walls=[],
        ladders=[{"pos": [1, 1, 0], "dir": "N"}],
        player={"pos": [1, 1, 0], "facing": "S"},
        sausages=[{"pos": [3, 1, 0], "axis": "Y"}],
    )
    p.set_input_files(
        "#file",
        {
            "name": "ladder.json",
            "mimeType": "application/json",
            "buffer": json.dumps(fixture).encode(),
        },
    )
    p.wait_for_function('document.getElementById("name").textContent==="Side climb"')
    p.click("#test")
    p.wait_for_selector("#playing", state="visible")
    p.keyboard.press("ArrowUp")
    p.wait_for_selector("#toast")
    assert "sideways" in p.inner_text("#toast") and p.inner_text("#moves") == "0"
    for key in ("ArrowRight", "ArrowUp"):
        p.keyboard.press(key)
        p.wait_for_timeout(290)
    assert json.loads(p.text_content("#state"))["state"]["pos"] == [1, 0, 1]
    # One step reaches the handle. A turn lets the fork hang over water,
    # but a second Up cannot follow it. The terrain to the west is lower.
    p.wait_for_timeout(240)
    p.click("#edit")
    probe = dict(
        name="Edge and handle",
        terrain=[[1, 1, 1], [2, 1, 1], [3, 1, 1], [0, 1, 0], [4, 2, 0], [5, 2, 0]],
        grills=[],
        walls=[],
        ladders=[],
        player=dict(pos=[1, 1, 1], facing="E"),
        looseFork=dict(pos=[3, 1, 1], facing="E"),
        sausages=[dict(pos=[4, 2, 0], axis="X")],
    )
    p.set_input_files(
        "#file",
        {
            "name": "edge.json",
            "mimeType": "application/json",
            "buffer": json.dumps(probe).encode(),
        },
    )
    p.wait_for_function(
        "document.querySelector('#name').textContent==='Edge and handle'"
    )
    p.click("#test")
    p.wait_for_selector("#playing", state="visible")

    def readPose():
        return json.loads(p.text_content("#state"))["state"]

    entry = readPose()
    assert entry["looseFork"]["pos"] == [3, 1, 1]
    p.keyboard.press("ArrowLeft")
    p.wait_for_selector("#toast")
    assert readPose() == entry and p.inner_text("#moves") == "0"
    p.keyboard.press("ArrowRight")
    p.wait_for_function("document.querySelector('#moves').textContent==='1'")
    assert readPose()["pos"] == [2, 1, 1] and readPose()["looseFork"] is None
    p.keyboard.press("ArrowUp")
    p.wait_for_function("document.querySelector('#moves').textContent==='2'")
    overhang = readPose()
    assert overhang["facing"] == "N"
    p.keyboard.press("ArrowUp")
    p.wait_for_selector("#toast")
    assert readPose() == overhang and p.inner_text("#moves") == "2"
    p.keyboard.press("z")
    p.keyboard.press("z")
    assert readPose() == entry
    # A platform loses its last support. Confirm play continues, then undo.
    p.select_option("#levels", label="Draft 60 · Sea Dragon")
    p.wait_for_function('document.getElementById("name").textContent==="Sea Dragon"')
    for i, key in enumerate(("ArrowUp", "ArrowUp", "ArrowLeft", "ArrowLeft")):
        before = readPose()
        assert not before["platforms"][0]["sunk"]
        p.keyboard.press(key)
        p.wait_for_function(
            'n=>document.getElementById("moves").textContent===n', arg=str(i + 1)
        )
        p.wait_for_timeout(520 if i == 3 else 210)
    assert readPose()["platforms"][0]["sunk"] and readPose()["status"] == "playing"
    assert "1 platform sank" in p.inner_text("#pose")
    p.keyboard.press("z")
    assert readPose() == before and "sank" not in p.text_content("#pose")
    p.wait_for_timeout(480)
    assert p.locator("#levels optgroup").count() == 8
    assert p.locator("#refList option").count() == 86
    for number, title in [(27, "Cold Jag"), (66, "Sty"), (86, "God Pillar")]:
        p.select_option("#levels", label=("" if number <= 40 else "Draft ") + f"{number} · {title}")
        p.wait_for_function(
            'n=>document.getElementById("name").textContent===n', arg=title
        )
        assert p.input_value("#refList") == str(number - 1)
        assert not json.loads(p.text_content("#state"))["level"].get("partial")
    p.click("#ref")
    p.select_option("#refList", "65")
    assert "36:34.75" in p.inner_text("#timecode")
    p.click("#playRef")
    p.wait_for_function('document.getElementById("name").textContent==="Sty"')
    assert p.inner_text("#moves") == "0"
    p.click("#close")
    p.click("#edit")
    p.get_by_role("button", name="Fence", exact=True).click()
    p.get_by_role("button", name="Ladder", exact=True).click()
    assert p.is_visible("#rise")
    if url.startswith("file:"):
        assert p.evaluate(
            """() => window.catalogue.levels.slice(0,86).every((level,i)=>{
           const state=JSON.parse(window.kernel(JSON.stringify({level})))
           return !state.platforms.some(k=>k.sunk) && level.order===i+1 && state.status==='playing' &&
             state.sausages.length===level.sausages.length
        })"""
        )
    assert not errors, errors
    b.close()
    print("Browser checks passed")
