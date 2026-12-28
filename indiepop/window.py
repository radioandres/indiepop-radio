"""Ventana principal: composición adaptable, mini reproductor, bandeja y ajustes."""
import html
from urllib.parse import quote, quote_plus

from .qt import QActionGroup, QShortcut, QtCore, QtGui, QtWidgets

from . import APP_ID, APP_TITLE, APP_VERSION, SLUG, WEBSITE_URL, api, i18n, mpris, theme
from .favorites import Favorites
from .player import CONNECTING, PLAYING, RECONNECTING, STOPPED, Player
from .theme import PALETTES, color, font
from .widgets import Cover, Equalizer, IconButton, Tab, Text, Themed, TrackRow, Volume, painter_for

QEvent = QtCore.QEvent
QRect = QtCore.QRect
QSettings = QtCore.QSettings
Qt = QtCore.Qt
QTimer = QtCore.QTimer
QUrl = QtCore.QUrl
QDesktopServices = QtGui.QDesktopServices
QFontMetrics = QtGui.QFontMetrics
QIcon = QtGui.QIcon
QKeySequence = QtGui.QKeySequence
QPixmap = QtGui.QPixmap
QApplication = QtWidgets.QApplication
QFileDialog = QtWidgets.QFileDialog
QMainWindow = QtWidgets.QMainWindow
QMenu = QtWidgets.QMenu
QMessageBox = QtWidgets.QMessageBox
QScrollArea = QtWidgets.QScrollArea
QSystemTrayIcon = QtWidgets.QSystemTrayIcon
QVBoxLayout = QtWidgets.QVBoxLayout
QWidget = QtWidgets.QWidget

SLEEP_CHOICES = (0, 15, 30, 45, 60, 90, 120)
MINI_SIZE = (420, 92)


def app_icon():
    return QIcon.fromTheme(APP_ID, QIcon(theme.LOGO))


class Canvas(QWidget, Themed):
    """Lienzo central: ubica todo a mano para adaptarse a cualquier tamaño."""

    def __init__(self, window):
        super().__init__()
        self.window_ = window
        self.bar_top = 0

    def resizeEvent(self, _event):
        self.window_.relayout()

    def paintEvent(self, _event):
        p = painter_for(self)
        p.fillRect(self.rect(), color(self.pal["bg"]))
        p.fillRect(QRect(0, self.bar_top, self.width(), self.height() - self.bar_top), color(self.pal["bar"]))
        p.fillRect(QRect(0, self.bar_top, self.width(), 1), color(self.pal["line"]))


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(app_icon())
        self.settings = QSettings(SLUG, SLUG)
        self.theme_mode = self._choice("theme", ("system", "light", "dark"))
        self.lang_mode = self._choice("lang", ("system", "es", "en"))
        self.lang = i18n.resolve(self.lang_mode)
        self.autoplay = self._flag("autoplay", False)
        self.notifications = self._flag("notifications", True)
        self.close_to_tray = self._flag("close_tray", False)
        self.on_top = self._flag("mini_on_top", True)
        self.favorites = Favorites()
        self.logo_pixmap = QPixmap(theme.LOGO)
        self.art = {}
        self.now = None
        self.offline = False
        self.mini = False
        self.muted = False
        self.sleep_minutes = 0
        self.sleep_left = 0
        self._quitting = False
        self._tray_hint = False
        self._flash = ""
        self._full_geometry = None

        self.player = Player(self, self._number("url_idx", 0))
        self.player.stateChanged.connect(self._on_player_state)

        self._build_ui()
        self._build_menus()
        self._build_tray()
        self._build_shortcuts()
        self.mpris = mpris.create(self)

        volume = max(0, min(100, self._number("volume", 80)))
        self.volume.setValue(volume)
        self.player.set_volume(volume)
        self.volume.valueChanged.connect(self._on_volume)

        self.apply_theme()
        self.retranslate()
        self.setMinimumSize(380, 600)
        available = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1040, available.width() - 40), min(700, available.height() - 60))
        geometry = self.settings.value("geometry_v2")
        if geometry is not None:
            self.restoreGeometry(geometry)

        api.prune_cache()
        self.feed = api.Feed(self)
        self.feed.updated.connect(self._on_now)
        self.feed.failed.connect(self._on_offline)
        self.feed.artReady.connect(self._on_art)
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.feed.refresh)
        self.poll.start(15000)
        self.feed.refresh()

        self.sleep_timer = QTimer(self)
        self.sleep_timer.setInterval(1000)
        self.sleep_timer.timeout.connect(self._sleep_tick)
        if self.autoplay:
            QTimer.singleShot(800, self.player.play)

    # ---------- preferencias
    def _flag(self, key, default):
        return str(self.settings.value(key, "true" if default else "false")).lower() == "true"

    def _choice(self, key, options):
        value = str(self.settings.value(key, options[0]))
        return value if value in options else options[0]

    def _number(self, key, default):
        try:
            return int(self.settings.value(key, default))
        except (TypeError, ValueError):
            return default

    def t(self, key, **values):
        text = i18n.STRINGS[self.lang][key]
        return text.format(**values) if values else text

    # ---------- construcción
    def _build_ui(self):
        self.canvas = Canvas(self)
        self.setCentralWidget(self.canvas)
        c = self.canvas

        self.brand_logo = Cover(c)
        self.brand_logo.set_pixmap(self.logo_pixmap)
        self.brand = Text(18, 800, parent=c)
        self.brand.set_text(APP_TITLE)
        self.tagline = Text(12, 500, "muted", parent=c)
        self.settings_btn = IconButton("settings", 40, c)
        self.settings_btn.clicked.connect(self._open_settings)

        self.cover = Cover(c)
        self.cover.set_pixmap(self.logo_pixmap)
        self.cover.doubleClicked.connect(self.toggle_fullscreen)

        self.equalizer = Equalizer(c)
        self.eyebrow = Text(13, 700, "accent", parent=c)
        self.title = Text(40, 800, lines=2, parent=c)
        self.title.clicked.connect(self.copy_current)
        self.title.setCursor(Qt.PointingHandCursor)
        self.artist = Text(19, 500, "muted", parent=c)

        self.like_btn = IconButton("heart", 40, c)
        self.like_btn.clicked.connect(self.like_current)
        self.copy_btn = IconButton("copy", 40, c)
        self.copy_btn.clicked.connect(self.copy_current)
        self.more_btn = IconButton("more", 40, c)
        self.more_btn.clicked.connect(
            lambda: self._track_menu(self.current(), self.more_btn.mapToGlobal(self.more_btn.rect().bottomLeft())))

        self.tab_recent, self.tab_fav = Tab(c), Tab(c)
        self.tab_recent.setChecked(True)
        self.tab_recent.toggled.connect(lambda _on: self.render_list())
        self.export_btn = IconButton("export", 32, c)
        self.export_btn.clicked.connect(self.export_favorites)
        self.scroll = QScrollArea(c)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFocusPolicy(Qt.NoFocus)
        holder = QWidget()
        self.list_layout = QVBoxLayout(holder)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(2)
        self.empty = Text(14, 500, "muted", lines=3)
        self.empty.setFixedHeight(70)
        self.empty.align = Qt.AlignHCenter
        self.list_layout.addWidget(self.empty)
        self.list_layout.addStretch()
        self.rows = []
        self.scroll.setWidget(holder)

        self.play_btn = IconButton("play", 64, c, primary=True)
        self.play_btn.clicked.connect(self.player.toggle)
        self.status = Text(14, 700, parent=c)
        self.detail = Text(12, 500, "muted", parent=c)
        self.mute_btn = IconButton("volume", 38, c)
        self.mute_btn.clicked.connect(self.toggle_mute)
        self.volume = Volume(c)
        self.sleep_btn = IconButton("sleep", 38, c)
        self.sleep_btn.clicked.connect(
            lambda: self.sleep_menu.exec(self.sleep_btn.mapToGlobal(self.sleep_btn.rect().topLeft())))
        self.mini_btn = IconButton("mini", 38, c)
        self.mini_btn.clicked.connect(self.toggle_mini)
        self.full_btn = IconButton("fullscreen", 38, c)
        self.full_btn.clicked.connect(self.toggle_fullscreen)

    def _group(self, menu, keys, current, callback):
        group = QActionGroup(menu)
        actions = {}
        for key in keys:
            action = menu.addAction("")
            action.setCheckable(True)
            action.setChecked(key == current)
            action.triggered.connect(lambda _c=False, k=key: callback(k))
            group.addAction(action)
            actions[key] = action
        return actions

    def _build_menus(self):
        self.menu = QMenu(self)
        self.theme_menu = self.menu.addMenu("")
        self.lang_menu = self.menu.addMenu("")
        self.sleep_menu = QMenu(self)
        self.menu.addMenu(self.sleep_menu)
        self.theme_actions = self._group(self.theme_menu, ("system", "light", "dark"), self.theme_mode, self.set_theme)
        self.lang_actions = self._group(self.lang_menu, ("system", "es", "en"), self.lang_mode, self.set_language)
        self.sleep_actions = self._group(self.sleep_menu, SLEEP_CHOICES, 0, self.set_sleep)
        self.menu.addSeparator()
        self.flag_actions = {}
        for name, key in (("autoplay", "autoplay"), ("notifications", "notifications"),
                          ("close_to_tray", "close_tray"), ("on_top", "mini_on_top")):
            action = self.menu.addAction("")
            action.setCheckable(True)
            action.setChecked(getattr(self, name))
            action.toggled.connect(lambda on, n=name, k=key: self._set_flag(n, k, on))
            self.flag_actions[name] = action
        self.flag_actions["close_to_tray"].setEnabled(QSystemTrayIcon.isSystemTrayAvailable())
        self.menu.addSeparator()
        self.website_action = self.menu.addAction("", lambda: QDesktopServices.openUrl(QUrl(WEBSITE_URL)))
        self.about_action = self.menu.addAction("", self.show_about)
        self.quit_action = self.menu.addAction("", self.quit_app)

    def _set_flag(self, name, key, on):
        setattr(self, name, on)
        self.settings.setValue(key, "true" if on else "false")

    def _open_settings(self):
        corner = self.settings_btn.mapToGlobal(self.settings_btn.rect().bottomRight())
        corner.setX(corner.x() - self.menu.sizeHint().width())
        self.menu.exec(corner)

    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(app_icon(), self)
        menu = QMenu(self)
        self.tray_actions = {
            "tray_toggle": menu.addAction("", self.player.toggle),
            "tray_show": menu.addAction("", self.show_front),
        }
        menu.addSeparator()
        self.tray_actions["quit"] = menu.addAction("", self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip(APP_TITLE)
        self.tray.activated.connect(self._on_tray)
        self.tray.show()

    def _build_shortcuts(self):
        for keys, action in (
            ("Space", self.player.toggle), ("M", self.toggle_mute), ("F", self.like_current),
            ("Up", lambda: self.volume.setValue(self.volume.value() + 5)),
            ("Down", lambda: self.volume.setValue(self.volume.value() - 5)),
            ("Ctrl+M", self.toggle_mini), ("F11", self.toggle_fullscreen),
            ("Escape", self._escape), ("Ctrl+Q", self.quit_app),
        ):
            QShortcut(QKeySequence(keys), self).activated.connect(action)

    # ---------- composición
    def relayout(self):
        c = self.canvas
        w, h = c.width(), c.height()
        full = [self.brand_logo, self.brand, self.tagline, self.settings_btn, self.equalizer, self.eyebrow,
                self.like_btn, self.copy_btn, self.more_btn, self.tab_recent, self.tab_fav, self.scroll,
                self.status, self.detail, self.mute_btn, self.volume, self.sleep_btn, self.mini_btn, self.full_btn]
        for widget in full:
            widget.setVisible(not self.mini)
        if self.mini:
            self._layout_mini(w, h)
        else:
            self._layout_full(w, h)
        c.update()

    def _rescale(self, scale):
        if abs(scale - Themed.scale) < 0.001:
            return
        Themed.scale = scale
        for button in self.canvas.findChildren(IconButton):
            button.rescale()
        for row in self.rows:
            row.rescale()

    def _layout_full(self, w, h):
        wide = w >= 760 and w > h
        base = min(w / 1040, h / 700) if wide else min(w / 440, h / 760)
        self._rescale(round(max(0.9, min(1.9, base)) * 20) / 20)
        s = Themed.scale
        px = lambda v: int(v * s)
        margin = px(32 if wide else 20)
        bar = px(96 if wide else 132)
        self.canvas.bar_top = h - bar

        self.brand_logo.setGeometry(margin - px(3), px(14), px(46), px(46))
        left = margin + px(52)
        self.brand.setGeometry(left, px(17), px(260), px(23))
        self.tagline.setGeometry(left, px(40), w - left - px(70), px(17))
        self.settings_btn.move(w - margin - self.settings_btn.width() + px(6), px(17))
        top = px(76)
        bottom = h - bar - px(12)

        align = Qt.AlignLeft if wide else Qt.AlignHCenter
        self.title.size_px = 40 if wide else 29
        if wide:
            side = max(200, min(bottom - top - px(8), int(w * 0.42)))
            self.cover.setGeometry(margin, top + max(0, (bottom - top - side) // 2), side, side)
            x = margin + side + px(36)
            width = w - x - margin
            y = max(top, self.cover.y())
        else:
            side = max(120, min(w - 2 * margin, int(h * (0.29 if h >= 700 else 0.21))))
            self.cover.setGeometry((w - side) // 2, top, side, side)
            x, width, y = margin, w - 2 * margin, top + side + px(10)

        for label in (self.title, self.artist):
            label.align = align
        eq = px(18)
        label_width = self._text_width(self.eyebrow) + px(4)
        start = x if wide else x + (width - eq - px(8) - label_width) // 2
        self.equalizer.setGeometry(start, y + px(3), eq, px(13))
        self.eyebrow.setGeometry(start + eq + px(8), y, width - eq - px(8), px(20))
        y += px(24)
        height = self.title.height_for(width)
        self.title.setGeometry(x, y, width, height)
        y += height
        self.artist.setGeometry(x, y, width, self.artist.height_for(width))
        y += self.artist.height() + px(6)

        buttons = (self.like_btn, self.copy_btn, self.more_btn)
        total = sum(b.width() for b in buttons) + px(16)
        bx = x - px(8) if wide else x + (width - total) // 2
        for button in buttons:
            button.move(bx, y)
            bx += button.width() + px(8)
        y += self.like_btn.height() + px(8)

        tx = x
        for tab in (self.tab_recent, self.tab_fav):
            size = tab.sizeHint()
            tab.setGeometry(tx, y, size.width(), size.height())
            tx += size.width() + px(22)
        self.export_btn.setVisible(self.tab_fav.isChecked() and bool(self.favorites.items))
        self.export_btn.move(x + width - self.export_btn.width(), y)
        y += self.tab_recent.height() + px(6)
        self.scroll.setGeometry(x - 8 if wide else x, y, width + (8 if wide else 0), max(0, bottom - y))

        # barra de reproducción
        small = self.mute_btn.width()
        if wide:
            mid = h - bar // 2
            self.play_btn.move(margin, mid - self.play_btn.height() // 2)
            sx = margin + self.play_btn.width() + px(14)
            rx = w - margin - small + px(6)
            for button in (self.full_btn, self.mini_btn, self.sleep_btn):
                button.move(rx, mid - small // 2)
                rx -= small + px(4)
            vw = px(150)
            self.volume.setGeometry(rx + small - vw - px(12), mid - 14, vw, 28)
            self.mute_btn.move(self.volume.x() - small - px(2), mid - small // 2)
            text_width = max(0, self.mute_btn.x() - sx - px(12))
            self.status.setGeometry(sx, mid - px(20), text_width, px(21))
            self.detail.setGeometry(sx, mid + px(2), text_width, px(18))
        else:
            row = h - bar + px(12)
            self.play_btn.move(margin, row)
            sx = margin + self.play_btn.width() + px(12)
            self.status.setGeometry(sx, row + px(12), w - sx - margin, px(21))
            self.detail.setGeometry(sx, row + px(34), w - sx - margin, px(18))
            row2 = h - small - px(10)
            self.mute_btn.move(margin - px(6), row2)
            rx = w - margin - small + px(6)
            for button in (self.full_btn, self.mini_btn, self.sleep_btn):
                button.move(rx, row2)
                rx -= small + px(2)
            vx = self.mute_btn.x() + small + px(2)
            self.volume.setGeometry(vx, row2 + small // 2 - 14, max(60, rx + small - vx - px(6)), 28)

    def _layout_mini(self, w, h):
        self._rescale(1.0)
        self.canvas.bar_top = h
        self.export_btn.hide()
        self.cover.setGeometry(8, 8, h - 16, h - 16)
        self.full_btn.setVisible(True)
        self.full_btn.move(w - self.full_btn.width() - 8, (h - self.full_btn.height()) // 2)
        self.play_btn.setFixedSize(52, 52)
        self.play_btn.move(self.full_btn.x() - 58, (h - 52) // 2)
        x = h + 4
        width = self.play_btn.x() - x - 8
        for label, size, y, height in ((self.title, 15, h // 2 - 22, 22), (self.artist, 13, h // 2 + 2, 20)):
            label.align = Qt.AlignLeft
            label.setGeometry(x, y, width, height)

    def _text_width(self, label):
        return QFontMetrics(font(label.px(label.size_px), label.weight)).horizontalAdvance(label.text())

    def toggle_mini(self):
        if self.isFullScreen():
            self.showNormal()
        self.mini = not self.mini
        if self.mini:
            self._full_geometry = self.geometry()
            self.title.size_px, self.title.lines = 15, 1
            self.artist.size_px = 13
            self.full_btn.set_icon("expand")
            self.setMinimumSize(*MINI_SIZE)
            self.setMaximumSize(*MINI_SIZE)
            self.setWindowFlag(Qt.WindowStaysOnTopHint, self.on_top)
            self.resize(*MINI_SIZE)
        else:
            self.title.lines = 2
            self.artist.size_px = 19
            self.full_btn.set_icon("fullscreen")
            self.setWindowFlag(Qt.WindowStaysOnTopHint, False)
            self.setMaximumSize(16777215, 16777215)
            self.setMinimumSize(380, 600)
            if self._full_geometry is not None:
                self.setGeometry(self._full_geometry)
            self.play_btn.rescale()
        self.show()
        self.retranslate()

    def toggle_fullscreen(self):
        if self.mini:
            self.toggle_mini()
        elif self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _escape(self):
        if self.isFullScreen():
            self.showNormal()
        elif self.mini:
            self.toggle_mini()

    # ---------- idioma y tema
    def set_theme(self, mode):
        self.theme_mode = mode
        self.settings.setValue("theme", mode)
        self.apply_theme()

    def apply_theme(self):
        name = self.theme_mode
        if name == "system":
            name = "dark" if QApplication.palette().window().color().lightness() < 128 else "light"
        Themed.pal = PALETTES[name]
        self.setStyleSheet(theme.stylesheet(Themed.pal))
        for widget in self.findChildren(QWidget):
            widget.update()

    def changeEvent(self, event):
        if event.type() == QEvent.ApplicationPaletteChange and self.theme_mode == "system":
            QTimer.singleShot(0, self.apply_theme)
        super().changeEvent(event)

    def set_language(self, mode):
        self.lang_mode = mode
        self.settings.setValue("lang", mode)
        self.lang = i18n.resolve(mode)
        self.retranslate()

    def retranslate(self):
        t = self.t
        self.tagline.set_text(t("tagline"))
        self.tab_recent.setText(t("recent"))
        self.tab_fav.setText(t("favorites"))
        for button, key in ((self.settings_btn, "settings"), (self.copy_btn, "copy"), (self.more_btn, "more"),
                            (self.mute_btn, "mute"), (self.sleep_btn, "sleep"), (self.mini_btn, "mini"),
                            (self.export_btn, "export")):
            button.describe(t(key))
        self.full_btn.describe(t("expand" if self.mini else "fullscreen"))
        self.volume.setAccessibleName(t("volume"))
        self.theme_menu.setTitle(t("theme"))
        self.lang_menu.setTitle(t("language"))
        self.sleep_menu.setTitle(t("sleep"))
        for key, action in self.theme_actions.items():
            action.setText(t("theme_" + key))
        for key, action in self.lang_actions.items():
            action.setText(t("lang_" + key))
        for minutes, action in self.sleep_actions.items():
            action.setText(t("sleep_min", n=minutes) if minutes else t("sleep_off"))
        for name, key in (("autoplay", "autoplay"), ("notifications", "notifications"),
                          ("close_to_tray", "close_tray"), ("on_top", "on_top")):
            self.flag_actions[name].setText(t(key))
        self.website_action.setText(t("website"))
        self.about_action.setText(t("about"))
        self.quit_action.setText(t("quit"))
        if self.tray is not None:
            for key, action in self.tray_actions.items():
                action.setText(t(key))
        self.render()

    # ---------- contenido
    def current(self):
        return self.now.track if self.now else None

    def _names(self, track):
        return track.title or self.t("track"), track.artist or self.t("live_radio")

    def pixmap_for(self, track):
        return self.art.get(track.art, self.logo_pixmap) if track else self.logo_pixmap

    def render(self):
        track = self.current()
        if track:
            title, artist = self._names(track)
        else:
            title, artist = self.t("connecting_radio"), self.t("tagline")
        self.title.set_text(title)
        self.artist.set_text(artist)
        self.cover.set_pixmap(self.pixmap_for(track))
        for button in (self.like_btn, self.copy_btn, self.more_btn):
            button.setEnabled(track is not None)
        liked = track is not None and track in self.favorites
        self.like_btn.set_icon("heart_on" if liked else "heart", accent=liked)
        self.like_btn.describe(self.t("unlike" if liked else "like"))
        self.eyebrow.set_text(self.t("on_air" if self.player.state == PLAYING else "off_air"))
        self.setWindowTitle(f"{title} — {artist} · {APP_TITLE}" if track else APP_TITLE)
        self.render_status()
        self.render_list()
        self.relayout()

    def render_status(self):
        state = self.player.state
        if self._flash:
            text = self.t(self._flash)
        elif state == RECONNECTING:
            text = self.t("st_reconnecting", sec=self.player.retry_in)
        elif state == PLAYING and self.player.alternative:
            text = self.t("st_alternative")
        elif state == STOPPED and self.offline:
            text = self.t("st_offline")
        else:
            text = self.t("st_" + state)
        self.status.role = "error" if state == RECONNECTING or (state == STOPPED and self.offline) else "text"
        self.status.set_text(text)

        parts = []
        if self.sleep_left:
            parts.append(self.t("sleep_left", t=f"{self.sleep_left // 60}:{self.sleep_left % 60:02d}"))
        if self.now and self.now.listeners:
            n = self.now.listeners
            parts.append(self.t("listener_one") if n == "1" else self.t("listeners", n=n))
        if self.now and self.now.quality:
            parts.append(self.now.quality)
        self.detail.set_text("  ·  ".join(parts) or self.t("live"))

    def render_list(self):
        favorites = self.tab_fav.isChecked()
        if favorites:
            tracks = self.favorites.items
        else:
            tracks = self.now.history if self.now else []
        while len(self.rows) < len(tracks):
            row = TrackRow()
            row.liked.connect(self.like)
            row.menu.connect(self._track_menu)
            self.list_layout.insertWidget(len(self.rows), row)
            self.rows.append(row)
        for index, row in enumerate(self.rows):
            if index < len(tracks):
                track = tracks[index]
                title, artist = self._names(track)
                row.set_item(track, title, artist, self.pixmap_for(track), track in self.favorites)
                row.like.describe(self.t("unlike" if track in self.favorites else "like"))
                row.more.describe(self.t("more"))
            row.setVisible(index < len(tracks))
        self.empty.setVisible(not tracks)
        self.empty.set_text(self.t("no_favorites" if favorites else "no_recent"))
        self.export_btn.setVisible(not self.mini and favorites and bool(tracks))

    def _on_now(self, now):
        previous = self.current()
        self.now, self.offline = now, False
        self._load_cached_favorites()
        self.render()
        track = now.track
        title, artist = self._names(track)
        if self.tray is not None:
            tooltip = f"{title} — {artist}"
            self.tray.setToolTip(html.escape(tooltip) if "<" in tooltip else tooltip)
        self._update_mpris()
        if previous and previous.key != track.key and self.notifications and self.tray is not None \
                and self.player.state == PLAYING and not self.isActiveWindow():
            # el aviso se demora un instante para que llegue la carátula
            QTimer.singleShot(1500, lambda: self._notify(track))

    def _notify(self, track):
        if self.current() and self.current().key == track.key:
            title, artist = self._names(track)
            self.tray.showMessage(title, html.escape(artist, quote=False), QIcon(self.pixmap_for(track)), 5000)

    def _load_cached_favorites(self):
        for track in self.favorites.items:
            if track.art and track.art not in self.art and api.cache_file(track.art).is_file():
                pixmap = QPixmap(str(api.cache_file(track.art)))
                if not pixmap.isNull():
                    self.art[track.art] = pixmap

    def _on_offline(self):
        self.offline = True
        self.render_status()

    def _on_art(self, url, image):
        self.art[url] = QPixmap.fromImage(image)
        if len(self.art) > 80 and self.now:
            keep = {t.art for t in [self.now.track, *self.now.history, *self.favorites.items]}
            old = [u for u in self.art if u not in keep]
            for u in old:
                del self.art[u]
            self.feed.forget(old)
        self.cover.set_pixmap(self.pixmap_for(self.current()))
        self.render_list()
        self._update_mpris()

    def _update_mpris(self):
        track = self.current()
        if self.mpris is None or track is None:
            return
        path = api.cache_file(track.art) if track.art else None
        url = QUrl.fromLocalFile(str(path)).toString() if path and path.is_file() else ""
        self.mpris.set_track(track.title, track.artist, url)

    # ---------- acciones sobre temas
    def like(self, track):
        if track is None:
            return
        self.favorites.toggle(track)
        self.render()

    def like_current(self):
        self.like(self.current())

    def copy_text(self, track):
        if track is None:
            return
        QApplication.clipboard().setText(track.text)
        self._flash = "st_copied"
        self.render_status()
        QTimer.singleShot(1800, self._end_flash)

    def copy_current(self):
        self.copy_text(self.current())

    def _end_flash(self):
        self._flash = ""
        self.render_status()

    def _track_menu(self, track, position):
        if track is None:
            return
        query = f"{track.artist} {track.title}".strip()
        menu = QMenu(self)
        menu.addAction(self.t("unlike" if track in self.favorites else "like"), lambda: self.like(track))
        menu.addAction(self.t("copy"), lambda: self.copy_text(track))
        menu.addSeparator()
        for key, url in (("spotify", "https://open.spotify.com/search/" + quote(query, safe="")),
                         ("youtube", "https://www.youtube.com/results?search_query=" + quote_plus(query))):
            menu.addAction(self.t(key), lambda u=url: QDesktopServices.openUrl(QUrl(u)))
        menu.exec(position)
        menu.deleteLater()

    def export_favorites(self):
        path, _ = QFileDialog.getSaveFileName(self, self.t("export"), "favoritos-indiepop.txt", "Text (*.txt)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(self.favorites.export_text())
            except OSError:
                QMessageBox.warning(self, APP_TITLE, self.t("export_failed"))

    # ---------- sonido
    def current_volume(self):
        return 0 if self.muted else self.volume.value()

    def _on_volume(self, value):
        self.muted = False
        self.settings.setValue("volume", value)
        self._apply_volume()

    def toggle_mute(self):
        self.muted = not self.muted
        self._apply_volume()

    def _apply_volume(self):
        self.player.set_volume(self.volume.value(), self.muted)
        self.mute_btn.set_icon("muted" if self.current_volume() == 0 else "volume")
        if self.mpris is not None:
            self.mpris.set_volume()

    def _on_player_state(self, state):
        playing = state == PLAYING
        self.play_btn.set_icon("play" if state == STOPPED else "stop")
        self.play_btn.describe(self.t("play" if state == STOPPED else "stop"))
        self.equalizer.set_on(playing)
        self.eyebrow.set_text(self.t("on_air" if playing else "off_air"))
        self.settings.setValue("url_idx", self.player.url_index)
        if self.mpris is not None:
            self.mpris.set_playing(state in (PLAYING, CONNECTING, RECONNECTING))
        if state == STOPPED and self.sleep_minutes:
            self.set_sleep(0)
        self.render_status()

    # ---------- temporizador
    def set_sleep(self, minutes):
        self.sleep_minutes, self.sleep_left = minutes, minutes * 60
        self.sleep_timer.start() if minutes else self.sleep_timer.stop()
        self.player.set_fade(1.0)
        self.sleep_actions[minutes].setChecked(True)
        self.sleep_btn.set_icon("sleep", accent=bool(minutes))
        self.render_status()

    def _sleep_tick(self):
        self.sleep_left -= 1
        if self.sleep_left <= 0:
            self.player.stop()
            self.set_sleep(0)
            return
        if self.sleep_left <= 10:
            self.player.set_fade(self.sleep_left / 10.0)
        self.render_status()

    # ---------- ventana
    def show_front(self):
        self.setWindowState((self.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
        self.show()
        self.raise_()
        self.activateWindow()

    def _on_tray(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.hide() if self.isVisible() and self.isActiveWindow() else self.show_front()

    def quit_app(self):
        self._quitting = True
        self.close()
        QApplication.quit()

    def _save_geometry(self):
        if self.mini or self.isFullScreen():
            return
        self.settings.setValue("geometry_v2", self.saveGeometry())

    def closeEvent(self, event):
        self._save_geometry()
        if self.close_to_tray and not self._quitting and self.tray is not None and self.tray.isVisible():
            event.ignore()
            self.hide()
            if self.notifications and not self._tray_hint:
                self._tray_hint = True
                self.tray.showMessage(APP_TITLE, self.t("tray_hidden"), app_icon(), 4000)
            return
        self.player.stop()
        self.poll.stop()
        if self.tray is not None:
            self.tray.hide()
        super().closeEvent(event)
        QApplication.quit()

    def show_about(self):
        box = QMessageBox(self)
        box.setWindowTitle(self.t("about"))
        box.setIconPixmap(self.logo_pixmap.scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        box.setText(f"<b>{APP_TITLE}</b><br>{self.t('version')} {APP_VERSION}")
        box.setInformativeText(f"{self.t('about_text')}\n{WEBSITE_URL}")
        box.exec()
