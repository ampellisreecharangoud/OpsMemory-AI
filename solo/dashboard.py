"""Single-user local dashboard. Run separately from the terminal demo."""
import json
import sys
import webbrowser
from getpass import getpass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.error import HTTPError
import app
from report import render

HOST = '127.0.0.1'
PORT = 8765
ADDRESS = f'{HOST}:{PORT}'
ORIGIN = 'http://' + ADDRESS

class InputError(Exception):
    pass

class Store:
    def __init__(self, key, root=app.ROOT):
        self.key = key
        self.path = root / ('cloud.json' if key else 'offline.json')
        self.mode = 'Hindsight Cloud' if key else 'Offline · keyword matching only'
        self.lock = Lock()

    def records(self):
        return json.loads(self.path.read_text()) if self.path.exists() else []

    def update(self, path, data):
        path = path.removeprefix('/api')
        def field(name, limit=1000):
            value = data.get(name)
            if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
                raise InputError('Check the field '+name+'.')
            return value.strip()
        if not isinstance(data, dict):
            raise InputError('Invalid submission.')
        with self.lock:
            rows = self.records()
            if path == '/analyse':
                item = app.analyse(self.key, field('incident', 2000), rows)
                rows.append(item)
            elif path == '/outcome':
                ticket = field('ticket')
                item = next((r for r in rows if r['id']==ticket), None)
                if not item or item.get('record'):
                    raise InputError('This ticket is unavailable or already updated. Reload the dashboard.')
                status = field('outcome')
                if status not in ('resolved','partial','failed') or data.get('confirm') is not True:
                    raise InputError('Check the outcome and confirm before saving.')
                app.resolve(self.key, item, field('cause'), field('fix'), status)
            else:
                raise InputError('Unknown action.')
            temp = self.path.with_suffix('.web.tmp')
            temp.write_text(json.dumps(rows,indent=2))
            temp.replace(self.path)
            return {'records':rows,'id':item['id']}

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, payload, html=False):
        body = (payload if html else json.dumps(payload)).encode()
        self.send_response(code)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host')!=ADDRESS or self.path!='/':
            return self.reply(404,{})
        store=self.server.store
        page=render(store.records(),store.mode)
        self.reply(200,page.replace('<head>','<head><meta name="ops-live" content="1">',1),True)

    def do_POST(self):
        if (self.headers.get('Host')!=ADDRESS or self.headers.get('Origin')!=ORIGIN
            or self.headers.get_content_type()!='application/json'):
            return self.reply(403,{'error':'Reopen the dashboard at '+ORIGIN})
        length=self.headers.get('Content-Length','')
        if not length.isdecimal() or len(length)>5 or not 0<int(length)<=16000:
            return self.reply(413,{'error':'Check the submission size.'})
        try:
            result=self.server.store.update(self.path,json.loads(self.rfile.read(int(length))))
        except InputError as e:
            return self.reply(400,{'error':str(e)})
        except HTTPError as e:
            return self.reply(502,{'error':f'Hindsight returned HTTP {e.code}. Check key permissions, bank and credits.'})
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            return self.reply(502,{'error':'Update unconfirmed. Check the connection, bank and local history before retrying.'})
        self.reply(200,result)

if __name__=='__main__':
    try:
        with ThreadingHTTPServer((HOST,PORT),Handler) as server:
            server.daemon_threads=False
            key=''
            if '--cloud' in sys.argv:
                key=getpass('Hindsight API key (hidden): ').strip()
                if not key: raise SystemExit('No key entered.')
            server.store=Store(key)
            print(server.store.mode, ORIGIN, '— keep this terminal open. Stop with Control+C.')
            webbrowser.open(ORIGIN+'/#review')
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as error:
        raise SystemExit(f'Cannot start {ORIGIN}: {error}')
