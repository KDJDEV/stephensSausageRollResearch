"""Local development server. No third-party Python packages needed."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, webbrowser, threading
from sim.catalogue import menuPaths
from sim.bridge import dispatch

root = Path(__file__).resolve().parent


def catalogue():
    return {
        "replays": [
            json.loads(p.read_text()) for p in sorted((root / "replays").glob("*.json"))
        ],
        "levels": [
            json.loads(p.read_text(encoding="utf8"))
            for p in menuPaths()
        ],
        "refs": json.loads((root / "reference/index.json").read_text()),
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(root), **kwargs)

    def send(self, data, code=200):
        raw = data.encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/":
            self.path = "/web/index.html"
        if self.path == "/catalogue":
            self.send(json.dumps(catalogue()))
        else:
            super().do_GET()

    def do_POST(self):
        if (
            self.path != "/step"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send_error(400)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n < 1000000:
                raise ValueError("Invalid size")
            self.send(dispatch(self.rfile.read(n)))
        except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            self.send(json.dumps({"error": str(exc)}), 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{httpd.server_port}/"
    print("Grill Lab •", url, flush=True)
    if args.open:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    httpd.serve_forever()
