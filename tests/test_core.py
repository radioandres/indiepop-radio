import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from indiepop import api, i18n  # noqa: E402
from indiepop.favorites import Favorites  # noqa: E402


class ParseTest(unittest.TestCase):
    def test_azuracast(self):
        now = api.parse({"now_playing": {"song": {"title": "A", "artist": "B", "art": "https://x/a.jpg"}},
                         "song_history": [{"song": {"text": "C"}}, None],
                         "listeners": {"current": 0}, "station": {"mounts": [{"format": "mp3", "bitrate": 192}]}})
        self.assertEqual((now.track.title, now.track.artist, now.listeners, now.quality), ("A", "B", "0", "MP3 192 kbps"))
        self.assertEqual([t.title for t in now.history], ["C"])

    def test_own_format(self):
        now = api.parse({"actual": {"title": "A"}, "art": "https://x/a.jpg", "historial": [{"title": "Z"}], "oyentes": 4})
        self.assertEqual((now.track.art, now.history[0].title, now.listeners), ("https://x/a.jpg", "Z", "4"))

    def test_garbage(self):
        for data in (None, [], "x", {"now_playing": {"song": 3}}, {"actual": [], "historial": 5, "mounts": [1]}):
            self.assertEqual(api.parse(data).track.title, "")

    def test_rejects_local_art_and_newlines(self):
        track = api.parse({"actual": {"title": "a\nb", "art": "file:///etc/passwd"}}).track
        self.assertEqual((track.title, track.art), ("a b", ""))


class FavoritesTest(unittest.TestCase):
    def test_roundtrip_and_damaged_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f.json"
            track = api.Track("Título", "Artista")
            Favorites(path).toggle(track)
            self.assertIn(track, Favorites(path))
            self.assertEqual(Favorites(path).export_text(), "Artista - Título\n")
            Favorites(path).toggle(track)
            self.assertNotIn(track, Favorites(path))
            path.write_text("roto")
            self.assertEqual(Favorites(path).items, [])
            self.assertTrue(path.with_suffix(".bak").exists())


class TextsTest(unittest.TestCase):
    def test_languages_match(self):
        self.assertEqual(set(i18n.STRINGS["es"]), set(i18n.STRINGS["en"]))


if __name__ == "__main__":
    unittest.main()
