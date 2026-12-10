"""屎山論劍的本機圖形介面，與文字版共用存檔及計分。"""
import json
import os
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from threading import Lock
import arena

TOKEN = secrets.token_urlsafe(32)
LOCK = Lock()


def session(name):
    state = arena.load(name)
    q = arena.current(state)
    if any(x not in arena.TOPICS for x in state['questions']):
        raise ValueError('場次含有未知題號。')
    return dict(state, name=name, current=q, score=arena.score(state),
                path=str(arena.directory(name)/q) if q else None)


def action(data):
    op = data['action']
    if op == 'list':
        runs, invalid = [], []
        for p in sorted(arena.RUNS.glob('*/state.json'), key=lambda f: f.stat().st_mtime, reverse=True):
            try:
                runs.append(session(p.parent.name))
            except (OSError, KeyError, ValueError, TypeError, IndexError):
                invalid.append(p.parent.name)
        return dict(runs=runs, invalid=invalid, topics=arena.TOPICS, tiers=arena.TIERS,
                    slots=arena.SLOTS, limits=arena.LIMIT)
    name = data['name'].strip()
    if op == 'start':
        q = data.get('q')
        if q is not None and q not in arena.TOPICS:
            raise ValueError('請先選一道練習題。')
        picks = arena.parse_picks(' '.join(data.get('picks', [])))
        seed = data.get('seed', '')
        if seed and (not seed.isdecimal() or len(seed) > 12):
            raise ValueError('題組請填入 1 到 12 位數字，或留空隨機抽題。')
        arena.start(name, q=q, picks=picks, seed=int(seed) if seed else None)
    else:
        state = session(name)
        if not state['current'] or (data['q'], data['attempt']) != (state['current'], len(state['history'])):
            raise ValueError('場次進度已變更，請重新整理後再試。')
        if op == 'folder':
            arena.prepare(name, state)
            os.startfile(state['path'])
        elif op in ('submit', 'skip'):
            arena.submit(name, skip=op == 'skip')
        else:
            raise ValueError('未知的操作。')
    return session(name)


class LocalServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind='application/json', code=200):
        if kind == 'application/json':
            body = json.dumps(body, ensure_ascii=False)
        raw = body.encode('utf8')
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        assets = {'/': ('index.html', 'text/html'), '/ui.css': ('ui.css', 'text/css'),
                  '/ui.js': ('ui.js', 'text/javascript')}
        if self.path not in assets or self.headers.get('Host') != self.server.host:
            return self.send_error(404)
        filename, kind = assets[self.path]
        self.reply((arena.ROOT/filename).read_text(encoding='utf8').replace('__KEY__', TOKEN), kind)

    def do_POST(self):
        if (self.path != '/api' or self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or self.headers.get('X-Arena') != TOKEN):
            return self.send_error(403)
        try:
            size = int(self.headers['Content-Length'])
            if not 0 < size <= 16384:
                raise ValueError('資料大小不符。')
            data = json.loads(self.rfile.read(size))
            with LOCK:
                result = action(data)
            self.reply(result)
        except (ValueError, TypeError, AttributeError, KeyError, OSError, IndexError) as exc:
            self.reply({'error': str(exc)}, code=400)


def main():
    with LocalServer(('127.0.0.1', 0), Handler) as server:
        server.host = '127.0.0.1:' + str(server.server_port)
        url = 'http://' + server.host + '/'
        print(url, flush=True)
        print('遊戲進行中請保留這個視窗。關閉視窗即可停止服務。')
        if '--no-browser' not in sys.argv:
            try:
                os.startfile('microsoft-edge:' + url)
            except (AttributeError, OSError):
                webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
