"""Genera los íconos: logo redondeado en tamaños grandes, monograma "iP" en los chicos."""
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from indiepop import theme  # noqa: E402
from indiepop.qt import QtCore, QtGui  # noqa: E402

QRectF, Qt = QtCore.QRectF, QtCore.Qt
QGuiApplication, QImage, QPainter = QtGui.QGuiApplication, QtGui.QImage, QtGui.QPainter
QPainterPath, QPixmap = QtGui.QPainterPath, QtGui.QPixmap

app = QGuiApplication(sys.argv)
theme.load_fonts()
logo = QPixmap(theme.LOGO)
for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    margin = size * 0.04 if size >= 48 else 0
    rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)
    path = QPainterPath()
    path.addRoundedRect(rect, size * 0.21, size * 0.21)
    p.setClipPath(path)
    if size >= 48:
        p.drawPixmap(rect, logo, QRectF(logo.rect()))
    else:
        p.fillRect(rect, theme.color(theme.INK))
        p.setFont(theme.font(size * 0.68, 800))
        shift = max(1.0, size * 0.05)
        for dx, ink in ((shift, theme.BLUE), (-shift, theme.GREEN), (0, "#ffffff")):
            p.setPen(theme.color(ink))
            p.drawText(rect.translated(dx, -dx * 0.5 - size * 0.02), Qt.AlignCenter, "iP")
    p.end()
    out = ROOT / "data" / "icons" / f"{size}.png"
    assert image.save(str(out)), out
