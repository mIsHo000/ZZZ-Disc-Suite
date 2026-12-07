"""Private browser UI: loopback only, secret per-session URL, no arbitrary file access."""
import json, secrets, threading
import icon_theme
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from suite_storage import ASSETS, PROJECTS, EXPORTS, STATE, atomic_write

LIMIT = 64 * 1024 * 1024
NAMES = {'zzz_disc_decisions.json': 'ZZZ-DISC-DECISIONS', 'zzz_inventory.json': 'ZOD',
         'zzz_disc_project.json': 'ZZZ-DISC-PROJECT', 'zzz_disc_results.csv': None}

class ManagerServer:
    def __init__(self, html=ASSETS/'manager.html', projects=PROJECTS, exports=EXPORTS):
        self.html=Path(html); self.projects=Path(projects); self.exports=Path(exports)
        self.state=self.projects/'autosave.json'; self.token=secrets.token_urlsafe(32); self.lock=threading.Lock()
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def reply(self,status,body=b'',content='application/json; charset=utf-8'):
                self.send_response(status); self.send_header('Content-Type',content)
                self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store')
                self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('X-Frame-Options','DENY'); self.end_headers(); self.wfile.write(body)
            def error(self,status,message): self.reply(status,json.dumps({'error':message}).encode())
            def authorized(self,post=False):
                if self.headers.get('Host')!=owner.host or not self.path.startswith('/'+owner.token+'/'):
                    self.error(404,'Not found'); return False
                if post and (self.headers.get('Origin')!=owner.origin or self.headers.get('X-ZZZ-Local')!='1'):
                    self.error(403,'Invalid request origin'); return False
                return True
            def do_GET(self):
                if not self.authorized(): return
                route=self.path[len(owner.token)+2:]
                try:
                    if route=='': self.reply(200,icon_theme.themed_html(owner.html.read_bytes(),icon_theme.selected()),'text/html; charset=utf-8')
                    elif route=='api/state':
                        with owner.lock: data=owner.state.read_bytes() if owner.state.exists() else b'null'
                        self.reply(200,data)
                    else: self.error(404,'Not found')
                except OSError as e: self.error(500,str(e))
            def do_POST(self):
                if not self.authorized(True): return
                route=self.path[len(owner.token)+2:]
                if route!='api/state' and not (route.startswith('api/export/') and route[11:] in NAMES):
                    self.error(404,'Not found'); return
                try:
                    n=int(self.headers.get('Content-Length','-1'))
                    if not 0<=n<=LIMIT: self.error(413,'File too large or invalid length'); return
                    data=self.rfile.read(n)
                    if len(data)!=n: raise ValueError('Incomplete body')
                    if route=='api/state':
                        obj=json.loads(data)
                        if not isinstance(obj,dict) or not all(isinstance(obj.get(k),list) for k in ('discs','presets','rules')): raise ValueError('Invalid project state')
                        path=owner.state
                    else:
                        name=route[11:]; fmt=NAMES[name]
                        if fmt:
                            obj=json.loads(data)
                            if not isinstance(obj,dict) or obj.get('format')!=fmt: raise ValueError('Unexpected export format')
                        else: data.decode('utf-8-sig')
                        if name=='zzz_disc_project.json':
                            stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f');path=owner.projects/f'zzz_disc_project_{stamp}.json'
                        else: path=owner.exports/name
                    with owner.lock: atomic_write(path,data)
                    self.reply(200,json.dumps({'path':str(path)}).encode())
                except (ValueError,TypeError) as e: self.error(400,str(e))
                except OSError as e: self.error(500,str(e))
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.host=f'127.0.0.1:{self.server.server_port}'; self.origin='http://'+self.host
        self.url=f'{self.origin}/{self.token}/'
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start()
    def close(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=2)
