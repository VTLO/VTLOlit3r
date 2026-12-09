"""Local web server (127.0.0.1): VTLOlit3r interface. Standard library only."""
from __future__ import annotations

import base64
import io
import json
import os
import secrets
import threading
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .engine import convert
from .guide import TERMINAL
from .lint import lint_package
from .render import HOMEPAGE
from .sources import SrcFile, from_text, group_units, make_file, read_path, read_zip, scan_global
from .textutil import slugify

UI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui")
MAX_BODY = 80_000_000
DEFAULT_OUT = os.path.join("~", "VTLOlit3r", "sortie")


class Session:
    def __init__(self):
        self.units: dict = {}
        self.n = 0
        self.lock = threading.Lock()

    def add(self, files: list, origin: str = "") -> list:
        added = []
        with self.lock:
            for u in group_units(files, origin):
                self.n += 1
                u.id = f"u{self.n}"
                self.units[u.id] = u
                added.append(u.id)
        return added

    def public(self) -> dict:
        return {"units": [u.public() for u in self.units.values()], "version": __version__,
                "home": os.path.expanduser("~"), "out": os.path.expanduser(DEFAULT_OUT), "homepage": HOMEPAGE}


def make_handler(session: Session, token: str, stop: threading.Event):
    class H(BaseHTTPRequestHandler):
        server_version = "VTLOlit3r"

        def log_message(self, *a):  # silencieux
            pass

        def _send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, obj, code: int = 200):
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        def _authed(self) -> bool:
            host = (self.headers.get("Host") or "").split(":")[0]
            return self.headers.get("X-Token") == token and host in ("127.0.0.1", "localhost")

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/index.html"):
                host = (self.headers.get("Host") or "").split(":")[0]
                if host not in ("127.0.0.1", "localhost"):
                    return self._send(403, b"Forbidden", "text/plain")
                with open(os.path.join(UI_DIR, "index.html"), "rb") as fh:
                    html = fh.read().replace(b"__TOKEN__", token.encode())
                return self._send(200, html, "text/html; charset=utf-8")
            if u.path == "/banner.svg":
                with open(os.path.join(UI_DIR, "banner.svg"), "rb") as fh:
                    return self._send(200, fh.read(), "image/svg+xml")
            if not self._authed():
                return self._json({"error": "unauthorized"}, 403)
            if u.path == "/api/state":
                return self._json(session.public())
            if u.path == "/api/ls":
                return self._json(self._ls(parse_qs(u.query).get("path", [""])[0]))
            self._json({"error": "not found"}, 404)

        def do_POST(self):
            if not self._authed():
                return self._json({"error": "unauthorized"}, 403)
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._json({"error": "request too large"}, 413)
            try:
                data = json.loads(self.rfile.read(n) or b"{}")
                path = urlparse(self.path).path
                fn = {
                    "/api/add": self._add, "/api/remove": self._remove, "/api/clear": self._clear,
                    "/api/convert": self._convert, "/api/lint": self._lint, "/api/save": self._save,
                    "/api/quit": self._quit, "/api/zip": self._zip,
                }.get(path)
                if not fn:
                    return self._json({"error": "not found"}, 404)
                self._json(fn(data))
            except Exception as e:  # readable message for the UI
                self._json({"error": str(e) or e.__class__.__name__}, 400)

        # ----- actions -----
        def _ls(self, p: str) -> dict:
            p = os.path.abspath(os.path.expanduser(p or "~"))
            if os.path.isfile(p):
                p = os.path.dirname(p)
            entries = []
            try:
                for name in sorted(os.listdir(p), key=str.lower):
                    full = os.path.join(p, name)
                    isdir = os.path.isdir(full)
                    if name.startswith(".") and name not in (".agy", ".gemini", ".codex", ".agents", ".agent", ".antigravity"):
                        continue
                    entries.append({"name": name, "dir": isdir, "size": 0 if isdir else os.path.getsize(full)})
            except OSError as e:
                raise ValueError(f"Cannot read: {e.strerror}")
            entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
            return {"path": p, "parent": os.path.dirname(p), "entries": entries[:800]}

        def _add(self, d: dict) -> dict:
            kind = d.get("kind")
            added = []
            if kind == "files":
                files = []
                for it in d.get("files", []):
                    f = make_file(it.get("path", ""), (it.get("text") or "").encode("utf-8"))
                    if f:
                        files.append(f)
                if not files:
                    raise ValueError("No usable text file in the selection")
                added = session.add(files, d.get("origin", ""))
            elif kind == "zip":
                name = os.path.splitext(d.get("name") or "archive")[0]
                files = read_zip(base64.b64decode(d.get("b64", "")), prefix=name)
                if not files:
                    raise ValueError("Archive is empty or has no text file")
                added = session.add(files, name)
            elif kind == "path":
                p = (d.get("path") or "").strip().strip('"')
                if not p:
                    raise ValueError("Empty path")
                files = read_path(p)
                if not files:
                    raise ValueError("No usable file in this path")
                added = session.add(files, os.path.basename(os.path.abspath(os.path.expanduser(p))))
            elif kind == "text":
                text = d.get("text") or ""
                if not text.strip():
                    raise ValueError("Empty text")
                added = session.add(from_text((d.get("name") or "texte-colle").strip(), text), "texte-colle")
            elif kind == "scan":
                for p in scan_global():
                    try:
                        added += session.add(read_path(p), os.path.basename(p))
                    except Exception:
                        pass
                if not added:
                    raise ValueError("No skill found in the usual locations (~/.agy, ~/.gemini, ~/.codex…; add more with VTLOLIT3R_SCAN_DIRS)")
            else:
                raise ValueError("Unknown source type")
            st = session.public()
            st["added"] = added
            return st

        def _remove(self, d: dict) -> dict:
            session.units.pop(d.get("id"), None)
            return session.public()

        def _clear(self, d: dict) -> dict:
            session.units.clear()
            return session.public()

        def _convert(self, d: dict) -> dict:
            ids = d.get("ids") or []
            units = [session.units[i] for i in ids if i in session.units]
            return convert(units, exclude=d.get("exclude") or {}, name=d.get("name", ""),
                           description=d.get("description", ""), lang=d.get("lang", "en"),
                           budget=int(d.get("budget") or 0), code=d.get("code", "auto"),
                           homepage=d.get("homepage", HOMEPAGE), runtime=d.get("runtime", "text"),
                           intents=tuple(d.get("intents") or ()))

        def _lint(self, d: dict) -> dict:
            files = dict(d.get("files") or {})
            files["SKILL.md"] = d.get("text", "")
            return {"lint": lint_package(files, folder=d.get("name", ""), budget=int(d.get("budget") or 0))}

        def _save(self, d: dict) -> dict:
            name = slugify(d.get("name", ""))
            text = d.get("text", "")
            if not text.startswith("---"):
                raise ValueError("Invalid content")
            out = os.path.abspath(os.path.expanduser(d.get("outdir") or DEFAULT_OUT))
            folder = os.path.join(out, name)
            files = dict(d.get("files") or {})
            files["SKILL.md"] = text
            for rel, content in files.items():
                parts = [p for p in rel.split("/") if p and p != ".."]
                if not parts or parts[-1].startswith("."):
                    continue
                dest = os.path.join(folder, *parts)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content)
            if "scripts/index.html" in files:
                open(os.path.join(out, ".nojekyll"), "a").close()
            return {"saved": os.path.join(folder, "SKILL.md"), "folder": folder, "count": len(files)}

        def _zip(self, d: dict) -> dict:
            name = slugify(d.get("name", ""))
            files = dict(d.get("files") or {})
            files["SKILL.md"] = d.get("text", "")
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for rel, content in files.items():
                    parts = [p for p in rel.split("/") if p and p != ".."]
                    if parts:
                        z.writestr(name + "/" + "/".join(parts), content)
            return {"b64": base64.b64encode(buf.getvalue()).decode(), "filename": name + ".zip"}

        def _quit(self, d: dict) -> dict:
            stop.set()
            return {"ok": True}

    return H


def serve(port: int = 0, open_browser: bool = True, window: bool = False, preload: list | None = None) -> None:
    session = Session()
    for p in preload or []:
        try:
            session.add(read_path(p), os.path.basename(os.path.abspath(p)))
        except Exception as e:
            print(f"! {p} : {e}")
    token = secrets.token_urlsafe(16)
    stop = threading.Event()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(session, token, stop))
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    print(f"\n  √T|o  VTLOlit3r {__version__}\n  Interface: {url}\n  (Ctrl+C to quit)\n")
    print(TERMINAL)
    if window:
        try:
            import webview  # type: ignore
            webview.create_window("VTLOlit3r", url, width=1180, height=820)
            webview.start()
            httpd.shutdown()
            return
        except ImportError:
            print("pywebview missing: opening in the browser.")
    if open_browser:
        opened = False
        try:
            opened = webbrowser.open(url)
        except Exception:
            pass
        if not opened and os.environ.get("TERMUX_VERSION"):
            os.system(f'termux-open-url "{url}" >/dev/null 2>&1')
    try:
        while not stop.is_set():
            stop.wait(0.5)
    except KeyboardInterrupt:
        pass
    httpd.shutdown()
