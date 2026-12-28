"""Reproducción del stream con supervisión: reconexión, cambio de servidor y modo alternativo."""
import shutil
import subprocess

from .qt import QT6, QtCore, QtMultimedia, Signal

from . import STREAM_URLS

QObject = QtCore.QObject
QTimer = QtCore.QTimer
QUrl = QtCore.QUrl
QMediaPlayer = QtMultimedia.QMediaPlayer

STOPPED, CONNECTING, PLAYING, RECONNECTING = "stopped", "connecting", "playing", "reconnecting"
STALL_LIMIT = 15  # segundos sin avance antes de reconectar


class Player(QObject):
    stateChanged = Signal(str)

    def __init__(self, parent=None, url_index=0):
        super().__init__(parent)
        self.url_index = url_index % len(STREAM_URLS)
        self.state = STOPPED
        self.retry_in = 0
        self.alternative = False
        self._volume = 80
        self._muted = False
        self._fade = 1.0
        self._failures = 0
        self._stalled = 0
        self._position = -1
        self._process = None
        self.media = QMediaPlayer(self)
        if QT6:
            self.output = QtMultimedia.QAudioOutput(self)
            self.media.setAudioOutput(self.output)
            self.media.errorOccurred.connect(lambda error, _text: self._on_error(error))
        else:
            self.media.error.connect(self._on_error)
        self.media.mediaStatusChanged.connect(self._on_status)
        self._tick = QTimer(self)
        self._tick.setInterval(1000)
        self._tick.timeout.connect(self._supervise)
        self._restart_external = QTimer(self)
        self._restart_external.setSingleShot(True)
        self._restart_external.setInterval(400)
        self._restart_external.timeout.connect(self._respawn)

    @property
    def active(self):
        """El oyente quiere escuchar (aunque se esté conectando o reintentando)."""
        return self.state != STOPPED

    def _set_state(self, state):
        self.state = state
        self.stateChanged.emit(state)

    # ---------- órdenes
    def play(self):
        if self.active:
            return
        self._failures = 0
        self._fade = 1.0
        self._tick.start()
        self._connect()

    def stop(self):
        self._tick.stop()
        self._restart_external.stop()
        self.retry_in = 0
        self.state = STOPPED
        self._release()
        self._set_state(STOPPED)

    def toggle(self):
        self.stop() if self.active else self.play()

    def set_volume(self, volume, muted=False):
        self._volume, self._muted = volume, muted
        self._apply_volume()
        if self._process is not None:
            self._restart_external.start()

    def set_fade(self, factor):
        self._fade = max(0.0, min(1.0, factor))
        self._apply_volume()

    def _effective_volume(self):
        return 0 if self._muted else int(self._volume * self._fade)

    def _apply_volume(self):
        if QT6:
            self.output.setVolume(self._effective_volume() / 100.0)
        else:
            self.media.setVolume(self._effective_volume())

    # ---------- interno
    def _release(self):
        self._kill_external()
        self.media.stop()
        self._set_url(QUrl())

    def _set_url(self, url):
        if QT6:
            self.media.setSource(url)
        else:
            self.media.setMedia(QtMultimedia.QMediaContent() if url.isEmpty() else QtMultimedia.QMediaContent(url))

    def _is_playing_media(self):
        if QT6:
            return self.media.playbackState() == QMediaPlayer.PlayingState
        return self.media.state() == QMediaPlayer.PlayingState

    def _connect(self):
        self._release()
        self._stalled, self._position, self.retry_in = 0, -1, 0
        self.alternative = False
        self._set_state(CONNECTING)
        self._set_url(QUrl(STREAM_URLS[self.url_index]))
        self._apply_volume()
        self.media.play()

    def _on_error(self, error):
        if self.state not in (CONNECTING, PLAYING) or self._process is not None:
            return
        if error == QMediaPlayer.NoError:
            return
        missing = () if QT6 else (QMediaPlayer.ServiceMissingError,)
        unsupported = error in (QMediaPlayer.FormatError, *missing)
        if (unsupported or self._failures >= 3) and self._spawn():
            return
        self._fail()

    def _on_status(self, status):
        if self._process is None and self.state in (CONNECTING, PLAYING):
            if status in (QMediaPlayer.EndOfMedia, QMediaPlayer.InvalidMedia):
                self._fail()

    def _fail(self):
        self.state = RECONNECTING
        self._release()
        self._failures += 1
        self.retry_in = min(2 ** (self._failures - 1), 30)
        self.url_index = (self.url_index + 1) % len(STREAM_URLS)
        self._set_state(RECONNECTING)

    def _supervise(self):
        if self.state == RECONNECTING:
            self.retry_in -= 1
            if self.retry_in <= 0:
                self._connect()
            else:
                self._set_state(RECONNECTING)
            return
        if self._process is not None:
            if self._process.poll() is not None:
                self._process = None
                self._fail()
            return
        position = self.media.position()
        if self._is_playing_media() and position > 0 and position != self._position:
            self._position, self._stalled = position, 0
            if self.state != PLAYING:
                self._set_state(PLAYING)
            self._failures = 0
            return
        self._stalled += 1
        if self._stalled >= 3 and self.state == PLAYING:
            self._set_state(CONNECTING)
        if self._stalled >= STALL_LIMIT:
            self._fail()

    # ---------- modo alternativo (cvlc / ffplay) si Qt no puede decodificar
    def _spawn(self):
        url, volume = STREAM_URLS[self.url_index], self._effective_volume()
        if shutil.which("cvlc"):
            command = ["cvlc", "--no-video", "--quiet", f"--gain={volume / 80.0:.2f}", url]
        elif shutil.which("ffplay"):
            command = ["ffplay", "-nodisp", "-loglevel", "quiet", "-volume", str(volume), url]
        else:
            return False
        self.media.stop()
        try:
            self._process = subprocess.Popen(command)
        except OSError:
            return False
        self.alternative = True
        self._set_state(PLAYING)
        return True

    def _respawn(self):
        if self._process is not None and self.state == PLAYING:
            self._kill_external()
            if not self._spawn():
                self._fail()

    def _kill_external(self):
        process, self._process = self._process, None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
