"""Paints Clawd with Qt: Windows, macOS, and Linux desktops without layer shell (GNOME, X11)."""
import html, os, sys, time
if sys.platform.startswith("linux"): os.environ.setdefault("QT_QPA_PLATFORM", "xcb")  # only there may a window place itself
from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QPainter
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QRadioButton,
                               QScrollArea, QVBoxLayout, QWidget)
import core

STYLE = """
#card { background: #211F1E; border: 2px solid #D97757; border-radius: 14px; }
#card QLabel { color: #F5F0EB; background: transparent; border: none; }
#card QLabel#session { color: #F0A184; font-size: 12px; } #card QLabel#question { font-weight: bold; font-size: 16px; }
#card QLabel#option { font-weight: bold; font-size: 14px; } #card QLabel#about { color: #B9B2AC; font-size: 13px; }
#card QLabel#preview { font-family: monospace; font-size: 12px; background: #151413; padding: 6px; }
#card QFrame#row { background: #2F2C2A; border: none; border-radius: 9px; } #card QFrame#row:hover { background: #3B3633; }
#card QFrame#row[on="true"] { background: #573528; }
#card QLineEdit { background: #181716; color: #F5F0EB; border: 1px solid #5A514B; border-radius: 9px; padding: 8px; font-size: 14px; }
#card QLineEdit:focus { border-color: #D97757; }
#card QRadioButton::indicator, #card QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #8A827C; background: #181716; border-radius: 8px; }
#card QCheckBox::indicator { border-radius: 4px; }
#card QRadioButton::indicator:checked, #card QCheckBox::indicator:checked { background: #D97757; border-color: #F5F0EB; }
#card QPushButton { background: #3B3633; color: #F5F0EB; border: none; border-radius: 9px; padding: 4px 10px; }
#card QPushButton#send { background: #D97757; color: white; font-weight: bold; font-size: 14px; padding: 10px; }
#card QPushButton#send:disabled { background: #3B3633; color: #8A827C; }
#card QScrollArea, #card QWidget#body { background: transparent; border: none; }
"""


def on_top(w, mouse=True, keyboard=False):
    """a bare window above the others that does not take the keyboard when it appears"""
    f = Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.NoDropShadowWindowHint
    if not mouse: f |= Qt.WindowTransparentForInput
    if not keyboard: f |= Qt.WindowDoesNotAcceptFocus
    if sys.platform.startswith("linux") and not keyboard: f |= Qt.X11BypassWindowManagerHint
    w.setWindowFlags(f); w.setAttribute(Qt.WA_TranslucentBackground); w.setAttribute(Qt.WA_ShowWithoutActivating)
    if sys.platform == "darwin": w.setAttribute(Qt.WA_MacAlwaysShowToolWindow)


def every_space(w):
    """macOS: stay on every desktop and beside fullscreen apps, as the other systems do by themselves"""
    if sys.platform != "darwin" or QApplication.platformName() != "cocoa" or getattr(w, "everywhere", False): return
    import ctypes, ctypes.util
    o = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc")); o.sel_registerName.restype = ctypes.c_void_p
    def say(to, name, *a, types=(), back=ctypes.c_void_p):
        f = ctypes.CFUNCTYPE(back, ctypes.c_void_p, ctypes.c_void_p, *types)(("objc_msgSend", o))
        return f(to, o.sel_registerName(name.encode()), *a)
    win = say(int(w.winId()), "window")
    if win:
        say(win, "setCollectionBehavior:", 1 | 16 | 256, types=(ctypes.c_ulong,), back=None)  # all spaces, stationary, beside fullscreen
        say(win, "setLevel:", 25, types=(ctypes.c_long,), back=None)
        w.everywhere = True


def label(text, name):
    l = QLabel(text); l.setObjectName(name); l.setTextFormat(Qt.PlainText); l.setWordWrap(True); return l


class Row(QFrame):
    """one possible answer; a click anywhere on it picks it"""

    def __init__(self, option, many):
        super().__init__(); self.setObjectName("row"); self.answer = option["label"]
        self.box = QCheckBox() if many else QRadioButton(); self.box.toggled.connect(self.look)
        h = QHBoxLayout(self); h.setContentsMargins(10, 8, 10, 8); h.addWidget(self.box); v = QVBoxLayout(); v.setSpacing(2); h.addLayout(v, 1)
        v.addWidget(label(option["label"], "option"))
        for k, n in (("description", "about"), ("preview", "preview")):
            if option.get(k): v.addWidget(label(option[k], n))

    def look(self, on): self.setProperty("on", on); self.style().unpolish(self); self.style().polish(self)
    def mousePressEvent(self, e): self.box.click()


class Question(QWidget):
    WIDTH = 460

    def __init__(self, pet, ask):
        super().__init__(); self.pet, self.parts = pet, []; on_top(self, keyboard=True); self.setFixedWidth(self.WIDTH)
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); card = QFrame(); card.setObjectName("card"); outer.addWidget(card)
        self.setStyleSheet(STYLE); v = QVBoxLayout(card); v.setContentsMargins(16, 14, 16, 16); v.setSpacing(10)
        top = QHBoxLayout(); top.addWidget(label(pet.s.name(), "session"), 1); x = QPushButton("✕"); x.setToolTip("Close this and answer in the terminal")
        x.clicked.connect(pet.dismiss); top.addWidget(x); v.addLayout(top)
        self.body = QWidget(); self.body.setObjectName("body"); b = QVBoxLayout(self.body); b.setContentsMargins(0, 0, 0, 0); b.setSpacing(8)
        for q in ask["questions"]: self.add(b, q)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True); self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); self.scroll.setWidget(self.body); v.addWidget(self.scroll)
        self.send = QPushButton("Send answer" if len(self.parts) == 1 else "Send answers"); self.send.setObjectName("send"); self.send.setEnabled(False)
        self.send.clicked.connect(self.answer); v.addWidget(self.send)

    def add(self, into, q):
        many = bool(q.get("multiSelect")); into.addWidget(label(q["question"] + ("  (pick any)" if many else ""), "question"))
        rows, group, own = [], QButtonGroup(self), QLineEdit(); group.setExclusive(not many); own.setPlaceholderText("Or type your own answer…")
        def picked(on):
            if on and not many and own.text(): own.clear()
            self.check()
        def typed(t):
            if t.strip() and not many:
                group.setExclusive(False)
                for r in rows: r.box.setChecked(False)
                group.setExclusive(True)
            self.check()
        for o in q.get("options", []):
            r = Row(o, many); group.addButton(r.box); r.box.toggled.connect(picked); rows.append(r); into.addWidget(r)
        own.textChanged.connect(typed); own.returnPressed.connect(self.answer); into.addWidget(own); self.parts.append((q["question"], rows, own))

    def answers(self):
        out = {}
        for q, rows, own in self.parts:
            a = [r.answer for r in rows if r.box.isChecked()] + [t for t in [own.text().strip()] if t]
            if a: out[q] = ", ".join(a)
        return out

    def ready(self): return len(self.answers()) == len({q for q, _, _ in self.parts})
    def check(self): self.send.setEnabled(self.ready())

    def answer(self):
        if self.ready(): self.pet.send(self.answers())

    def place(self):
        inside = self.body.layout().totalHeightForWidth(self.WIDTH - 36) if self.body.layout().hasHeightForWidth() else self.body.sizeHint().height()
        self.scroll.setFixedHeight(min(inside + 2, int(self.pet.screen[3] * .6))); self.adjustSize()
        self.move(*self.pet.window_at(self.width(), self.height()))


class Body(QWidget):
    def __init__(self, pet): super().__init__(); self.pet = pet; on_top(self); self.setFixedSize(core.W, core.H); self.setCursor(Qt.OpenHandCursor)

    def paintEvent(self, _):
        p, s = QPainter(self), self.pet.s
        core.draw(lambda x, y, w, h, c: p.fillRect(QRectF(x, y, w, h), QColor.fromRgbF(*c)), s.state(), time.time(), bool(self.pet.drag), self.pet.left, s.is_cloud); p.end()

    def enterEvent(self, _): self.pet.over(True)
    def leaveEvent(self, _): self.pet.over(False)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.pet.grab(where(e.globalPosition()))
        elif e.button() == Qt.RightButton and self.pet.s.is_cloud: QDesktopServices.openUrl(QUrl(core.CLOUD_PAGE))

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton: self.pet.let_go(where(e.globalPosition()))

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton: self.pet.home()


def where(p): return (p.x(), p.y())


class Pet(core.Pet):
    def __init__(self, session):
        super().__init__(session); self.body, self.q = Body(self), None
        self.bub = QWidget(); on_top(self.bub, mouse=False); self.bub.setStyleSheet(STYLE); self.bub.setFixedWidth(340)
        v = QVBoxLayout(self.bub); v.setContentsMargins(0, 0, 0, 0); card = QFrame(); card.setObjectName("card"); v.addWidget(card)
        self.text = QLabel(); self.text.setWordWrap(True); self.text.setTextFormat(Qt.RichText); c = QVBoxLayout(card); c.setContentsMargins(14, 11, 14, 11); c.addWidget(self.text)

    def screens(self): return [(g.x(), g.y(), g.width(), g.height()) for s in QApplication.screens() for g in [s.geometry()]]

    def put(self, screen, x, y):
        if self.body.pos() != QPoint(x, y): self.body.move(x, y)
        if self.q: self.q.place()
        if not self.body.isVisible(): self.body.show(); every_space(self.body)
        self.body.update()

    def bubble(self, on):
        if not on or not self.screen: return self.bub.hide()
        esc = html.escape; title, s, detail, more, foot = self.s.info()
        self.text.setText("<br>".join([f'<span style="font-size:15px"><b>{esc(title)}</b></span>', f'<span style="color:{core.tone(s)}"><b>● {core.LABEL[s]}</b></span>&nbsp; {esc(detail)}']
                          + [f"<b>{h}</b> {esc(t)}" for h, t in more] + [f'<span style="color:#B9B2AC">{esc(foot)}</span>']))
        h = self.text.heightForWidth(340 - 32) + 28; self.bub.setFixedHeight(h); self.bub.move(*self.bubble_at(340, h))
        if not self.bub.isVisible(): self.bub.show(); every_space(self.bub)

    def pop_up(self, ask): self.q = Question(self, ask); self.q.place(); self.q.show(); self.q.place(); every_space(self.q)
    def pop_down(self): self.q.hide(); self.q.deleteLater(); self.q = None
    def close(self): self.bub.deleteLater(); self.body.deleteLater()


def no_dock_icon():
    if sys.platform != "darwin" or QApplication.platformName() != "cocoa": return
    import ctypes, ctypes.util
    o = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
    o.objc_getClass.restype = o.sel_registerName.restype = ctypes.c_void_p
    a = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", o))(o.objc_getClass(b"NSApplication"), o.sel_registerName(b"sharedApplication"))
    ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(("objc_msgSend", o))(a, o.sel_registerName(b"setActivationPolicy:"), 1)


def run(version):
    app = QApplication(sys.argv[:1]); app.setQuitOnLastWindowClosed(False); no_dock_icon()
    crowd = core.Crowd(Pet, version)
    def tick():
        wait = crowd.tick(where(QCursor.pos()))
        if wait is None: app.quit()
        else: QTimer.singleShot(wait, tick)
    QTimer.singleShot(0, tick); app.exec()
