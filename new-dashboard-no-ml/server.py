"""Varmam.Care dashboard server (no dependencies).  Run:  python server.py
- ESP32 (Wi-Fi mode) POSTs CSV lines to  http://<this-pc-ip>:5000/log
- Dashboard is served at http://localhost:5000  (needed for USB / Bluetooth browser APIs)"""
import json, os, socket, threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

LINES, COUNT, LOCK = deque(maxlen=3000), 0, threading.Lock()
HERE = os.path.dirname(os.path.abspath(__file__))

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204)
        for k, v in (("Access-Control-Allow-Origin", "*"), ("Access-Control-Allow-Headers", "*"), ("Access-Control-Allow-Methods", "GET,POST")):
            self.send_header(k, v)
        self.end_headers()
    def do_POST(self):
        global COUNT
        if urlparse(self.path).path != "/log": return self._send(404, "{}")
        n = int(self.headers.get("Content-Length", 0))
        line = self.rfile.read(n).decode(errors="ignore").strip()
        with LOCK:
            COUNT += 1; LINES.append((COUNT, line))
        self._send(200, '{"ok":true}')
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/lines":
            a = parse_qs(u.query).get("after", [None])[0]
            with LOCK:
                out = [l for i, l in LINES if a is not None and i > int(a)]
                last = COUNT
            return self._send(200, json.dumps({"last": last, "lines": out}))
        if u.path in ("/", "/index.html", "/dashboard.html"):
            return self._send(200, open(os.path.join(HERE, "dashboard.html"), "rb").read(), "text/html; charset=utf-8")
        self._send(404, "{}")
    def log_message(self, *a): pass

if __name__ == "__main__":
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]
    except Exception: ip = "<this-pc-ip>"
    print(f"Dashboard : http://localhost:5000\nESP32 BACKEND_URL : http://{ip}:5000/log")
    ThreadingHTTPServer(("0.0.0.0", 5000), H).serve_forever()
