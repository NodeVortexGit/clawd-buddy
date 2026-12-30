"""Draws every face into docs/faces.png: python tests/faces.py"""
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "app"))
import core
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
app = QGuiApplication([]); names = list(core.LABEL) + ["cloud"]; cols, w, h = 5, core.W + 50, core.H + 34
img = QImage(cols * w, -(-len(names) // cols) * h, QImage.Format_RGB32); img.fill(QColor("#262423")); p = QPainter(img)
for i, n in enumerate(names):
    p.save(); p.translate(i % cols * w, i // cols * h); p.save(); p.translate(25, 0)
    core.draw(lambda x, y, a, b, c: p.fillRect(QRectF(x, y, a, b), QColor.fromRgbF(*c)), "working" if n == "cloud" else n, 10.62, cloud=n == "cloud"); p.restore()
    p.setPen(QColor("#F5F0EB")); p.drawText(QRectF(0, core.H, w, 24), 0x84, core.LABEL.get(n, "Cloud session")); p.restore()
p.end(); os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True); img.save(os.path.join(ROOT, "docs", "faces.png"))
