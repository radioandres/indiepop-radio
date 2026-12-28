"""Temas favoritos, guardados en ~/.local/share/indiepop-radio/favorites.json."""
import json
import os
from pathlib import Path

from .api import Track


def default_path():
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / "indiepop-radio" / "favorites.json"


class Favorites:
    def __init__(self, path=None):
        self.path = Path(path) if path else default_path()
        self.items = []
        try:
            for raw in json.loads(self.path.read_text("utf-8")):
                self.items.append(Track(str(raw["title"]), str(raw.get("artist", "")), str(raw.get("art", ""))))
        except FileNotFoundError:
            pass
        except Exception:
            # archivo dañado: se aparta en lugar de pisarlo
            try:
                self.path.replace(self.path.with_suffix(".bak"))
            except OSError:
                pass

    def __contains__(self, track):
        return any(t.key == track.key for t in self.items)

    def toggle(self, track):
        if track in self:
            self.items = [t for t in self.items if t.key != track.key]
        else:
            self.items.insert(0, track)
        self.save()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps([t.__dict__ for t in self.items], ensure_ascii=False, indent=1), "utf-8")
            tmp.replace(self.path)
        except OSError:
            pass

    def export_text(self):
        return "".join(t.text + "\n" for t in self.items)
