"""Paints Clawd on Linux desktops with layer shell (Hyprland, Sway, KDE Plasma, niri...): above everything, fullscreen included."""
import ctypes, json, os, socket
ctypes.CDLL("libgtk4-layer-shell.so.0", mode=ctypes.RTLD_GLOBAL)  # has to be loaded before GTK
import cairo, gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gtk4LayerShell", "1.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo, Gtk4LayerShell as LS
import math, time
import core

CSS = """
window { background: transparent; box-shadow: none; }
.clawd { background: rgba(33,31,30,.98); color: #F5F0EB; border: 2px solid #D97757; border-radius: 14px; padding: 14px; }
.clawd .session { color: #F0A184; font-size: 12px; }
.clawd .question { font-weight: bold; font-size: 16px; margin-top: 4px; }
.clawd .option { font-weight: bold; } .clawd .about { color: #B9B2AC; font-size: 13px; }
.clawd .preview { font-family: monospace; font-size: 12px; background: #151413; padding: 6px; }
.clawd .row { padding: 8px 10px; border-radius: 9px; background: #2F2C2A; }
.clawd .row:hover { background: #3B3633; } .clawd .row:checked { background: #573528; }
.clawd check, .clawd radio { margin-right: 8px; } .clawd check:checked, .clawd radio:checked { background: #D97757; color: #fff; }
.clawd entry { background: #181716; color: #F5F0EB; border: 1px solid #5A514B; border-radius: 9px; padding: 8px; }
.clawd entry:focus-within { border-color: #D97757; }
.clawd button { background: #3B3633; color: #F5F0EB; border: none; box-shadow: none; text-shadow: none; border-radius: 9px; }
.clawd button.x { padding: 0 8px; min-height: 24px; } .clawd button.send { background: #D97757; color: #fff; font-weight: bold; padding: 8px; }
.clawd button.send:disabled { background: #3B3633; color: #8A827C; }
"""


def mouse():
    """where the mouse is, which only Hyprland tells"""
    if "HYPRLAND_INSTANCE_SIGNATURE" not in os.environ: return None
    s = socket.socket(socket.AF_UNIX); s.settimeout(.3)
    try:
        s.connect(f"{os.environ['XDG_RUNTIME_DIR']}/hypr/{os.environ['HYPRLAND_INSTANCE_SIGNATURE']}/.socket.sock"); s.sendall(b"cursorpos")
        x, y = s.recv(100).decode().split(","); return float(x), float(y)
    except (OSError, KeyError, ValueError): return None
    finally: s.close()


def monitors(): return {(g.x, g.y, g.width, g.height): m for m in Gdk.Display.get_default().get_monitors() for g in [m.get_geometry()]}


def surface(app, name, keyboard=LS.KeyboardMode.NONE):
    win = Gtk.Window(application=app, decorated=False, resizable=False)
    LS.init_for_window(win); LS.set_layer(win, LS.Layer.OVERLAY); LS.set_namespace(win, name)
    LS.set_exclusive_zone(win, -1); LS.set_keyboard_mode(win, keyboard)
    LS.set_anchor(win, LS.Edge.LEFT, True); LS.set_anchor(win, LS.Edge.TOP, True)
    return win


def move(win, screen, x, y):
    m = monitors().get(screen)
    if m and getattr(win, "on", None) != screen: win.on = screen; LS.set_monitor(win, m)
    LS.set_margin(win, LS.Edge.LEFT, x - screen[0]); LS.set_margin(win, LS.Edge.TOP, y - screen[1])


def paint(c, *a, **k):
    c.set_antialias(cairo.ANTIALIAS_NONE)
    def rect(x, y, w, h, col): c.set_source_rgb(*col); c.rectangle(x, y, w, h); c.fill()
    core.draw(rect, *a, **k)


class Question:
    WIDTH = 460

    def __init__(self, pet, ask):
        self.pet, self.parts = pet, []
        self.win = surface(pet.app, "clawd-question", LS.KeyboardMode.ON_DEMAND)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); box.add_css_class("clawd")
        top = Gtk.Box(spacing=8); top.append(self.label(pet.s.name(), "session", True))
        x = Gtk.Button(label="✕", tooltip_text="Close this and answer in the terminal"); x.add_css_class("x")
        x.connect("clicked", lambda *_: pet.dismiss()); top.append(x); box.append(top)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for q in ask["questions"]: self.add(body, q)
        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, child=body)
        box.append(self.scroll)
        self.send = Gtk.Button(label="Send answer" if len(self.parts) == 1 else "Send answers", sensitive=False)
        self.send.add_css_class("send"); self.send.connect("clicked", lambda *_: self.answer()); box.append(self.send)
        box.set_size_request(self.WIDTH, -1); self.win.set_child(box)

    def label(self, text, css, grow=False):
        l = Gtk.Label(label=text, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, max_width_chars=46, hexpand=grow)
        l.add_css_class(css); return l

    def add(self, body, q):
        many, buttons = bool(q.get("multiSelect")), []
        body.append(self.label(q["question"] + ("  (pick any)" if many else ""), "question"))
        own = Gtk.Entry(placeholder_text="Or type your own answer…")
        for o in q.get("options", []):
            t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); t.append(self.label(o["label"], "option"))
            if o.get("description"): t.append(self.label(o["description"], "about"))
            if o.get("preview"): t.append(self.label(o["preview"], "preview"))
            b = Gtk.CheckButton(child=t); b.add_css_class("row")
            if buttons and not many: b.set_group(buttons[0])
            b.answer = o["label"]; buttons.append(b); body.append(b)
            def picked(b, *_):
                if b.get_active() and not many and own.get_text(): own.set_text("")
                self.check()
            b.connect("toggled", picked)
        def typed(*_):
            if own.get_text().strip() and not many:
                for b in buttons: b.set_active(False)
            self.check()
        own.connect("changed", typed); own.connect("activate", lambda *_: self.answer()); body.append(own)
        self.parts.append((q["question"], buttons, own))

    def answers(self):
        out = {}
        for q, buttons, own in self.parts:
            a = [b.answer for b in buttons if b.get_active()] + [t for t in [own.get_text().strip()] if t]
            if a: out[q] = ", ".join(a)
        return out

    def ready(self): return len(self.answers()) == len({q for q, _, _ in self.parts})
    def check(self): self.send.set_sensitive(self.ready())

    def answer(self):
        if self.ready(): self.pet.send(self.answers())

    def place(self):
        g = self.pet.screen; self.scroll.set_max_content_height(int(g[3] * .6))
        h = self.win.get_child().measure(Gtk.Orientation.VERTICAL, self.WIDTH)[1]; move(self.win, g, *self.pet.window_at(self.WIDTH, h))


class Pet(core.Pet):
    def __init__(self, app, session):
        super().__init__(session); self.app, self.q = app, None
        self.win = surface(app, "clawd"); self.area = Gtk.DrawingArea(content_width=core.W, content_height=core.H); self.win.set_child(self.area)
        self.area.set_draw_func(lambda a, c, w, h: paint(c, self.s.state(), time.time(), bool(self.drag), self.left, self.s.is_cloud))
        m = Gtk.EventControllerMotion(); m.connect("enter", lambda *_: self.over(True)); m.connect("leave", lambda *_: self.over(False)); self.area.add_controller(m)
        # the window moves along under the mouse, so without Hyprland the way is added up from what is left of it
        g = Gtk.GestureDrag(); g.connect("drag-begin", lambda g, x, y: self.start(x, y)); g.connect("drag-update", self.pull)
        g.connect("drag-end", lambda *_: self.let_go(self.at())); self.area.add_controller(g)
        c = Gtk.GestureClick(); c.connect("pressed", lambda g, n, *_: self.home() if n == 2 else None); self.area.add_controller(c)
        if session.is_cloud:
            r = Gtk.GestureClick(button=3); r.connect("pressed", lambda *_: Gtk.UriLauncher.new(core.CLOUD_PAGE).launch(None, None, None)); self.area.add_controller(r)
        self.area.set_cursor(Gdk.Cursor.new_from_name("grab"))
        self.win.connect("map", lambda w: w.get_surface().set_input_region(cairo.Region(cairo.RectangleInt(*core.BODY))))
        self.bub = surface(app, "clawd-bubble"); self.barea = Gtk.DrawingArea(content_width=340, content_height=80); self.bub.set_child(self.barea)
        self.barea.set_draw_func(self.draw_bubble); self.bub.connect("map", lambda w: w.get_surface().set_input_region(cairo.Region()))
        self.pulled = None

    def screens(self): return list(monitors())

    def at(self): return mouse() or self.pulled

    def start(self, x, y): self.pulled = (self.x - core.W / 2 + x, self.y - 21 * core.PX + y); self.grab(self.at())

    def pull(self, g, dx, dy):
        if not mouse(): self.pulled = (self.pulled[0] + dx, self.pulled[1] + dy); self.step(self.pulled, 0)

    def put(self, screen, x, y):
        move(self.win, screen, x, y)
        if self.q: self.q.place()
        if not self.win.get_mapped(): self.win.present()
        self.area.queue_draw()

    def layout(self):
        esc = GLib.markup_escape_text; title, s, detail, more, foot = self.s.info()
        out = [f'<span size="large"><b>{esc(title)}</b></span>', f'<span foreground="{core.tone(s)}"><b>● {core.LABEL[s]}</b></span>  {esc(detail)}']
        out += [f"<b>{h}</b> {esc(t)}" for h, t in more] + [f'<span foreground="#B9B2AC">{esc(foot)}</span>']
        l = self.barea.create_pango_layout(""); l.set_markup("\n".join(out), -1); l.set_width(312 * Pango.SCALE)
        l.set_wrap(Pango.WrapMode.WORD_CHAR); l.set_spacing(3 * Pango.SCALE); return l

    def draw_bubble(self, a, c, w, h):
        c.new_sub_path()
        for cx, cy, q in ((w - 13, 13, -.5), (w - 13, h - 13, 0), (13, h - 13, .5), (13, 13, 1)): c.arc(cx, cy, 12, q * math.pi, (q + .5) * math.pi)
        c.close_path(); c.set_source_rgba(.13, .12, .12, .97); c.fill_preserve(); c.set_source_rgb(*core.ORANGE); c.set_line_width(2); c.stroke()
        c.set_source_rgb(.96, .94, .92); c.move_to(14, 11); PangoCairo.show_layout(c, self.layout())

    def bubble(self, on):
        if not on or not self.screen: return self.bub.set_visible(False)
        h = self.layout().get_pixel_size()[1] + 24
        if self.barea.get_content_height() != h: self.barea.set_content_height(h); self.bub.set_default_size(340, h)
        move(self.bub, self.screen, *self.bubble_at(340, h)); self.barea.queue_draw(); self.bub.present()

    def pop_up(self, ask): self.q = Question(self, ask); self.q.place(); self.q.win.present()
    def pop_down(self): self.q.win.destroy(); self.q = None
    def close(self): self.bub.destroy(); self.win.destroy()


def run(version):
    app = Gtk.Application(application_id=None); app.crowd = core.Crowd(lambda s: Pet(app, s), version)
    def tick():
        wait = app.crowd.tick(mouse() or next((p.pulled for p in app.crowd.pets.values() if p.drag), None))
        if wait is None: app.quit()
        else: GLib.timeout_add(wait, tick)
        return False
    def start(_):
        css = Gtk.CssProvider(); css.load_from_data(CSS.encode(), -1); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 900)
        app.hold(); tick()
    app.connect("activate", start); app.run([])
