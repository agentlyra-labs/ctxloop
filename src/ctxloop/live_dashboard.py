"""Loopback-only live memory console using the standalone protocol."""
import json
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from ctxloop.memory_client import MemoryClient

READ = {"assessments", "stats", "list", "search", "retrieve", "get", "proposals", "proposal", "approvedSkills"}
WRITE = {"verify", "archive", "propose", "decideProposal"}

def serve_dashboard(project, open_browser=False):
    from ctxloop.dashboard import build_html
    token = secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def send(self, status, body, kind="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body.encode() if isinstance(body, str) else body)
        def valid_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if not self.valid_host():
                return self.send(403, "{}")
            path = urlsplit(self.path).path
            if path == "/graph.html" and project.graph_html.is_file():
                return self.send(200, project.graph_html.read_bytes(), "text/html; charset=utf-8")
            if path == "/activity":
                from ctxloop.activity import recent
                return self.send(200, json.dumps(recent(project.ctxloop_dir, 100)))
            if path != "/":
                return self.send(404, "{}")
            html = build_html(project, "graph.html", include_details=True)
            return self.send(200, html.replace("</body>", CONSOLE.replace("__TOKEN__", token) + "</body>"), "text/html; charset=utf-8")
        def do_POST(self):
            if not self.valid_host() or self.path != "/memory" or self.headers.get("X-Ctxloop-Token") != token or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}":
                return self.send(403, "{}")
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 65536:
                    raise ValueError("Invalid request size")
                req = json.loads(self.rfile.read(size))
                op, params = req["operation"], req.get("params", {})
                if op not in READ | WRITE or not isinstance(params, dict):
                    raise ValueError("Unsupported operation")
                result = MemoryClient(project.root).request(op, **params)
                self.send(200, json.dumps({"result": result}))
            except Exception as exc:
                self.send(400, json.dumps({"error": str(exc)}))
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print("Live dashboard:", url, flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

CONSOLE = """<script>
(()=>{
const panel=document.getElementById('memory-explorer'); if(!panel)return;
const activity=document.createElement('div');activity.className='card';activity.innerHTML='<h2>Live Activity</h2><pre style="white-space:pre-wrap"></pre>';panel.prepend(activity);
async function refreshActivity(){try{const r=await fetch('/activity');const rows=await r.json();activity.querySelector('pre').textContent=rows.map(x=>[x.ts,x.category,x.action,x.status,x.reason||''].join(' · ')).join('\\\\n')||'No activity yet';}catch(e){activity.querySelector('pre').textContent='Activity unavailable';}}refreshActivity();setInterval(refreshActivity,2000);
const wrap=document.createElement('div');wrap.className='card';
wrap.innerHTML='<h2>Live Memory Console</h2><p>Local engine operations. Evidence is validated by Memory Engine.</p><label>Operation <select id="mem-op"></select></label><label> Parameters (JSON) <textarea id="mem-params" rows="6" style="width:100%"></textarea></label><button id="mem-run">Execute</button> <button id="mem-refresh">Refresh dashboard</button><pre id="mem-result" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>';
panel.prepend(wrap);
const templates={assessments:{limit:100},stats:{},list:{limit:100},search:{query:"",limit:100},retrieve:{query:"",context:"project",adapter:"coding"},get:{id:""},proposals:{},proposal:{id:""},approvedSkills:{context:"project"},verify:{id:"",evidence:{adapter:"coding",context:"project",test:"",evidenceId:"",result:"passed",reviewed:false}},archive:{id:""},propose:{context:"project",memoryId:""},decideProposal:{id:"",decision:"approved",evidence:{context:"project",evidenceId:"",result:"passed",reviewed:false}}};
const op=wrap.querySelector('#mem-op'), params=wrap.querySelector('#mem-params'), result=wrap.querySelector('#mem-result');
Object.keys(templates).forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=k;op.append(o)});
function reset(){params.value=JSON.stringify(templates[op.value],null,2)}op.onchange=reset;reset();
wrap.querySelector('#mem-refresh').onclick=()=>location.reload();
wrap.querySelector('#mem-run').onclick=async()=>{try{const p=JSON.parse(params.value);if(['verify','archive','propose','decideProposal'].includes(op.value)&&!confirm('Apply this operation to local memory?'))return;const r=await fetch('/memory',{method:'POST',headers:{'Content-Type':'application/json','X-Ctxloop-Token':'__TOKEN__'},body:JSON.stringify({operation:op.value,params:p})});result.textContent=JSON.stringify(await r.json(),null,2)}catch(e){result.textContent=String(e)}};
})();
</script>"""
