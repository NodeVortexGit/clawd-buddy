"""Runs the real Qt app logic with real windows in a throwaway home: python tests/test_app.py [folder for screenshots]"""
import json, os, subprocess, sys, tempfile, time
home = tempfile.mkdtemp()
os.environ.update(HOME=home, USERPROFILE=home); os.environ.pop("XDG_RUNTIME_DIR", None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MAIN = os.path.join(ROOT, "app", "main.py")
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(ROOT, "app"))
import core, qt
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
app = QApplication([]); os.makedirs(core.RUN); shots = sys.argv[1] if len(sys.argv) > 1 else None; bad = 0
crowd = core.Crowd(qt.Pet, "test"); mouse = [(5, 5)]


def ok(name, good):
    global bad; bad += not good; print(("ok   " if good else "FAIL ") + name, flush=True)


def go(seconds=.6):
    end = time.time() + seconds
    while time.time() < end: crowd.tick(mouse[0]); app.processEvents(); time.sleep(.02)


def shot(w, name):
    if shots: os.makedirs(shots, exist_ok=True); w.grab().save(os.path.join(shots, f"{sys.platform}-{name}.png"))


def note(sid, state, ago=0, **k): core.write(core.path(sid, "json"), dict(id=sid, state=state, since=(time.time() - ago) * 1000, beat=time.time() * 1000, cwd="C:\\work\\demo", model="claude-opus-5-6", context=42, prompt="Write <b>me</b> a poem", transcript="", **k))
def ask(token, *qs): core.write(core.path("a", "ask"), {"token": token, "questions": [dict(question=q, multiSelect=m, options=[{"label": l, "description": "About " + l} for l in "AB"]) for q, m in qs]})
def states(): return {k: p.s.state() for k, p in crowd.pets.items()}


print("platform", QApplication.platformName(), "screens", [s.geometry().getRect() for s in app.screens()])
note("a", "thinking", detail=""); go(); a = crowd.pets["a"]; g = a.screens()[0]; home_at = (g[0] + g[2] - core.EDGE - 9 * core.PX, g[1] + g[3] - core.EDGE)
ok("stands bottom right", (a.x, a.y) == home_at and a.body.isVisible()); shot(a.body, "clawd")
real = a.body.frameGeometry().topLeft(); ok(f"the system put him there {real.toTuple()}", abs(real.x() - (home_at[0] - core.W / 2)) < 3)
a.over(True); app.processEvents(); ok("bubble on hover", a.bub.isVisible()); t = a.text.text(); ok("bubble tells the facts, safely", all(x in t for x in ("Thinking", "42%", "Opus 5.6", "demo", "&lt;b&gt;me"))); shot(a.bub, "bubble"); a.over(False); ok("bubble goes", not a.bub.isVisible())

ask("1", ("one?", False), ("two?", True)); go(); q = a.q; ok("question window opens", q is not None and q.isVisible()); shot(q, "question")
one, two = q.parts; ok("nothing to send yet", not q.send.isEnabled())
QTest.mouseClick(one[1][0], Qt.LeftButton); QTest.mouseClick(one[1][1], Qt.LeftButton); ok("one answer at a time", [r.box.isChecked() for r in one[1]] == [False, True])
QTest.keyClicks(one[2], "my own"); ok("typing replaces the pick", not any(r.box.isChecked() for r in one[1])); ok("both need an answer", not q.send.isEnabled())
for r in two[1]: QTest.mouseClick(r, Qt.LeftButton)
two[2].insert("Ж more")
waiter = subprocess.Popen([sys.executable, MAIN, "--wait", "a", "1"], stdout=subprocess.PIPE, text=True); time.sleep(.6)
QTest.mouseClick(q.send, Qt.LeftButton); out = waiter.communicate(timeout=15)[0]
ok("Claude gets the answers", waiter.returncode == 0 and json.loads(out) == {"one?": "my own", "two?": "A, B, Ж more"}); ok("window closes", a.q is None)
core.drop(core.path("a", "ask")); ask("2", ("next?", False)); go(); ok("the next question opens", a.q is not None)
core.drop(core.path("a", "ask")); go(); ok("answered in the terminal: window closes", a.q is None)
ok("and the waiting ends", subprocess.run([sys.executable, MAIN, "--wait", "a", "2"], timeout=15).returncode == 3)

QTest.mousePress(a.body, Qt.LeftButton, Qt.NoModifier, QPoint(50, 60)); start = a.drag[2]; mouse[0] = (start[0] - 200, start[1] - 150); go(.2); a.let_go(mouse[0]); mouse[0] = (5, 5); go(.2)
ok("stays where he is dropped", abs(a.x - (home_at[0] - 200)) < 2 and abs(a.y - (home_at[1] - 150)) < 2); a.home(); go(.2); ok("goes home", (a.x, a.y) == home_at)

note("b", "done", ago=400); core.write(core.path("a", "cloud"), {"rows": [{"name": "Far", "ref": "c1", "type": "cloud", "status": "running"}, {"name": "Old", "ref": "c2", "type": "cloud", "status": "idle"}]}); go()
ok(f"others join: {states()}", states() == {"a": "thinking", "b": "sleep", "cloud-c1": "working"}); ok("side by side", len({p.x for p in crowd.pets.values()}) == 3); shot(crowd.pets["cloud-c1"].body, "cloud")
core.write(core.path("a", "cloud"), {"rows": [{"name": "Far", "ref": "c1", "type": "cloud", "status": "idle"}]}); go(); ok("cloud work finished", states()["cloud-c1"] == "done")
core.drop(core.path("b", "json")); go(); ok("a closed session leaves", "b" not in states())
crowd.stop(); app.processEvents()

run = lambda: subprocess.run([sys.executable, MAIN, "--launch"], timeout=20).returncode
alive = os.path.join(core.RUN, "app.alive"); note("a", "idle"); run(); time.sleep(4); run(); time.sleep(1)
ok("starts by itself in the background", os.path.exists(alive) and time.time() - os.stat(alive).st_mtime < 3); log = open(os.path.join(core.RUN, "log")).read(); print(log)
open(os.path.join(core.RUN, "quit"), "w").close(); time.sleep(2.5); ok("makes room for a newer version", not os.path.exists(alive))
sys.exit(bad > 0)
