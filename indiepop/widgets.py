"""Controles dibujados a medida: carátula, botones con íconos vectoriales, textos, lista y volumen."""
import math

from .qt import QtCore, QtGui, QtWidgets, Signal

from .theme import BLUE, GREEN, PALETTES, color, font

QPointF = QtCore.QPointF
QRectF = QtCore.QRectF
QSize = QtCore.QSize
Qt = QtCore.Qt
QTimer = QtCore.QTimer
QVariantAnimation = QtCore.QVariantAnimation
QFontMetrics = QtGui.QFontMetrics
QPainter = QtGui.QPainter
QPainterPath = QtGui.QPainterPath
QPen = QtGui.QPen
QPixmap = QtGui.QPixmap
QTextLayout = QtGui.QTextLayout
QTextOption = QtGui.QTextOption
QAbstractButton = QtWidgets.QAbstractButton
QSlider = QtWidgets.QSlider
QWidget = QtWidgets.QWidget


class Themed:
    """Todos los controles leen la misma paleta y escala."""
    pal = PALETTES["dark"]
    scale = 1.0

    def px(self, value):
        return value * Themed.scale


def painter_for(widget):
    painter = QPainter(widget)
    painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
    return painter


def draw_icon(p, name, rect, ink):
    """Íconos propios sobre una grilla de 24×24 (no dependen del tema de íconos del sistema)."""
    p.save()
    p.translate(rect.x(), rect.y())
    p.scale(rect.width() / 24.0, rect.height() / 24.0)
    pen = QPen(color(ink), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    path = QPainterPath()

    def poly(*points, close=False):
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        if close:
            path.closeSubpath()

    if name in ("play", "stop"):
        p.setPen(Qt.NoPen)
        p.setBrush(color(ink))
        if name == "play":
            poly((8, 5), (19.5, 12), (8, 19), close=True)
        else:
            path.addRoundedRect(QRectF(6.5, 6.5, 11, 11), 2, 2)
    elif name in ("heart", "heart_on"):
        path.moveTo(12, 20)
        path.cubicTo(2, 13.5, 2.5, 5, 7.8, 5)
        path.cubicTo(10, 5, 11.4, 6.4, 12, 7.6)
        path.cubicTo(12.6, 6.4, 14, 5, 16.2, 5)
        path.cubicTo(21.5, 5, 22, 13.5, 12, 20)
        if name == "heart_on":
            p.setBrush(color(ink))
    elif name in ("volume", "muted"):
        poly((4, 9), (7.5, 9), (12, 5), (12, 19), (7.5, 15), (4, 15), close=True)
        if name == "volume":
            path.moveTo(15.5, 9)
            path.quadTo(17.5, 12, 15.5, 15)
            path.moveTo(18, 6.5)
            path.quadTo(22, 12, 18, 17.5)
        else:
            poly((15.5, 9.5), (20.5, 14.5))
            poly((20.5, 9.5), (15.5, 14.5))
    elif name == "sleep":
        path.moveTo(19.5, 14.5)
        path.cubicTo(13, 17, 7, 11, 9.5, 4.5)
        path.cubicTo(1.5, 8, 4, 20, 12.5, 20)
        path.cubicTo(16, 20, 18.5, 17.5, 19.5, 14.5)
    elif name == "settings":
        for y, x in ((7, 15), (12, 8), (17, 14)):
            poly((4, y), (x - 2.4, y))
            poly((x + 2.4, y), (20, y))
            path.addEllipse(QPointF(x, y), 2.2, 2.2)
    elif name == "mini":
        path.addRoundedRect(QRectF(3, 5, 18, 14), 2.5, 2.5)
        path.addRoundedRect(QRectF(12, 12, 6, 4), 1, 1)
    elif name in ("fullscreen", "expand"):
        for a, b, c in (((4, 9), (4, 4), (9, 4)), ((15, 4), (20, 4), (20, 9)),
                        ((20, 15), (20, 20), (15, 20)), ((9, 20), (4, 20), (4, 15))):
            poly(a, b, c)
    elif name == "export":
        poly((12, 4), (12, 15))
        poly((7.5, 10.5), (12, 15), (16.5, 10.5))
        poly((5, 19.5), (19, 19.5))
    elif name == "copy":
        path.addRoundedRect(QRectF(8, 8, 12, 12), 2, 2)
        poly((15.5, 4.5), (5.5, 4.5), (4.5, 5.5), (4.5, 15.5))
    elif name == "more":
        p.setPen(Qt.NoPen)
        p.setBrush(color(ink))
        for x in (5.5, 12, 18.5):
            path.addEllipse(QPointF(x, 12), 1.7, 1.7)
    p.drawPath(path)
    p.restore()


class IconButton(QAbstractButton, Themed):
    def __init__(self, icon, size=38, parent=None, primary=False):
        super().__init__(parent)
        self.icon_name, self.size_px, self.primary = icon, size, primary
        self.accent = False
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.rescale()

    def rescale(self):
        side = int(self.px(self.size_px))
        self.setFixedSize(side, side)

    def sizeHint(self):
        return QSize(self.width(), self.height())

    def set_icon(self, name, accent=False):
        self.icon_name, self.accent = name, accent
        self.update()

    def describe(self, text):
        self.setToolTip(text)
        self.setAccessibleName(text)

    def enterEvent(self, _event):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _event):
        p = painter_for(self)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        hover = self.underMouse() or self.isDown()
        p.setPen(Qt.NoPen)
        if self.primary:
            p.setBrush(color(GREEN if hover else self.pal["button"]))
            p.drawEllipse(rect)
            ink = "#0b0f2e" if hover else self.pal["button_icon"]
        else:
            if hover:
                p.setBrush(color(self.pal["hover"]))
                p.drawEllipse(rect)
            ink = self.pal["accent"] if self.accent else self.pal["text"]
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(color(self.pal["accent"]), 2))
            p.drawEllipse(rect)
        side = rect.width() * (0.5 if self.primary else 0.6)
        icon = QRectF(rect.center().x() - side / 2, rect.center().y() - side / 2, side, side)
        draw_icon(p, self.icon_name, icon, ink)


def rounded_pixmap(p, pixmap, rect, radius, opacity=1.0):
    """Recorte centrado con esquinas redondeadas."""
    if pixmap is None or pixmap.isNull():
        return
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    side = min(pixmap.width(), pixmap.height())
    source = QRectF((pixmap.width() - side) / 2, (pixmap.height() - side) / 2, side, side)
    p.save()
    p.setClipPath(path)
    p.setOpacity(opacity)
    p.drawPixmap(rect, pixmap, source)
    p.restore()


class Cover(QWidget, Themed):
    """Carátula sobre dos capas desplazadas, azul y verde: el mismo gesto que las letras del logo."""

    doubleClicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pixmap, self._old, self._fade, self._scaled = None, None, 1.0, {}
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(450)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.valueChanged.connect(self._on_fade)

    def _on_fade(self, value):
        self._fade = float(value)
        self.update()

    def set_pixmap(self, pixmap):
        if self.pixmap is not None and pixmap.cacheKey() == self.pixmap.cacheKey():
            return
        self._old, self.pixmap = self.pixmap, pixmap
        self._fade = 1.0
        if self._old is not None and self.isVisible():
            self._fade = 0.0
            self._anim.start()
        self.update()

    def mouseDoubleClickEvent(self, _event):
        self.doubleClicked.emit()

    def _fit(self, pixmap, side):
        """Escalado de buena calidad, guardado para no repetirlo en cada cuadro."""
        ratio = self.devicePixelRatioF()
        target = int(side * ratio)
        key = (pixmap.cacheKey(), target)
        if key not in self._scaled:
            if len(self._scaled) > 4:
                self._scaled.clear()
            self._scaled[key] = pixmap.scaled(target, target, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        return self._scaled[key]

    def paintEvent(self, _event):
        p = painter_for(self)
        full = min(self.width(), self.height())
        offset = max(5.0, full * 0.035)
        side = full - 2 * offset
        x, y = (self.width() - side) / 2, (self.height() - side) / 2
        rect = QRectF(x, y, side, side)
        radius = side * 0.055
        p.setPen(Qt.NoPen)
        p.setBrush(color(BLUE))
        p.drawRoundedRect(rect.translated(offset, -offset * 0.45), radius, radius)
        p.setBrush(color(GREEN))
        p.drawRoundedRect(rect.translated(-offset, offset), radius, radius)
        if self._old is not None and self._fade < 1.0:
            rounded_pixmap(p, self._fit(self._old, side), rect, radius)
        if self.pixmap is not None:
            rounded_pixmap(p, self._fit(self.pixmap, side), rect, radius, self._fade)


class Text(QWidget, Themed):
    """Texto plano (nunca HTML) con hasta N líneas; achica la letra y luego pone puntos suspensivos."""

    clicked = Signal()

    def __init__(self, size, weight=400, role="text", lines=1, parent=None):
        super().__init__(parent)
        self.size_px, self.weight, self.role, self.lines = size, weight, role, lines
        self.align = Qt.AlignLeft
        self._text = ""

    def text(self):
        return self._text

    def set_text(self, text):
        self._text = text
        self.setAccessibleName(text)
        self.updateGeometry()
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()

    def _layout(self, width, size):
        """Devuelve las líneas como (texto) y si entró todo."""
        layout = QTextLayout(self._text, font(size, self.weight))
        option = QTextOption()
        option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        layout.setTextOption(option)
        spans = []
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width)
            spans.append((line.textStart(), line.textLength()))
        layout.endLayout()
        return spans

    def fitted(self, width):
        size = self.px(self.size_px)
        spans = self._layout(width, size)
        while self.lines > 1 and len(spans) > self.lines and size > self.px(self.size_px) * 0.72:
            size -= 1
            spans = self._layout(width, size)
        return size, spans

    def height_for(self, width):
        size, spans = self.fitted(width)
        count = min(max(len(spans), 1), self.lines)
        return int(math.ceil(size * 1.28 * count)) + 2

    def paintEvent(self, _event):
        p = painter_for(self)
        size, spans = self.fitted(self.width())
        p.setFont(font(size, self.weight))
        p.setPen(color(self.pal[self.role]))
        height = size * 1.28
        for index, (start, length) in enumerate(spans[: self.lines]):
            piece = self._text[start:start + length].strip()
            if index == self.lines - 1 and len(spans) > self.lines:
                piece = p.fontMetrics().elidedText(self._text[start:], Qt.ElideRight, self.width())
            p.drawText(QRectF(0, index * height, self.width(), height), int(self.align | Qt.AlignVCenter), piece)


class Equalizer(QWidget, Themed):
    """Indicador de "en el aire": se mueve solo mientras hay audio."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.on = False
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(70)
        self._timer.timeout.connect(self._step)

    def set_on(self, on):
        self.on = on
        self._timer.start() if on else self._timer.stop()
        self.update()

    def _step(self):
        self._phase += 0.45
        if self.isVisible():
            self.update()

    def paintEvent(self, _event):
        p = painter_for(self)
        p.setPen(Qt.NoPen)
        p.setBrush(color(self.pal["accent"] if self.on else self.pal["muted"]))
        width = self.width() / 7.0
        for i, speed in enumerate((1.0, 1.55, 0.8, 1.3)):
            level = 0.3 + 0.7 * abs(math.sin(self._phase * speed + i * 1.7)) if self.on else 0.25
            bar = self.height() * level
            p.drawRoundedRect(QRectF(i * width * 2, self.height() - bar, width, bar), width / 2, width / 2)


class Volume(QSlider, Themed):
    """Deslizador de volumen; se puede hacer clic en cualquier punto."""

    def __init__(self, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.setRange(0, 100)
        self.setPageStep(10)
        self.setFocusPolicy(Qt.TabFocus)
        self.setCursor(Qt.PointingHandCursor)

    def _seek(self, x):
        self.setValue(int(round(100 * (x - 8) / max(1, self.width() - 16))))

    def mousePressEvent(self, event):
        self._seek(event.pos().x())

    def mouseMoveEvent(self, event):
        self._seek(event.pos().x())

    def paintEvent(self, _event):
        p = painter_for(self)
        p.setPen(Qt.NoPen)
        mid, width = self.height() / 2, self.width() - 16
        x = 8 + width * self.value() / 100
        p.setBrush(color(self.pal["line"]))
        p.drawRoundedRect(QRectF(8, mid - 2.5, width, 5), 2.5, 2.5)
        p.setBrush(color(self.pal["accent"]))
        p.drawRoundedRect(QRectF(8, mid - 2.5, x - 8, 5), 2.5, 2.5)
        if self.hasFocus() or self.underMouse():
            p.setBrush(color(self.pal["accent"], 60))
            p.drawEllipse(QPointF(x, mid), 11, 11)
        p.setBrush(color(self.pal["text"]))
        p.drawEllipse(QPointF(x, mid), 6.5, 6.5)


class Tab(QAbstractButton, Themed):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)

    def sizeHint(self):
        width = QFontMetrics(font(self.px(15), 700)).horizontalAdvance(self.text())
        return QSize(width + 6, int(self.px(34)))

    def paintEvent(self, _event):
        p = painter_for(self)
        p.setFont(font(self.px(15), 700))
        p.setPen(color(self.pal["text" if self.isChecked() or self.underMouse() else "muted"]))
        p.drawText(self.rect().adjusted(0, 0, 0, -6), Qt.AlignCenter, self.text())
        if self.isChecked() or self.hasFocus():
            p.setPen(Qt.NoPen)
            p.setBrush(color(self.pal["accent"]))
            p.drawRoundedRect(QRectF(2, self.height() - 4, self.width() - 4, 3), 1.5, 1.5)


class TrackRow(QWidget, Themed):
    """Fila de la lista: carátula, tema, artista, corazón y menú."""

    liked = Signal(object)
    menu = Signal(object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.track, self.pixmap, self.favorite = None, QPixmap(), False
        self.title, self.artist = "", ""
        self.setFocusPolicy(Qt.TabFocus)
        self.setMouseTracking(True)
        self.like = IconButton("heart", 34, self)
        self.more = IconButton("more", 34, self)
        self.like.clicked.connect(lambda: self.liked.emit(self.track))
        self.more.clicked.connect(self._open_menu)
        self.rescale()

    def rescale(self):
        self.setFixedHeight(int(self.px(60)))
        self.like.rescale()
        self.more.rescale()

    def set_item(self, track, title, artist, pixmap, favorite):
        self.track, self.title, self.artist = track, title, artist
        self.pixmap, self.favorite = pixmap, favorite
        self.like.set_icon("heart_on" if favorite else "heart", accent=favorite)
        self.setAccessibleName(f"{title} — {artist}")
        self.update()

    def _open_menu(self):
        self.menu.emit(self.track, self.more.mapToGlobal(self.more.rect().bottomLeft()))

    def resizeEvent(self, _event):
        y = (self.height() - self.more.height()) // 2
        self.more.move(self.width() - self.more.width(), y)
        self.like.move(self.more.x() - self.like.width(), y)

    def contextMenuEvent(self, event):
        self.menu.emit(self.track, event.globalPos())

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Menu):
            self._open_menu()
        else:
            super().keyPressEvent(event)

    def enterEvent(self, _event):
        self.update()

    leaveEvent = enterEvent

    def paintEvent(self, _event):
        p = painter_for(self)
        if self.underMouse() or self.hasFocus():
            p.setPen(Qt.NoPen)
            p.setBrush(color(self.pal["hover"]))
            p.drawRoundedRect(QRectF(self.rect()), 10, 10)
        side = self.px(44)
        top = (self.height() - side) / 2
        rounded_pixmap(p, self.pixmap, QRectF(8, top, side, side), 7)
        left = 8 + side + 12
        width = int(self.like.x() - left - 6)
        for text, size, weight, role, y in ((self.title, 14, 700, "text", 0), (self.artist, 13, 400, "muted", 1)):
            p.setFont(font(self.px(size), weight))
            p.setPen(color(self.pal[role]))
            line = QRectF(left, top + y * side / 2, width, side / 2)
            p.drawText(line, Qt.AlignLeft | Qt.AlignVCenter, p.fontMetrics().elidedText(text, Qt.ElideRight, width))
