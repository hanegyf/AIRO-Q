"""Local web server of the AIRO-Q routing prototype: JSON API over a Store plus the static front end."""
import argparse
import json
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
REPO_ROOT = os.path.dirname(HERE)
MAX_UPLOAD = 200 * 1024 * 1024
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".svg": "image/svg+xml", ".json": "application/json; charset=utf-8", ".png": "image/png", ".woff2": "font/woff2", ".ico": "image/x-icon",
         ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8"}


def static_path(url_path):
    # Map a URL path to a file inside STATIC, or None; realpath blocks "..", encoded dots and symlinks out of STATIC.
    rel = urllib.parse.unquote(url_path).lstrip("/") or "index.html"
    if "\x00" in rel:
        return None
    root = os.path.realpath(STATIC)
    full = os.path.realpath(os.path.join(root, rel))
    if not full.startswith(root + os.sep) or not os.path.isfile(full):
        return None
    return full


class Handler(BaseHTTPRequestHandler):
    server_version = "AIRO-Q-prototype/1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if getattr(self.server, "verbose", True):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send_body(self, code, body, ctype, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, code, obj):
        self.send_body(code, json.dumps(obj, allow_nan=False).encode("utf-8"), "application/json; charset=utf-8")

    def send_error_json(self, code, msg):
        self.send_json(code, {"error": msg})

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        path = parts.path
        try:
            if path.startswith("/api/"):
                self.api_get(path, urllib.parse.parse_qs(parts.query))
            else:
                self.serve_static(path)
        except Exception as e:  # contract: any other exception is a 500 with the message
            self.send_error_json(500, str(e))

    def do_POST(self):
        path = urllib.parse.urlsplit(self.path).path
        try:
            if path != "/api/upload":
                self.send_error_json(404, "unknown path: " + path)
                return
            self.upload()
        except Exception as e:
            self.send_error_json(500, str(e))

    def serve_static(self, path):
        full = static_path(path)
        if full is None:
            self.send_error_json(404, "not found: " + path)
            return
        with open(full, "rb") as f:
            body = f.read()
        ctype = TYPES.get(os.path.splitext(full)[1].lower(), "application/octet-stream")
        self.send_body(200, body, ctype)

    def api_get(self, path, query):
        store = self.server.store
        segs = [urllib.parse.unquote(s) for s in path.split("/")[2:]]
        if segs == ["meta"]:
            self.send_json(200, store.meta())
        elif segs == ["datasets"]:
            self.send_json(200, store.list_datasets())
        elif len(segs) == 3 and segs[0] == "datasets" and segs[2] in ("summary", "regions", "export.csv"):
            ds_id = segs[1]
            try:
                if segs[2] == "summary":
                    self.send_json(200, store.summary(ds_id))
                elif segs[2] == "regions":
                    self.send_json(200, store.regions(ds_id))
                else:
                    raw = ",".join(query.get("ids", []))
                    ids = [s.strip() for s in raw.split(",") if s.strip()] if "ids" in query else None
                    text = store.export_csv(ds_id, ids)
                    name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in ds_id) + "-regions.csv"
                    self.send_body(200, text.encode("utf-8"), "text/csv; charset=utf-8", {"Content-Disposition": f'attachment; filename="{name}"'})
            except KeyError as e:
                self.send_error_json(404, "unknown dataset: " + str(e.args[0] if e.args else ds_id))
        else:
            self.send_error_json(404, "unknown path: " + path)

    def upload(self):
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self.send_error_json(411, "the request has no Content-Length")
            return
        if length > MAX_UPLOAD:
            self.close_connection = True  # do not read the oversized body
            self.send_error_json(413, f"the file is too large: the limit is {MAX_UPLOAD // (1024 * 1024)} MB")
            return
        data = self.rfile.read(length)
        name = urllib.parse.unquote(self.headers.get("X-Filename", "") or "upload.csv")
        try:
            self.send_json(200, self.server.store.upload(os.path.basename(name), data))
        except ValueError as e:
            self.send_error_json(400, str(e))


def make_server(store, host="127.0.0.1", port=8000):
    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    srv.store = store
    srv.verbose = False
    return srv


def main():
    ap = argparse.ArgumentParser(description="AIRO-Q routing prototype web server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--root", default=REPO_ROOT, help="repository root (default: the parent of prototype/)")
    ap.add_argument("--ho7-dir", default=None, help="directory with the HO7-new files (default: data/v7/ or AIROQ_HO7_DIR)")
    args = ap.parse_args()
    if REPO_ROOT not in sys.path:
        sys.path.insert(0, REPO_ROOT)  # so that "python3 prototype/server.py" finds the prototype package
    from prototype.engine import Store
    store = Store(root=args.root, ho7_dir=args.ho7_dir)
    srv = make_server(store, args.host, args.port)
    print(f"AIRO-Q prototype: http://{args.host}:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
