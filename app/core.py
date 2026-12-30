"""What both painters share: how Clawd looks, which sessions there are, what they are doing, and where he stands."""
import glob, json, math, os, time

# ── things you may want to change ──
PX = 4              # size of one of Clawd's pixels: 3 smaller, 5 bigger
EDGE = 14           # how far from the bottom right corner he stands
SLEEP_AFTER = 300   # seconds of nothing before he falls asleep
CLOUD_STAYS = 1800  # seconds a cloud session stays on screen after its work is finished

OWN = os.path.join(os.path.expanduser("~"), ".clawd-buddy")
RUN = os.path.join(os.environ["XDG_RUNTIME_DIR"], "clawd-buddy") if os.environ.get("XDG_RUNTIME_DIR") else os.path.join(OWN, "run")
CLOUD_PAGE = "https://claude.ai/code"
W, H = 28 * PX, 23 * PX
ORANGE, SHADE, BLACK = (217/255, 119/255, 87/255), (190/255, 98/255, 68/255), (.09, .08, .08)
LABEL = {"idle": "Ready", "thinking": "Thinking", "reading": "Reading", "writing": "Writing", "web": "Looking on the web",
         "working": "Working", "question": "Has a question for you", "permission": "Needs your permission", "done": "Done!",
         "oops": "Oops, that failed", "error": "Stopped with an error", "compacting": "Tidying its memory", "sleep": "Asleep"}
BUSY = {"thinking", "reading", "writing", "web", "working", "oops", "compacting"}
BODY_X, BODY_Y = 7, 11  # top left of his body, in his own pixels
BODY = ((BODY_X - 2) * PX, (BODY_Y - 1) * PX, 18 * PX, 11 * PX)  # the part of the picture that takes the mouse
GONE = 45  # a session that has said nothing for this many seconds is closed


def star(n=13, rays=8):
    """the star on his laptop: for each dot of an n x n picture, how much of it the star covers (0 to 1). More rays blur at this size"""
    def inside(x, y):
        for i in range(rays):
            t = 2 * math.pi * i / rays; along, off = x * math.cos(t) + y * math.sin(t), abs(y * math.cos(t) - x * math.sin(t))
            if 0 <= along <= 1 and off <= .115: return True
        return math.hypot(x, y) < .24
    k, m = range(6), n / 2
    return [[min(1, sum(inside((q + (i + .5) / 6 - m) / m, (r + (j + .5) / 6 - m) / m) for i in k for j in k) / 28) for q in range(n)] for r in range(n)]


STAR = star()


def draw(rect, s, t, walking=False, left=False, cloud=False):
    """Clawd in state `s` at time `t`; `rect(x, y, w, h, colour)` paints one rectangle, in screen pixels"""
    def px(x, y, w=1, h=1, col=ORANGE):
        rect(x * PX, y * PX, w * PX, h * PX, col)
    beat = int(t * 8)
    up = 0
    if s == "done":
        up = [0, 1, 2, 1][beat % 4] if t % 2.4 < 1.0 else 0
    elif s in ("question", "permission"):
        up = [0, 1][beat % 2] if t % 1.6 < .5 else 0
    elif walking:
        up = beat % 2
    squash = 2 if s == "compacting" and beat % 4 < 2 else 1 if s == "sleep" and t % 3 < 1.5 else 0
    x, y, h = BODY_X, BODY_Y - up + squash, 8 - squash
    if s == "error":
        x += [0, 1, 0, -1][beat % 4] if t % 3 < .5 else 0
    if cloud:  # a cloud session stands on its cloud
        for k, g in ((BLACK, .4), ((.93, .96, 1), 0)):
            for cx, cy, cw, ch in ((3, 20, 22, 1.5), (5, 19, 18, 3.25), (7, 18, 4, 2), (14, 17.5, 6, 2)): px(cx - g, cy - g, cw + 2 * g, ch + 2 * g, k)
    # legs, two and two
    for i, lx in enumerate((1, 3, 10, 12)):
        lift = 1 if walking and (i + beat) % 2 else 0
        if s != "sleep":
            px(x + lx, y + h, 1, 2 - lift)
    px(x, y, 14, h)
    # arms
    a = [(3, 3), (3, 3)]
    if s in ("working", "writing"):
        a = []
    elif s == "done":
        a = [(1, 1)] * 2
    elif s in ("question", "permission"):
        a = [(4, 4), (1, 0)]
    elif s in ("sleep", "error"):
        a = [(5 - squash, 5 - squash)] * 2
    for side, (y0, _) in zip((-2, 14), a):
        px(x + side, y + y0, 2, 2)
    # face
    look = -1 if left else 1
    eyes, ey = (3, 10), y + 2
    blink = t % 4.2 < .13
    def each(f):
        for e in eyes: f(x + e)
    if s in ("idle", "question", "permission", "thinking", "reading", "web") and blink:
        each(lambda e: px(e, ey + 1, 1, 1, BLACK))
    elif s == "thinking":
        d = 1 if t % 3 < 1.5 else -1
        each(lambda e: px(e + d, ey - 1, 1, 2, BLACK))
        px(x + 6, y + 5, 2, 1, BLACK)
    elif s in ("reading", "web"):
        d = [-1, 0, 1, 2, 1, 0][int(t * 4) % 6]
        each(lambda e: px(e + min(d, 1), ey + 1, 1, 2, BLACK))
    elif s in ("working", "writing"):  # brows down, busy
        for e, dx in ((x + 3, 1), (x + 10, -1)):
            px(e, ey - .75, 1, 2, BLACK); px(e - (dx > 0), ey - 1.75, 2, 1, SHADE)
    elif s in ("question", "permission"):  # wide open
        each(lambda e: px(e, ey - 1, 2, 3, BLACK)); each(lambda e: px(e + 1, ey - 1, 1, 1, (1, 1, 1)))
        px(x + 6, y + 5, 2, 2, BLACK)
    elif s == "done":  # ^ ^ and a smile
        for e in (x + 2, x + 9):
            px(e, ey + 1, 1, 1, BLACK); px(e + 1, ey, 1, 1, BLACK); px(e + 2, ey + 1, 1, 1, BLACK)
        px(x + 5, y + 4, 1, 1, BLACK); px(x + 6, y + 5, 2, 1, BLACK); px(x + 8, y + 4, 1, 1, BLACK)
    elif s in ("error", "oops"):  # x x, or > < for a small slip
        for e, r in ((x + 2, 0), (x + 9, 1)):
            if s == "error":
                for dx, dy in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)): px(e + dx, ey - 1 + dy, 1, 1, BLACK)
            else:
                for dx, dy in (((2, 0), (0, 1), (2, 2)) if r else ((0, 0), (2, 1), (0, 2))): px(e + dx, ey - 1 + dy, 1, 1, BLACK)
                px(e + 1, ey - 1, 1, 1, BLACK); px(e + 1, ey + 1, 1, 1, BLACK)
        px(x + 6, y + 5, 2, 1, BLACK)
    elif s in ("sleep", "compacting"):
        for e in (x + 2, x + 9): px(e, ey + 1, 3, 1, BLACK)
    else:
        d = look if walking else 0
        each(lambda e: px(e + d, ey, 1, 2, BLACK))
    # what floats around him; every mark is outlined so it shows on light and on dark windows
    def mark(rows, mx, my, col):
        for grow, k in ((1, BLACK), (0, col)):
            for r, row in enumerate(rows):
                for q, ch in enumerate(row):
                    if ch == "#":
                        u = PX * .75; g = grow * u * .55
                        rect(mx * PX + q * u - g, my * PX + r * u - g, u + 2 * g, u + 2 * g, k)
    Q, E, Z = ["###", "..#", ".##", ".#.", "...", ".#."], ["##", "##", "##", "##", "..", "##"], ["###", ".#.", "###"]
    white, gold = (1, 1, 1), (1, .8, .3)
    if s == "thinking":
        for i in range(1 + int(t * 2.5) % 3): mark(["##", "##"], 17 + i * 3, 7 - i * 2, white)
    elif s == "question":
        mark(Q, 17, 3 - up, gold)
    elif s == "permission":
        mark(E, 17, 3 - up, gold)
    elif s == "error":
        mark(E, 17, 4, (1, .35, .3))
    elif s == "oops":
        mark([".#", "##", "##"], 21.5, 9 + (t * 3) % 2, (.45, .75, 1))
    elif s == "sleep":
        for i in range(1 + int(t * .9) % 3): mark(Z, 17 + i * 3, 9 - i * 3, white)
    elif s == "done":
        for i, (mx, my) in enumerate(((4, 6), (13, 2.5), (22, 6))):
            if (int(t * 4) + i) % 3: mark([".#.", "###", ".#."], mx, my, gold)
    elif s == "reading":  # a page in front of him
        px(x + 4, y + 6, 6, 3, (.97, .96, .93)); px(x + 5, y + 7, 4, 1, (.6, .6, .62))
    elif s == "web":  # a magnifying glass
        mark([".##.", "#..#", "#..#", ".##.", "...#"], 20.5, 6 + (beat // 4) % 2, (.6, .85, 1))
    if s in ("working", "writing"):  # his laptop, seen from behind, and his hands going at the keys
        metal, dark = (.80, .81, .84), (.55, .56, .60)
        for g, k in ((.4, BLACK), (0, metal)): px(x + 3 - g, y + 4.5 - g, 8 + 2 * g, 4 + 2 * g, k)
        for g, k in ((.4, BLACK), (0, dark)): px(x + 1 - g, y + 8.5 - g, 12 + 2 * g, 1 + 2 * g, k)
        for r, row in enumerate(STAR):  # one screen pixel to a dot at the usual size
            for q, part in enumerate(row):
                if part: px(x + 7 + (q - 6.5) * .25, y + 4.75 + r * .25, .25, .25, tuple(m + (o - m) * part for m, o in zip(metal, ORANGE)))
        for hx, down in ((x + .5, beat % 2), (x + 11.5, 1 - beat % 2)): px(hx - .3, y + 6.2 + down * .75, 2.6, 2.1, SHADE); px(hx, y + 6.5 + down * .75, 2, 1.5)
        if s == "writing":  # lines of text coming out
            for i, w in enumerate((5, 3, 4)):
                if (beat // 3) % 4 > i: mark(["#" * w], 17.5, 9 - i * 2.4, white)
        else:  # sparks
            if beat % 3: mark(["#"], 4 + beat % 2, 9, gold)
            if beat % 4: mark(["#"], 23 - beat % 2, 8, gold)


def path(sid, end): return os.path.join(RUN, f"{sid}.{end}")


def read(p):
    """the JSON in a file; None when it is missing or caught while being written"""
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


def write(p, data):
    with open(p + ".new", "w", encoding="utf-8") as f: json.dump(data, f)
    os.replace(p + ".new", p)


def drop(p):
    try: os.remove(p)
    except OSError: pass


def tail(p, n=200_000):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2); size = f.tell(); f.seek(max(0, size - n)); return f.read().decode("utf-8", "replace").splitlines()
    except OSError: return []


def tone(s): return "#FFCC4D" if s in ("question", "permission") else "#FF7A6B" if s in ("error", "oops") else "#8FE0A4" if s == "done" else "#F0A184"


class Session:
    """one open Claude Code on this computer, as the add-on describes it"""
    is_cloud = False

    def __init__(self, sid): self.id, self.d, self.title, self.seen, self.stopped = sid, {}, "", None, 0

    def refresh(self):
        """False once it is closed"""
        d = read(path(self.id, "json"))
        if d: self.d = d
        elif not os.path.exists(path(self.id, "json")): return False
        if time.time() - self.d.get("beat", 0) / 1000 > GONE: return False
        t = self.d.get("transcript") or ""
        try: now = os.stat(t).st_mtime_ns
        except OSError: return True
        if now != self.seen:
            self.seen, last, names = now, None, {}
            for line in tail(t):
                try:
                    if '"type":"custom-title"' in line or '"type":"ai-title"' in line:
                        j = json.loads(line); names[j.get("type")] = j.get("customTitle") or j.get("aiTitle")
                    elif '"type":"user"' in line or '"type":"assistant"' in line: last = line
                except ValueError: pass
            self.title = names.get("custom-title") or names.get("ai-title") or self.title
            # an interrupted question or permission tells the add-on nothing, but the conversation says so
            if last and '"[Request interrupted by user' in last: self.stopped = os.stat(t).st_mtime
        return True

    def state(self):
        s, since, now = self.d.get("state", "idle"), self.d.get("since", 0) / 1000, time.time()
        if (s in BUSY or s in ("question", "permission")) and self.stopped >= since: s, since = "idle", self.stopped
        if s == "oops" and now - since > 4: s = "thinking"
        if s in ("idle", "done", "error") and now - since > SLEEP_AFTER: s = "sleep"
        elif s == "done" and now - since > 60: s = "idle"
        return s

    def name(self): return self.title or "New session"

    def info(self):
        """(title, state, detail, [(heading, text)], last line) for the bubble"""
        s, d, more = self.state(), self.d, []
        if d.get("prompt"): more.append(("You asked:", d["prompt"]))
        if d.get("context") is not None:
            n = min(10, round(d["context"] / 10)); more.append(("Context:", f"{'▰' * n}{'▱' * (10 - n)} {d['context']:.0f}%"))
        folder = (d.get("cwd") or "").replace("\\", "/").rstrip("/").split("/")[-1]
        return self.name()[:60], s, d.get("detail", "") if s == d.get("state") else "", more, " · ".join(b for b in (pretty(d.get("model")), folder) if b)

    def question(self):
        a = read(path(self.id, "ask"))
        if a and self.stopped * 1000 >= float(a["token"]): drop(path(self.id, "ask")); return None
        return a

    def answer(self, token, answers): write(path(self.id, "answer"), {"token": token, "answers": answers})
    def dismiss(self): drop(path(self.id, "ask"))


def pretty(model):
    """claude-opus-5-6 -> Opus 5.6"""
    p = (model or "").split("[")[0].split("-")
    if p[0] != "claude" or len(p) < 3: return model or ""
    return p[1].capitalize() + " " + ".".join(x for x in p[2:] if x.isdigit() and len(x) < 3)


class Cloud:
    """a session on Anthropic's computers. The clawd-cloud mod lists them; the list says a name and running or idle, no more"""
    is_cloud = True

    def __init__(self, sid): self.id, self.row, self.since, self.seen = sid, {}, time.time(), False

    def update(self, row):
        if self.row and row.get("status") != self.row.get("status"): self.since = time.time()
        self.row = row; self.seen = self.seen or self.active()

    def active(self): return self.row.get("status") not in ("idle", "offline", "completed", "archived", None)
    def stays(self): return self.active() or (self.seen and time.time() - self.since < CLOUD_STAYS)
    def name(self): return self.row.get("name") or "Cloud session"

    def state(self):
        s, age = self.row.get("status"), time.time() - self.since
        if s == "requires_action": return "question"
        if self.active(): return "working"
        return "done" if age < 60 else "sleep" if age > SLEEP_AFTER else "idle"

    def info(self): return self.name()[:60], self.state(), "", [], "Cloud session · right-click to open claude.ai/code"
    def question(self): return None


def cloud_rows():
    """{id: row} from every open Claude Code that can see the cloud"""
    rows = {}
    for f in glob.glob(os.path.join(RUN, "*.cloud")):
        try: old = time.time() - os.stat(f).st_mtime
        except OSError: continue
        if old > 70: continue
        d = read(f)
        if d is None: return None
        rows.update({"cloud-" + r["ref"]: r for r in d.get("rows", []) if r.get("ref", "").isalnum()})
    return rows


class Pet:
    """Where one Clawd stands. A painter adds: screens() -> [(x, y, w, h)], put(screen, left, top), pop_up(ask), pop_down(), bubble(on), close()"""

    def __init__(self, session):
        self.s, self.x, self.y = session, 0, 0
        self.drag = None; self.left = self.hover = False; self.screen = None; self.asked = self.over_with = None
        p = read(path(session.id, "place")); self.placed = tuple(p) if p else None

    def grab(self, m): self.drag = (self.x - m[0], self.y - m[1], m); self.bubble(False)

    def let_go(self, m):
        d, self.drag = self.drag, None
        if not (m and d) or math.dist(m, d[2]) < 5: return
        self.placed = (m[0] + d[0], m[1] + d[1]); write(path(self.s.id, "place"), self.placed)

    def home(self): self.drag = self.placed = None; drop(path(self.s.id, "place"))

    def over(self, on): self.hover = on; self.bubble(on and not self.asked and not self.drag)

    def step(self, m, i):
        """one moment: (x, y) is where his feet are, on the whole desktop; `m` the mouse, `i` how many stand at home before him"""
        screens = self.screens()
        if not screens: return
        def away(g, x, y): return max(g[0] - x, x - g[0] - g[2] + 1, 0) + max(g[1] - y, y - g[1] - g[3] + 1, 0)
        if self.drag and m:
            x, y = m[0] + self.drag[0], m[1] + self.drag[1]
            if abs(x - self.x) > 1: self.left = x < self.x
        elif self.placed: x, y = self.placed
        else:  # home: bottom right of the screen the mouse is on, side by side when there are several
            g = min(screens, key=lambda g: away(g, *(m or (0, 0)))); x, y = g[0] + g[2] - EDGE - 9 * PX - i * 22 * PX, g[1] + g[3] - EDGE
        g = self.screen = min(screens, key=lambda g: away(g, x, y))
        self.x = min(max(x, g[0] + 9 * PX), g[0] + g[2] - 9 * PX); self.y = min(max(y, g[1] + H), g[1] + g[3] - 2)
        self.put(g, int(self.x - W / 2), int(self.y - 21 * PX))

    def check_question(self):
        ask = self.s.question()
        if self.asked and (not ask or ask["token"] != self.asked["token"]): self.settled()
        if ask and not self.asked and ask["token"] != self.over_with and self.screen:
            self.asked = ask; self.bubble(False); self.pop_up(ask)

    def settled(self):
        if self.asked: self.over_with, self.asked = self.asked["token"], None; self.pop_down()

    def send(self, answers): self.s.answer(self.asked["token"], answers); self.settled()
    def dismiss(self): self.s.dismiss(); self.settled()

    def bubble_at(self, w, h):
        g = self.screen; x = min(max(g[0] + 6, self.x - w / 2), g[0] + g[2] - w - 6); y = self.y - 13 * PX - h - 6
        return int(x), int(y if y >= g[1] + 6 else self.y + 8)

    def window_at(self, w, h):
        g = self.screen; x = min(max(g[0] + 8, self.x - w / 2), g[0] + g[2] - w - 8); y = self.y - 16 * PX - h - 8
        if y < g[1] + 8:  # no room above him: beside him instead
            y = min(max(g[1] + 8, self.y - h), g[1] + g[3] - h - 8); x = self.x - W / 2 - w - 4
            if x < g[0] + 8: x = min(self.x + W / 2 + 4, g[0] + g[2] - w - 8)
        return int(x), int(y)


class Crowd:
    """every Clawd there is; a painter calls tick(mouse) and waits as many milliseconds as it answers, until None"""

    def __init__(self, new_pet, version): self.new, self.version = new_pet, version; self.pets, self.clouds = {}, {}; self.rows = {}; self.looked = 0; self.empty = None

    def tick(self, m):
        now = time.time()
        if now - self.looked > .4:
            self.looked = now
            if os.path.exists(os.path.join(RUN, "quit")) or os.path.exists(os.path.join(OWN, "hidden")): return self.stop()
            with open(os.path.join(RUN, "app.alive"), "w", encoding="utf-8") as f: f.write(self.version)
            for f in glob.glob(os.path.join(RUN, "*.json")):
                sid = os.path.basename(f)[:-5]
                if sid not in self.pets:
                    s = Session(sid)
                    if s.refresh(): self.pets[sid] = self.new(s)
                    elif s.d and now - s.d.get("beat", 0) / 1000 > 86400:
                        for old in glob.glob(glob.escape(path(sid, "")) + "*"): drop(old)
            rows = cloud_rows()
            if rows is not None: self.rows = rows
            for sid, r in self.rows.items():
                c = self.clouds.setdefault(sid, Cloud(sid)); c.update(r)
                if c.stays() and sid not in self.pets: self.pets[sid] = self.new(c)
            for sid, p in list(self.pets.items()):
                if not (sid in self.rows and p.s.stays() if p.s.is_cloud else p.s.refresh()): self.leave(sid)
                else:
                    p.check_question()
                    if p.hover: p.over(True)
            self.empty = None if self.pets else self.empty or now
            if self.empty and now - self.empty > 60: return self.stop()
        i = 0
        for p in self.pets.values(): p.step(m, i); i += not (p.placed or p.drag)
        return 16 if any(p.drag for p in self.pets.values()) else 110

    def leave(self, sid): p = self.pets.pop(sid); p.settled(); p.close()

    def stop(self):
        for sid in list(self.pets): self.leave(sid)
        drop(os.path.join(RUN, "app.alive"))  # "quit" stays for whoever waits to take over
