"""Live demo: paste a clinical note (or pick a sample) and get the review page. Standard library only.

    python -m onco.app                  # http://localhost:8000
    PORT=7860 python -m onco.app        # e.g. on a hosted container

GET  /          the input form
POST /assess    form field "note" -> review page for that note
POST /api       JSON {"note": "..."} -> the assessment as JSON
GET  /health    "ok"
"""
from __future__ import annotations

import html
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from .__main__ import page
from .engine import Engine
from .reader import case_from_text

MAX_CHARS = 20000
SAMPLES = Path(__file__).resolve().parents[1] / "examples"
LOCK = threading.Lock()      # the engine is not thread-safe; one assessment at a time
ENGINE: Engine | None = None

FORM = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Hoofbeats oncology demo</title>
<style>
:root{color-scheme:light dark}body{margin:0;font:16px/1.55 system-ui,sans-serif;background:light-dark(#fff,#111416);
color:light-dark(#15191c,#e6e9ea)}main{max-width:900px;margin:0 auto;padding:32px 20px}
h1{font:600 30px/1.15 Georgia,serif;margin:0 0 8px}.mute{color:light-dark(#5b6469,#9aa4a9)}
.warn{margin:16px 0;padding:10px 14px;border-left:3px solid #b5523b;background:light-dark(#f3f6f6,#181d20);font-size:14px}
textarea{width:100%;min-height:260px;font:14px/1.5 ui-monospace,monospace;padding:10px;border:1px solid #9aa4a9;
border-radius:6px;background:inherit;color:inherit}button,select{font:inherit;padding:8px 14px;border-radius:6px;
border:1px solid #9aa4a9;background:light-dark(#f3f6f6,#181d20);color:inherit;cursor:pointer}
button.go{background:#1f6f6b;color:#fff;border-color:#1f6f6b}.row{display:flex;gap:10px;flex-wrap:wrap;margin:12px 0}
</style></head><body><main>
<h1>Hoofbeats: cancer predisposition screening from a clinical note</h1>
<p class="mute">Paste a note or pick a sample. The rules reader turns the text into HPO findings; the system ranks
8,465 diseases, flags possible cancer predisposition syndromes, suggests germline genes and shows evidence
sentences that passed the grounding checks.</p>
<p class="warn">Research demo on open data. Not for clinical use. Do not enter real patient information.</p>
<form method="post" action="/assess">
<div class="row"><select id="sample" aria-label="Sample notes"><option value="">Sample notes…</option>__OPTIONS__</select></div>
<textarea name="note" id="note" maxlength="__MAX__" placeholder="Paste a de-identified or synthetic clinical note"></textarea>
<div class="row"><button class="go" type="submit">Assess note</button></div>
</form>
<script>
const S=__SAMPLES__;document.getElementById('sample').onchange=e=>{if(e.target.value)document.getElementById('note').value=S[e.target.value]};
</script></main></body></html>"""


def samples() -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(SAMPLES.glob("*.txt"))}


def form() -> str:
    s = samples()
    opts = "".join(f'<option value="{html.escape(k)}">{html.escape(k.replace("_", " "))}</option>' for k in s)
    return (FORM.replace("__OPTIONS__", opts).replace("__MAX__", str(MAX_CHARS))
            .replace("__SAMPLES__", json.dumps(s).replace("</", "<\\/")))


def assess(note: str) -> dict:
    with LOCK:
        return ENGINE.assess(case_from_text(note[:MAX_CHARS], "note", obo=str(Path(ENGINE.kb_dir, "hp.obo"))))


def review_page(result: dict) -> str:
    with tempfile.TemporaryDirectory() as d:
        out = Path(d, "review.html")
        page([result], out, "Assessment of the entered note")
        return out.read_text(encoding="utf-8")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body: str, kind="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(min(n, 4 * MAX_CHARS))

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, "ok", "text/plain")
        if self.path in ("/", "/index.html"):
            return self._send(200, form())
        self._send(404, "not found", "text/plain")

    def do_POST(self):
        try:
            if self.path == "/assess":
                note = parse_qs(self._body().decode("utf-8", "replace")).get("note", [""])[0]
                if not note.strip():
                    return self._send(400, "Enter a note first.", "text/plain")
                return self._send(200, review_page(assess(note)))
            if self.path == "/api":
                note = json.loads(self._body() or b"{}").get("note", "")
                if not note.strip():
                    return self._send(400, json.dumps({"error": "empty note"}), "application/json")
                return self._send(200, json.dumps(assess(note)), "application/json")
            self._send(404, "not found", "text/plain")
        except Exception as e:      # show a short error, never a traceback
            self._send(500, f"Could not assess this note ({type(e).__name__}).", "text/plain")

    def log_message(self, fmt, *args):     # no note text in logs
        print(f"[app] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")


def main():
    global ENGINE
    kb = os.environ.get("ONCO_KB", "data/kb")
    ENGINE = Engine(kb, os.environ.get("ONCO_LIBRARY", "data/phenopacket-store"))
    ENGINE.kb_dir = kb
    port = int(os.environ.get("PORT", "8000"))
    print(f"[app] http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
