"""Tes identitas visual: logo asli, maskot Cungpruy, dan aset statis.

Memastikan redesign tidak merusak fitur: setiap halaman tetap dirender (200),
widget Cungpruy muncul tepat satu kali, dan pesan maskot tidak membocorkan data.
"""
import re
import tempfile
import threading
import unittest
from collections import Counter
from datetime import date, timedelta
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, build_opener

import ui
import workspace
from web_workspace import Handler

LOGO = '/static/Anti%20Matil%20Cat%20Logo%20(2).png'


class CungpruyComponents(unittest.TestCase):
    def test_mini_cat_has_no_ids(self):
        html = ui.cat_mini('happy')
        self.assertNotIn('id=', html)
        self.assertIn('expr-happy', html)
        self.assertEqual(html.count('class="cat-pupil"'), 2)

    def test_widget_keeps_original_hooks_for_mascot_js(self):
        html = ui.mascot_widget()
        for hook in ('cat-mascot', 'cat-avatar-btn', 'cat-bubble', 'cat-msg', 'cat-pet-btn', 'cat-tip-btn',
                     'cat-close-btn', 'cat-pet-count', 'cat-particles', 'cat-pupil-l', 'cat-pupil-r',
                     'cat-rename-btn', 'cat-rename-form', 'cat-rename-input', 'cat-name-label'):
            self.assertIn(f'id="{hook}"', html)
        for part in ('cat-eyes-open', 'cat-eyes-happy', 'cat-eyes-star', 'cat-eyes-shy', 'cat-eyes-grumpy', 'cat-mouth-grumpy', 'cat-tail'):
            self.assertIn(part, html)

    def test_widget_custom_cat_name_is_escaped(self):
        html = ui.mascot_widget(cat_name='<Mochi>', cat_color='tuxedo', csrf='tok')
        self.assertIn('&lt;Mochi&gt; &bull; PENJAGA TIM', html)
        self.assertNotIn('<Mochi>', html)
        self.assertIn('action="/cat/rename"', html)
        self.assertIn('data-cat-color="tuxedo"', html)
        self.assertIn('data-cat-color-pick="tuxedo" checked', html)

    def test_cat_say_is_escaped(self):
        html = ui.cat_say(['<script>alert(1)</script>'], 'warn')
        self.assertNotIn('<script>', html)
        self.assertIn('data-cat-mood="warn"', html)
        self.assertEqual(ui.cat_say([]), '')

    def test_unknown_expression_falls_back_to_default(self):
        self.assertNotIn('expr-', ui.cat_mini('angry').split('data-base-expr')[0])


class DesignIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = workspace.DB
        workspace.DB = Path(self.tmp.name) / 'test.sqlite3'
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
        workspace.DB = self.old; self.tmp.cleanup()

    def open(self, client, path, data=None):
        with client.open(self.url + path, data) as resp:
            return resp.status, resp.headers.get('Content-Type', ''), resp.read()

    def get(self, client, path):
        status, _, body = self.open(client, path)
        self.assertEqual(status, 200, path)
        return body.decode()

    def post(self, client, path, **data):
        if path not in ('/register', '/login'):
            data['csrf'] = re.search(r'name="csrf" value="([^"]+)"', self.get(client, '/')).group(1)
        self.open(client, path, urlencode(data).encode())

    def client(self, name):
        c = build_opener(HTTPCookieProcessor(CookieJar()))
        self.post(c, '/register', name=name, email=name.lower() + '@example.test', password='password123')
        return c

    def assert_identity(self, html, path):
        self.assertEqual(html.count('id="cat-mascot"'), 1, path)
        self.assertEqual(html.count('id="cat-pupil-l"'), 1, path)
        self.assertIn(LOGO, html, path)
        self.assertIn('/static/mascot.css', html, path)
        self.assertLess(html.index('/static/app.js'), html.index('/static/mascot.js'), path)
        self.assertNotIn('fonts.googleapis.com', html, path)
        ids = Counter(re.findall(r'\sid="([^"]+)"', html))
        cat_dupes = [i for i, n in ids.items() if n > 1 and i.startswith('cat-')]
        self.assertEqual(cat_dupes, [], path)

    def test_static_assets_are_served(self):
        guest = build_opener()
        for path, kind in (('/static/mascot.js', 'javascript'), ('/static/mascot.css', 'text/css'),
                           ('/static/workspace.css', 'text/css'), ('/static/app.js', 'javascript'),
                           (LOGO, 'image/png')):
            status, ctype, body = self.open(guest, path)
            self.assertEqual(status, 200, path)
            self.assertIn(kind, ctype, path)
            self.assertTrue(body, path)

    def test_every_page_has_identity_and_cungpruy(self):
        guest = build_opener(HTTPCookieProcessor(CookieJar()))
        for path in ('/', '/login', '/register'):
            html = self.get(guest, path)
            self.assert_identity(html, path)
            self.assertIn('data-cat-mini', html, path)
        self.assertIn('hero-svg', self.get(guest, '/'))  # ilustrasi timbangan asli

        a = self.client('Alice'); b = self.client('Bob')
        # Dashboard kosong: Cungpruy muncul di empty state
        self.assertIn('class="empty"><button type="button" class="cat-mini', self.get(a, '/'))
        dt = date.today() + timedelta(days=7)
        self.post(a, '/create', title='DDP', course='Python', description='', deadline=str(dt))
        with workspace.connect() as db:
            p = db.execute("SELECT * FROM projects WHERE title='DDP'").fetchone()
            alice = workspace.project_data(db, p)['members'][0]['name']
        self.post(b, '/join', code=p['code'])
        base = f'/p/{p["id"]}'
        self.post(a, base + '/task/add', title='Coding', description='', pic=alice, hours='6', difficulty='Hard', deadline=str(dt))
        self.post(a, base + '/task/add', title='Testing', description='', pic=alice, hours='4', difficulty='Hard', deadline=str(dt))

        pages = ['/', '/projects', '/my-tasks', '/calendar', '/settings', base] + [
            f'{base}/{tab}' for tab in ('tasks', 'fairness', 'barter', 'schedule', 'review', 'team', 'discussion', 'activity')]
        for path in pages:
            self.assert_identity(self.get(a, path), path)

        tasks = self.get(a, base + '/tasks')
        self.assertIn('task-card is-mine st-todo', tasks)
        fairness = self.get(a, base + '/fairness')
        self.assertIn('data-cat-say=', fairness)
        self.assertIn('Fairness Index', re.search(r'data-cat-say="([^"]*)"', fairness).group(1))
        self.assertIn('fair-cat', fairness)
        self.assertIn('data-cat-say=', self.get(a, base + '/schedule'))

    def test_error_page_has_cungpruy(self):
        a = self.client('Alice')
        with self.assertRaises(Exception) as err:
            self.get(a, '/p/999')
        body = err.exception.read().decode(); err.exception.close()
        self.assertIn('error-page', body)
        self.assertIn('cat-mini expr-shy', body)


if __name__ == '__main__':
    unittest.main()
