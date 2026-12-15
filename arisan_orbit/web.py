"""Zero-dependency dashboard: python3 -m arisan_orbit serve --port 8765"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from .cli import demo_group
from .core import split_payout, xlm_to_stroops


def demo_payload() -> dict:
    group = demo_group()
    return {
        "group": group.name,
        "members": [m.name for m in group.members],
        "contribution_xlm": group.contribution_xlm,
        "schedule": group.schedule(),
        "creator_split_100_xlm": split_payout(
            xlm_to_stroops("100"),
            [("creator", 7000), ("editor", 2000), ("community-pot", 1000)]),
    }


_PAGE = """<!doctype html><meta charset=utf-8><title>ArisanOrbit</title>
<style>body{font-family:system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.4rem}</style>
<h1>ArisanOrbit</h1><p>Transparent rotating savings (arisan) + creator splits
on Stellar testnet. Verifiable draw, exact stroop math, agent guardrails.</p>
<div id=app>Loading…</div><script>
fetch('/api/demo').then(r=>r.json()).then(d=>{
 let h=`<h2>${d.group}</h2><p>${d.members.join(', ')} — ${d.contribution_xlm} XLM each</p><table>
 <tr><th>Round<th>Due<th>Recipient<th>Pot (XLM)<th>Memo</tr>`;
 for(const r of d.schedule) h+=`<tr><td>${r.round}<td>${r.due_date}<td>${r.recipient_name}<td>${r.pot_xlm}<td>${r.memo}</tr>`;
 h+='</table><h2>Creator split of 100 XLM</h2><ul>';
 for(const p of d.creator_split_100_xlm) h+=`<li>${p.label}: ${p.xlm} XLM (${p.bps/100}%)</li>`;
 document.getElementById('app').innerHTML=h+'</ul>';});
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if self.path == "/api/demo":
            body, ctype = json.dumps(demo_payload()).encode(), "application/json"
        elif self.path in ("/", "/index.html"):
            body, ctype = _PAGE.encode(), "text/html; charset=utf-8"
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep demo output clean
        pass


def serve(port: int = 8765) -> None:
    print(f"ArisanOrbit dashboard: http://127.0.0.1:{port}  (Ctrl-C to stop)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
