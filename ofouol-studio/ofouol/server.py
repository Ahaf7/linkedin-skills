"""Local web interface (standard library only): edit a project, pick a theme,
run check / still / preview / render / qc, watch the log, play the result.

    python3 studio.py serve            ->  http://127.0.0.1:8765
"""
from __future__ import annotations

import json
import mimetypes
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .library import get_library
from .util import PROJECTS, ROOT, read_json, write_json

UI = ROOT / "ui" / "index.html"
JOBS: dict[str, dict] = {}
ACTIONS = {"check", "still", "preview", "render", "qc", "fetch", "subs", "done", "align", "timeline"}


def _safe_project(name: str) -> Path:
    if not name or "/" in name or ".." in name or name.startswith("."):
        raise ValueError("bad project name")
    return PROJECTS / name


def _run_job(jid, args):
    job = JOBS[jid]
    p = subprocess.Popen([sys.executable, str(ROOT / "studio.py")] + args, cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    job["pid"] = p.pid
    for line in p.stdout:
        job["log"].append(line.rstrip())
        job["log"] = job["log"][-400:]
    job["rc"] = p.wait()
    job["state"] = "done" if job["rc"] == 0 else "failed"
    job["ended"] = time.time()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode())

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in ("/", "/index.html"):
                return self._send(200, UI.read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/library":
                lib = get_library()
                s = lib.summary()
                s["brand"] = lib.brand
                reg = read_json(lib.root / "registry" / "broll.json")
                s["registry"] = {"used": reg["used"], "never": reg["never"]}
                return self._json(s)
            if u.path == "/api/projects":
                names = sorted(p.parent.name for p in PROJECTS.glob("*/project.json"))
                return self._json(names)
            if u.path == "/api/project":
                return self._json(read_json(_safe_project(q["name"]) / "project.json"))
            if u.path == "/api/outputs":
                od = _safe_project(q["name"]) / "out"
                files = sorted(str(p.relative_to(od)) for p in od.rglob("*") if p.is_file()) if od.exists() else []
                return self._json(files)
            if u.path == "/api/job":
                j = JOBS.get(q.get("id", ""))
                return self._json(j or {"state": "unknown"})
            if u.path.startswith("/files/"):
                _, _, name, rel = u.path.split("/", 3)
                base = (_safe_project(unquote(name)) / "out").resolve()
                f = (base / unquote(rel)).resolve()
                if base not in f.parents or not f.is_file():
                    return self._send(404, b"not found", "text/plain")
                return self._file(f)
            return self._send(404, b"not found", "text/plain")
        except Exception as e:  # report, keep serving
            return self._json({"error": str(e)}, 400)

    do_HEAD = do_GET

    def _file(self, f: Path):
        size = f.stat().st_size
        ctype = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):            # Safari needs ranges to play video
            a, _, b = rng[6:].partition("-")
            start = int(a) if a else 0
            end = min(int(b) if b else size - 1, size - 1)
            with open(f, "rb") as fh:
                fh.seek(start)
                data = fh.read(end - start + 1)
            return self._send(206, data, ctype, {"Content-Range": f"bytes {start}-{end}/{size}",
                                                 "Accept-Ranges": "bytes"})
        return self._send(200, f.read_bytes(), ctype, {"Accept-Ranges": "bytes"})

    def do_POST(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/api/project":
                d = _safe_project(q["name"])
                data = self._body()
                (d / "media").mkdir(parents=True, exist_ok=True)
                write_json(d / "project.json", data, indent=1)
                return self._json({"ok": True})
            if u.path == "/api/run":
                b = self._body()
                action = b.get("action")
                if action not in ACTIONS:
                    return self._json({"error": f"unknown action {action}"}, 400)
                name = b["name"]
                _safe_project(name)
                args = [action, name]
                if b.get("format") and action not in ("fetch", "done", "align"):
                    args += ["--format", b["format"]]
                if action == "still" and b.get("t"):
                    args += ["--t"] + [str(x) for x in b["t"]]
                if action in ("preview", "render"):
                    if b.get("from") not in (None, ""):
                        args += ["--from", str(b["from"])]
                    if b.get("to") not in (None, ""):
                        args += ["--to", str(b["to"])]
                jid = uuid.uuid4().hex[:10]
                JOBS[jid] = {"id": jid, "args": args, "state": "running", "log": [], "started": time.time()}
                threading.Thread(target=_run_job, args=(jid, args), daemon=True).start()
                return self._json({"id": jid})
            return self._send(404, b"not found", "text/plain")
        except Exception as e:
            return self._json({"error": str(e)}, 400)


def serve(host="127.0.0.1", port=8765):
    srv = ThreadingHTTPServer((host, port), H)
    print(f"OFOUOL Studio: http://{host}:{port}  (Ctrl+C to stop)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
