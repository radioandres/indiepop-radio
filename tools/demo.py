"""Arranca la app contra una radio simulada local (solo para desarrollo y capturas)."""
import http.server, json, os, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import indiepop

W = Path(os.environ["DEMO_DIR"])
TRACKS = [("Tema de ejemplo con un nombre bastante largo", "Artista de Muestra"), ("Canción Demo Dos", "Los Ejemplos"),
          ("Tercera Prueba", "La Maqueta"), ("Cuarta", "Dúo Ficticio"), ("Quinta Muestra", "Banda Modelo"),
          ("Sexta", "Proyecto Test")]
BLOCK = set()


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        base = f"http://127.0.0.1:{PORT}"
        if self.path == "/api":
            songs = [{"song": {"title": t, "artist": a, "art": f"{base}/art{i}.png"}} for i, (t, a) in enumerate(TRACKS)]
            body = json.dumps({"now_playing": songs[0], "song_history": songs[1:], "listeners": {"current": 27},
                               "station": {"mounts": [{"format": "mp3", "bitrate": 192}]}}).encode()
        elif self.path.startswith("/art"):
            body = (W / self.path[1:]).read_bytes()
        elif self.path == "/stream" and "stream" not in BLOCK:
            self.send_response(200); self.send_header("Content-Type", "audio/mpeg"); self.end_headers()
            data = (W / "tone.mp3").read_bytes()
            try:
                self.wfile.write(data[:64000])
                for i in range(64000, len(data), 4000):
                    if "stream" in BLOCK: return
                    self.wfile.write(data[i:i + 4000]); time.sleep(0.25)
            except OSError:
                pass
            return
        else:
            self.send_error(503); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
PORT = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()
indiepop.NOW_PLAYING_URL = f"http://127.0.0.1:{PORT}/api"
indiepop.STREAM_URLS = (f"http://127.0.0.1:{PORT}/stream",)
