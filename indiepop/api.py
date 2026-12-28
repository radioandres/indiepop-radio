"""Lectura de "ahora suena": parseo, descarga y caché de carátulas (sin bloquear la interfaz)."""
import hashlib
import json
import os
import threading
from dataclasses import dataclass, field
from pathlib import Path
from urllib.request import Request, urlopen

from .qt import QtCore, QtGui, Signal

from . import APP_VERSION, NOW_PLAYING_URL

QObject = QtCore.QObject
QImage = QtGui.QImage

CACHE_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "indiepop-radio" / "covers"
MAX_JSON = 1_000_000
MAX_IMAGE = 6_000_000
MAX_DISK_COVERS = 300
HISTORY_LEN = 10


@dataclass(frozen=True)
class Track:
    title: str = ""
    artist: str = ""
    art: str = ""

    @property
    def key(self):
        return f"{self.artist.strip().casefold()}|{self.title.strip().casefold()}"

    @property
    def text(self):
        return f"{self.artist} - {self.title}" if self.artist else self.title


@dataclass
class NowPlaying:
    track: Track = field(default_factory=Track)
    history: list = field(default_factory=list)
    listeners: str = ""
    quality: str = ""


def _dict(value):
    return value if isinstance(value, dict) else {}


def _list(value):
    return value if isinstance(value, list) else []


def _text(value):
    """Texto de una sola línea y de largo acotado (los metadatos vienen de afuera)."""
    if not isinstance(value, (str, int, float)):
        return ""
    return " ".join(str(value).split())[:300]


def _track(entry):
    entry = _dict(entry)
    song = _dict(entry.get("song")) or entry
    art = ""
    for source in (song, entry):
        for key in ("art", "cover", "image", "artwork"):
            value = source.get(key)
            if not art and isinstance(value, str) and value.startswith(("http://", "https://")):
                art = value
    return Track(_text(song.get("title") or song.get("text")), _text(song.get("artist")), art)


def parse(data):
    """Acepta el formato AzuraCast (now_playing/song_history) y el propio (actual/historial)."""
    data = _dict(data)
    azura = isinstance(data.get("now_playing"), dict)
    current = _track(data["now_playing"] if azura else data.get("actual"))
    if not azura and not current.art:
        current = Track(current.title, current.artist, _track(data).art)
    history = [_track(e) for e in _list(data.get("song_history" if azura else "historial"))]
    history = [t for t in history if t.title][:HISTORY_LEN]

    listeners = data.get("listeners")
    if isinstance(listeners, dict):
        value = listeners.get("current")
        listeners = listeners.get("total") if value is None else value
    if listeners is None:
        listeners = data.get("oyentes")

    mounts = _list(_dict(data.get("station")).get("mounts")) or _list(data.get("mounts"))
    mount = _dict(mounts[0]) if mounts else {}
    codec = _text(mount.get("format") or mount.get("codec") or data.get("codec") or data.get("format")).upper()
    bitrate = _text(mount.get("bitrate") or data.get("bitrate"))
    if bitrate and "kbps" not in bitrate.lower():
        bitrate += " kbps"
    return NowPlaying(current, history, _text(listeners), " ".join(p for p in (codec, bitrate) if p))


def cache_file(url):
    return CACHE_DIR / (hashlib.sha256(url.encode("utf-8")).hexdigest() + ".img")


def prune_cache():
    try:
        files = sorted(CACHE_DIR.glob("*.img"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in files[MAX_DISK_COVERS:]:
            old.unlink()
    except OSError:
        pass


def _get(url, limit, accept="*/*"):
    headers = {"User-Agent": f"IndiePopRadioDesktop/{APP_VERSION}", "Accept": accept, "Cache-Control": "no-cache"}
    with urlopen(Request(url, headers=headers), timeout=8) as response:
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError("respuesta demasiado grande")
    return body


def load_image(url):
    """Devuelve un QImage desde caché o red; None si no es una imagen válida."""
    path = cache_file(url)
    try:
        blob = path.read_bytes() if path.is_file() else None
        fresh = blob is None
        if fresh:
            blob = _get(url, MAX_IMAGE)
        image = QImage.fromData(blob)
        if image.isNull():
            return None
        if fresh:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(blob)
            tmp.replace(path)
        return image
    except Exception:
        return None


class Feed(QObject):
    """Consulta en un hilo aparte. Las señales llegan al hilo de la interfaz."""

    updated = Signal(object)
    failed = Signal()
    artReady = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._busy = threading.Lock()
        self._have = set()

    def refresh(self):
        if self._busy.acquire(blocking=False):
            # hilo "daemon": cerrar la app nunca espera a la red
            threading.Thread(target=self._run, daemon=True).start()

    def forget(self, urls):
        self._have.difference_update(urls)

    def _run(self):
        try:
            now = parse(json.loads(_get(NOW_PLAYING_URL, MAX_JSON, "application/json").decode("utf-8", "replace")))
            if not now.track.title:
                raise ValueError("sin datos del tema")
            self.updated.emit(now)
            for url in dict.fromkeys(t.art for t in [now.track, *now.history] if t.art):
                if url not in self._have:
                    image = load_image(url)
                    if image is not None:
                        self._have.add(url)
                        self.artReady.emit(url, image)
        except RuntimeError:  # la ventana ya se cerró
            pass
        except Exception:
            try:
                self.failed.emit()
            except RuntimeError:
                pass
        finally:
            self._busy.release()
