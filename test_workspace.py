import unittest, tempfile, threading, re
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor
from urllib.error import HTTPError
from urllib.parse import urlencode
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
from datetime import date,timedelta
import workspace
from web_workspace import Handler

class WorkspaceIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=workspace.DB; workspace.DB=Path(self.tmp.name)/'test.sqlite3'
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler); self.thread=threading.Thread(target=self.server.serve_forever,daemon=True); self.thread.start(); self.url='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); workspace.DB=self.old; self.tmp.cleanup()
    def client(self,name):
        c=build_opener(HTTPCookieProcessor(CookieJar())); self.post(c,'/register',name=name,email=name.lower()+'@example.test',password='password123'); return c
    def get(self,c,path): return c.open(self.url+path).read().decode()
    def post(self,c,path,csrf=True,**data):
        if csrf and path not in ('/register','/login'):
            data['csrf']=re.search(r'name="csrf" value="([^"]+)"',self.get(c,'/')).group(1)
        return c.open(self.url+path,urlencode(data).encode()).read().decode()
    def test_shared_workspace(self):
        a=self.client('Alice'); b=self.client('Bob'); outsider=self.client('Charlie'); dt=date.today()+timedelta(days=7); week=workspace.week_start(dt)
        self.post(a,'/create',title='DDP',course='Python',description='Team project',deadline=str(dt)); self.post(a,'/create',title='Private project',course='Math',description='',deadline=str(dt))
        with workspace.connect() as db:
            p=db.execute("SELECT * FROM projects WHERE title='DDP'").fetchone(); pid=p['id']; code=p['code']; names=workspace.project_data(db,p)['members']; alice=names[0]['name']
        base=f'/p/{pid}'; self.post(b,'/join',code=code)
        with self.assertRaises(HTTPError) as err: self.get(outsider,base+'/tasks')
        self.assertEqual(err.exception.code,404); self.assertNotIn('Private project',self.get(b,'/'))
        self.post(a,base+'/task/add',title='Coding',description='Implement',pic=alice,hours='4',difficulty='Hard',deadline=str(dt)); self.assertIn('Coding',self.get(b,base+'/tasks'))
        with workspace.connect() as db:
            p=db.execute('SELECT * FROM projects WHERE id=?',(pid,)).fetchone(); d=workspace.project_data(db,p); task=d['tasks'][0]['id']; bob=d['members'][1]['name']
        with self.assertRaises(HTTPError): self.post(b,base+'/task/status',id=task,status='Done')
        self.post(a,base+'/task/add',title='Testing',description='',pic=alice,hours='4',difficulty='Hard',deadline=str(dt)); self.assertIn('Before',self.get(a,base+'/fairness')); self.post(a,base+'/balance'); self.assertIn('Coding',self.get(b,'/my-tasks')); self.post(b,base+'/task/status',id=task,status='Done')
        # Auto-PIC chooses the lightest member (Bob, since Alice has 4h active and Bob has 0h active)
        self.post(a, base + '/task/add', title='Docs', description='', pic='__auto__', hours='2', difficulty='Easy', deadline=str(dt))
        self.assertIn('Docs', self.get(b, '/my-tasks'))
        self.assertIn('[Auto-PIC]', self.get(a, base + '/activity'))
        # Full Auto-Balance (mode=all)
        self.post(a, base + '/task/add', title='UI 1', description='', pic=alice, hours='3', difficulty='Medium', deadline=str(dt))
        self.post(a, base + '/task/add', title='UI 2', description='', pic=alice, hours='3', difficulty='Medium', deadline=str(dt))
        self.post(a, base + '/balance', mode='all')
        # Barter Tugas: Alice offers one of her active tasks to swap with Bob's active task ('Docs')
        with workspace.connect() as db:
            d_now = workspace.project_data(db, db.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone())
            a_task = next(t for t in d_now['tasks'] if t['pic'] == alice and t['status'] != 'Done')
            b_task = next(t for t in d_now['tasks'] if t['pic'] == bob and t['status'] != 'Done')
        self.post(a, base + '/barter/create', offered_task_id=a_task['id'], requested_task_id=b_task['id'], reason='Tukar sesuai keahlian')
        barter_page = self.get(b, base + '/barter')
        self.assertIn('Tukar sesuai keahlian', barter_page)
        self.assertIn('Terima &amp; tukar', barter_page)
        with workspace.connect() as db:
            d_now = workspace.project_data(db, db.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone())
            bid = d_now['barters'][0]['id']
        # Bob accepts -> PICs automatically swap & recorded in Activity Log
        self.post(b, base + '/barter/respond', id=bid, decision='accept')
        with workspace.connect() as db:
            d_after = workspace.project_data(db, db.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone())
            t_map = {t['id']: t for t in d_after['tasks']}
            self.assertEqual(t_map[a_task['id']]['pic'], bob)
            self.assertEqual(t_map[b_task['id']]['pic'], alice)
            self.assertEqual(d_after['barters'][0]['status'], 'accepted')
        self.assertIn('Barter Diterima', self.get(a, base + '/activity'))
        self.post(b,base+'/review/add',reviewee=alice,contribution=4,communication=5,punctuality=4); self.assertIn('86.6',self.get(a,base+'/review'))
        self.post(a,base+'/comment',text='Hello team'); self.assertIn('Hello team',self.get(b,base))
        act_html = self.get(a, base + '/activity')
        self.assertIn('Activity Log', act_html); self.assertIn('Buat Project', act_html); self.assertIn('Auto-Balance', act_html); self.assertIn('Tambah Tugas', act_html)
        self.post(a,'/event/add',title='Private lecture',category='Kuliah',day='0',start='08:00',end='10:00',week=str(week),recurring='1')
        self.post(a,'/calendar/confirm',week=str(week)); self.post(b,'/calendar/confirm',week=str(week)); self.assertNotIn('Private lecture',self.get(b,base+'/schedule?week='+str(week)))
        with self.assertRaises(HTTPError): self.post(a,base+'/meeting',date=str(week),start=480,duration=60)
        self.post(a,base+'/meeting',date=str(week),start=600,duration=60); self.assertIn('Rapat: DDP',self.get(b,'/calendar?week='+str(week)))
        with self.assertRaises(HTTPError): self.post(a,base+'/meeting',date=str(week),start=600,duration=60)
        with self.assertRaises(HTTPError): self.post(a,base+'/comment',csrf=False,text='bad')
        self.post(b,'/logout'); self.assertIn('Masuk ke akun',self.get(b,'/')); self.post(b,'/login',email='bob@example.test',password='password123'); self.assertIn('DDP',self.get(b,'/'))
    def test_redesigned_pages_and_additions(self):
        guest = build_opener(HTTPCookieProcessor(CookieJar()))
        landing = self.get(guest, '/'); self.assertIn('Daftar gratis', landing); self.assertIn('href="/register"', landing)
        self.assertIn('Masuk ke akun', self.get(guest, '/login')); self.assertIn('Buat akun', self.get(guest, '/register'))
        a = self.client('Alice'); b = self.client('Bob'); dt = date.today() + timedelta(days=7); week = workspace.week_start(date.today())
        self.assertTrue(a.open(self.url + '/login').geturl().endswith('/'))  # sudah login -> dashboard
        self.post(a, '/create', title='DDP', course='Python', description='', deadline=str(dt))
        with workspace.connect() as db:
            p = db.execute("SELECT * FROM projects WHERE title='DDP'").fetchone(); pid = p['id']; alice = workspace.project_data(db, p)['members'][0]['name']
        base = f'/p/{pid}'; self.post(b, '/join', code=p['code'])
        self.assertIn('DDP', self.get(a, '/projects')); self.assertIn('data-autoopen', self.get(a, '/projects?new=1'))
        # Owner can change the project deadline; other members cannot
        self.assertIn('modal-deadline', self.get(a, base)); self.assertNotIn('modal-deadline', self.get(b, base))
        new_deadline = str(dt + timedelta(days=10)); self.post(a, base + '/deadline', deadline=new_deadline, tab='/tasks')
        with workspace.connect() as db: self.assertEqual(db.execute('SELECT deadline FROM projects WHERE id=?', (pid,)).fetchone()[0], new_deadline)
        with self.assertRaises(HTTPError) as err: self.post(b, base + '/deadline', deadline=str(dt))
        self.assertEqual(err.exception.code, 400); err.exception.close()
        # Discussion tab + timestamp on new comments
        self.post(b, base + '/comment', text='Halo semua')
        self.assertIn('Halo semua', self.get(a, base + '/discussion')); self.assertIn('<time datetime=', self.get(a, base + '/discussion'))
        with workspace.connect() as db:
            self.assertIn('created_at', workspace.project_data(db, db.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone())['comments'][0])
        # Renaming keeps task assignments, reviews and comments linked to the same member
        self.post(a, base + '/task/add', title='Coding', description='', pic=alice, hours='3', difficulty='Easy', deadline=str(dt))
        self.post(b, base + '/review/add', reviewee=alice, contribution=4, communication=4, punctuality=4)
        self.post(a, '/settings', name='Alice Baru')
        with workspace.connect() as db:
            d = workspace.project_data(db, db.execute('SELECT * FROM projects WHERE id=?', (pid,)).fetchone())
            new_label = d['members'][0]['name']
        self.assertTrue(new_label.startswith('Alice Baru')); self.assertEqual(d['tasks'][0]['pic'], new_label); self.assertEqual(d['reviews'][0]['reviewee'], new_label)
        self.assertIn('Coding', self.get(a, '/my-tasks'))
        self.post(a, '/settings', capacity='12')
        with workspace.connect() as db: self.assertEqual(db.execute("SELECT capacity FROM users WHERE email='alice@example.test'").fetchone()[0], 12)
        # Custom cat mascot naming & color via /cat/rename and /settings
        self.post(a, '/cat/rename', cat_name='Mochi', cat_color='tuxedo')
        dash_a = self.get(a, '/')
        self.assertIn('Mochi &bull; PENJAGA TIM', dash_a)
        self.assertIn('cat-theme-tuxedo', dash_a)
        dash_b = self.get(b, '/')
        self.assertIn('Cungpruy &bull; PENJAGA TIM', dash_b)  # per-user isolation
        self.assertIn('cat-theme-oren', dash_b)
        self.post(a, '/settings', cat_name='Boba', cat_color='stroberi')
        settings_a = self.get(a, '/settings')
        self.assertIn('Boba &bull; PENJAGA TIM', settings_a)
        self.assertIn('cat-theme-stroberi', settings_a)
        with self.assertRaises(HTTPError) as err: self.post(a, '/cat/rename', cat_name='x' * 25)
        self.assertEqual(err.exception.code, 400); err.exception.close()
        with self.assertRaises(HTTPError) as err: self.post(a, '/cat/rename', cat_name='Boba', cat_color='neon')
        self.assertEqual(err.exception.code, 400); err.exception.close()
        with self.assertRaises(HTTPError) as err: self.post(a, '/settings', csrf=False, name='Hacker')
        self.assertEqual(err.exception.code, 403); err.exception.close()
        # Status change can return to My Tasks
        task = d['tasks'][0]['id']
        self.assertIn('/my-tasks', a.open(self.url + base + '/task/status', urlencode({'id': task, 'status': 'In Progress', 'next': '/my-tasks', 'csrf': re.search(r'name="csrf" value="([^"]+)"', self.get(a, '/')).group(1)}).encode()).geturl())
        # Calendar grid, readable conflict message, delete keeps the selected week
        self.post(a, '/event/add', title='Kuliah DDP', category='Kuliah', day='1', start='08:00', end='10:00', week=str(week), recurring='1')
        self.assertIn('cal-event', self.get(a, '/calendar?week=' + str(week)))
        with self.assertRaises(HTTPError) as err: self.post(a, '/event/add', title='Bentrok', category='Personal', day='1', start='09:00', end='09:30', week=str(week), recurring='1')
        self.assertEqual(err.exception.code, 400); self.assertIn('Kuliah DDP', err.exception.read().decode()); err.exception.close()
        with workspace.connect() as db: eid = db.execute("SELECT id FROM events WHERE title='Kuliah DDP'").fetchone()[0]
        other_week = week + timedelta(days=14)
        url = a.open(self.url + '/event/delete', urlencode({'id': eid, 'week': str(other_week), 'csrf': re.search(r'name="csrf" value="([^"]+)"', self.get(a, '/')).group(1)}).encode()).geturl()
        self.assertIn('week=' + str(other_week), url)
        with self.assertRaises(HTTPError) as err: self.get(a, '/p/999')
        self.assertEqual(err.exception.code, 404); self.assertIn('Halaman tidak ditemukan', err.exception.read().decode()); err.exception.close()
    def test_password_and_schedule(self):
        hashed=workspace.password_hash('password123'); self.assertNotIn('password123',hashed); self.assertTrue(workspace.verify('password123',hashed)); self.assertFalse(workspace.verify('wrong',hashed))
        self.assertTrue(workspace.overlaps([{'day':0,'start':510,'end':570}],0,480,540)); self.assertFalse(workspace.overlaps([{'day':0,'start':510,'end':570}],0,570,600))
