#!/usr/bin/env python3
"""CLAWD ON THE DESKTOP. The add-on calls this; there is nothing to run by hand.
  main.py --launch            start him in the background, unless he is up already
  main.py --wait ID TOKEN     wait for the answer to a question and print it (exit 0), 3 when the question is gone, 4 to ask again
  main.py --check             say whether a painter works here"""
import json, os, subprocess, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

ME = os.path.abspath(__file__).replace("\\", "/")


def lock():
    """one Clawd app at a time; the lock goes with the process"""
    f = open(os.path.join(core.RUN, "lock"), "a+")
    try:
        if os.name == "nt": import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError: return None


def painter():
    if sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY"):
        try:
            import layer
            if layer.Gtk.init_check() and layer.LS.is_supported(): return layer
        except (ImportError, OSError, ValueError): pass
    import qt
    return qt


def wait(sid, token):
    end = time.time() + 570
    while time.time() < end:
        a = core.read(core.path(sid, "answer"))
        if a and a.get("token") == token: core.drop(core.path(sid, "answer")); print(json.dumps(a["answers"])); return 0
        if not os.path.exists(core.path(sid, "ask")): return 3
        time.sleep(.15)
    return 4


def main():
    os.makedirs(core.RUN, mode=0o700, exist_ok=True)
    if "--wait" in sys.argv: return wait(*sys.argv[2:4])
    if "--check" in sys.argv: print("ok:", painter().__name__); return 0
    if "--launch" in sys.argv:
        with open(os.path.join(core.RUN, "log"), "w") as log:
            how = {"creationflags": 0x00000008 | 0x00000200 | 0x08000000} if os.name == "nt" else {"start_new_session": True}
            subprocess.Popen([sys.executable, ME], stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True, **how)
        return 0
    held, tries = lock(), 0
    while not held and tries < 25 and os.path.exists(os.path.join(core.RUN, "quit")): time.sleep(.2); tries += 1; held = lock()  # the old version is leaving
    if not held: return 0
    core.drop(os.path.join(core.RUN, "quit"))
    with open(os.path.join(core.RUN, "app.alive"), "w", encoding="utf-8") as f: f.write(ME)
    painter().run(ME)
    return 0


if __name__ == "__main__": sys.exit(main())
