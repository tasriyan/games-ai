"""
Serves three_lies/ on this computer while pictures are drawn, and keeps the light that render.html hands over.

    python three_lies/art/serve.py [--port 8801] [--out three_lies/art/light]

    http://127.0.0.1:8801/art/look.html?night=1        the view from the window
    http://127.0.0.1:8801/art/render.html?...          the pictures: see jobs.py
"""
import argparse
import functools
import http.server
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    out = HERE / "light"
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".glsl": "text/plain; charset=utf-8"}

    def do_POST(self):
        found = re.fullmatch(r"/art/save/([A-Za-z0-9_.-]+\.f32)", self.path)
        size = int(self.headers.get("Content-Length") or 0)
        if self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}"):       # only the renderer hands anything over, no other page
            self.send_error(403)
            return
        if not found or not 0 < size < 200_000_000:
            self.send_error(400)
            return
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / found.group(1)).write_bytes(self.rfile.read(size))
        self.send_response(204)
        self.end_headers()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8801)
    parser.add_argument("--out", default=str(HERE / "light"))
    args = parser.parse_args()
    Handler.out = pathlib.Path(args.out)
    print(f"http://127.0.0.1:{args.port}/art/look.html", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", args.port), functools.partial(Handler, directory=str(HERE.parent))).serve_forever()
