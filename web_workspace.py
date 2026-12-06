"""HTTP interface for the ANTI MATIL shared workspace.

File ini berisi routing, autentikasi, CSRF, validasi input, dan akses database.
Tampilan HTML dibuat di:
  - pages.py  -> satu fungsi per halaman
  - ui.py     -> komponen design system (tombol, kartu, ikon, layout)
"""
import os, re, time, secrets, sqlite3, math
from datetime import date, datetime, timedelta
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs, urlencode
from http.server import ThreadingHTTPServer

from app import AntiMatilHandler, DATA_LOCK
from workspace import (connect, password_hash, verify, week_start, minutes, clock, events_for, overlaps,
                       matching, project_data, save_project)
from logic import (compute_member_workloads, suggest_redistribution, execute_auto_balance,
                   compute_peer_review_summary)
from storage import new_id
import pages
import ui
from pages import EVENT_CATEGORIES, TASK_STATUSES, DIFFICULTIES, DURATIONS


def assert_valid(condition, message):
    if not condition:
        raise ValueError(message)


def member_label(name, uid):
    """Harus sama persis dengan label di workspace.project_data()."""
    return f'{name} · #{uid}'


def rename_member(db, uid, old_name, new_name):
    """Saat nama diganti, perbarui label lama di semua tugas, review, dan komentar project."""
    old_label, new_label = member_label(old_name, uid), member_label(new_name, uid)
    rows = db.execute('SELECT projects.* FROM projects JOIN members ON projects.id=members.pid WHERE members.uid=?',
                      (uid,)).fetchall()
    for p in rows:
        d = project_data(db, p)
        for t in d['tasks']:
            if t.get('pic') == old_label:
                t['pic'] = new_label
        for r in d['reviews']:
            for key in ('reviewer', 'reviewee'):
                if r.get(key) == old_label:
                    r[key] = new_label
        for c in d['comments']:
            if c.get('author') == old_label:
                c['author'] = new_label
        save_project(db, p['id'], d)


class Handler(AntiMatilHandler):
    user = None
    nav_projects = ()

    # ------------------------------------------------------------------
    # Helper HTTP, sesi, dan rendering
    # ------------------------------------------------------------------

    def end_headers(self):
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'same-origin')
        super().end_headers()

    def cookie(self):
        c = SimpleCookie()
        try:
            c.load(self.headers.get('Cookie', ''))
            return c['am_session'].value if 'am_session' in c else ''
        except Exception:
            return ''

    def session(self, db):
        return db.execute('SELECT users.*,sessions.csrf FROM sessions JOIN users ON users.id=sessions.uid '
                          'WHERE token=? AND expires>?', (self.cookie(), int(time.time()))).fetchone()

    def redirect(self, url, msg='', token=None):
        self.send_response(303)
        self.send_header('Location', url + (('&' if '?' in url else '?') + urlencode({'msg': msg}) if msg else ''))
        if token is not None:
            secure = '; Secure' if os.environ.get('ANTI_MATIL_SECURE_COOKIE') == '1' else ''
            self.send_header('Set-Cookie', f'am_session={token}; Path=/; HttpOnly; SameSite=Lax; '
                                           f'Max-Age={604800 if token else 0}' + secure)
        self.end_headers()

    def form(self, url, body, cls='stack'):
        """Form POST yang selalu membawa token CSRF milik sesi."""
        return (f'<form method="post" action="{ui.e(url)}" class="{cls}">'
                f'<input type="hidden" name="csrf" value="{ui.e(self.user["csrf"])}">{body}</form>')

    def page(self, title, body, msg='', status=200, active=''):
        if self.user:
            html = ui.layout(title, body, self.user, self.user['csrf'], self.nav_projects, active, msg)
        else:
            html = ui.guest_layout(title, body, msg)
        self._send_html(html, status)

    def back_link(self):
        """Alamat halaman sebelumnya (hanya dari situs ini) untuk tombol 'Kembali'."""
        ref = urlsplit(self.headers.get('Referer', ''))
        if ref.netloc and ref.netloc == self.headers.get('Host', '') and ref.path.startswith('/'):
            return ref.path + ('?' + ref.query if ref.query else '')
        return '/'

    def error_page(self, status, title, message):
        self.page(title, pages.error_state(title, message, self.back_link()), status=status)

    def auth_page(self, register=False, msg=''):
        self.user = None
        self.page('Daftar' if register else 'Masuk ke akun', pages.auth_page(register, msg))

    def project(self, db, pid):
        return db.execute('SELECT projects.* FROM projects JOIN members ON projects.id=members.pid '
                          'WHERE projects.id=? AND members.uid=?', (pid, self.user['id'])).fetchone()

    def projects(self, db):
        return db.execute('SELECT projects.* FROM projects JOIN members ON projects.id=members.pid '
                          'WHERE members.uid=? ORDER BY projects.id DESC', (self.user['id'],)).fetchall()

    def project_summaries(self, db):
        """Data semua project milik user: data project, statistik beban, dan label user di project itu."""
        result = []
        for p in self.nav_projects:
            d = project_data(db, p)
            mine = next(m['name'] for m in d['members'] if m['id'] == str(self.user['id']))
            result.append({'p': p, 'd': d, 'stats': compute_member_workloads(d), 'mine': mine,
                           'owner': p['owner'] == self.user['id']})
        return result

    # ------------------------------------------------------------------
    # GET
    # ------------------------------------------------------------------

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path.rstrip('/') or '/'
        q = parse_qs(parsed.query)
        msg = q.get('msg', [''])[0]
        if path.startswith('/static/'):
            return self._send_static(path[8:])
        with DATA_LOCK, connect() as db:
            self.user = self.session(db)
            if not self.user:
                if path == '/':
                    return self.page('Kerja kelompok yang adil', pages.landing_page(), msg)
                return self.auth_page(path == '/register', msg)
            self.nav_projects = self.projects(db)
            try:
                if path in ('/login', '/register'):
                    return self.redirect('/')
                if path == '/':
                    return self.dashboard(db, msg)
                if path == '/projects':
                    body = pages.projects_page(self.project_summaries(db), self.form, date.today(),
                                               'new' in q, 'join' in q)
                    return self.page('My Projects', body, msg, active='projects')
                if path == '/my-tasks':
                    body = pages.my_tasks_page(self.project_summaries(db), self.form, date.today())
                    return self.page('My Tasks', body, msg, active='tasks')
                if path == '/calendar':
                    return self.calendar(db, q, msg)
                if path == '/settings':
                    return self.page('Settings', pages.settings_page(self.user, self.form), msg, active='settings')
                m = re.fullmatch(r'/p/(\d+)(?:/(tasks|fairness|schedule|review|team|discussion))?', path)
                if m:
                    p = self.project(db, int(m[1]))
                    if p:
                        return self.project_page(db, p, m[2] or 'overview', q, msg)
                self.error_page(404, 'Halaman tidak ditemukan',
                                'Halaman ini tidak ada, atau kamu bukan anggota project tersebut.')
            except ValueError as ex:
                self.error_page(400, 'Input tidak valid', str(ex))

    def dashboard(self, db, msg):
        today = date.today()
        uid = self.user['id']
        week_events = events_for(db, uid, week_start(today))
        today_events = [ev for ev in week_events
                        if ev['day'] == today.weekday() and (ev['on_date'] is None or ev['on_date'] == today.isoformat())]
        meetings = db.execute('SELECT * FROM events WHERE uid=? AND pid IS NOT NULL AND on_date>=? '
                              'ORDER BY on_date,start LIMIT 4', (uid, today.isoformat())).fetchall()
        body = pages.dashboard_page(self.user, self.project_summaries(db), today_events, meetings, self.form, today)
        self.page('Dashboard', body, msg, active='dashboard')

    def calendar(self, db, q, msg):
        week = week_start(date.fromisoformat(q.get('week', [date.today().isoformat()])[0]))
        uid = self.user['id']
        events = events_for(db, uid, week)
        ready = db.execute('SELECT 1 FROM availability WHERE uid=? AND week=?', (uid, week.isoformat())).fetchone()
        body = pages.calendar_page(events, week, ready, self.form, date.today(), auto_add='add' in q)
        self.page('My Calendar', body, msg, active='calendar')

    def project_page(self, db, p, tab, q, msg):
        d = project_data(db, p)
        stats = compute_member_workloads(d)
        ctx = {
            'p': p, 'd': d, 'stats': stats, 'today': date.today(), 'form': self.form,
            'base': f'/p/{p["id"]}',
            'mine': next(m['name'] for m in d['members'] if m['id'] == str(self.user['id'])),
            'owner': p['owner'] == self.user['id'],
        }
        if tab == 'overview':
            ctx['next_meeting'] = db.execute(
                'SELECT * FROM events WHERE uid=? AND pid=? AND on_date>=? ORDER BY on_date,start LIMIT 1',
                (self.user['id'], p['id'], date.today().isoformat())).fetchone()
            content = pages.overview_tab(ctx)
        elif tab == 'team':
            content = pages.members_tab(ctx)
        elif tab == 'tasks':
            content = pages.tasks_tab(ctx, auto_add='add' in q)
        elif tab == 'fairness':
            ctx['suggestion'] = suggest_redistribution(d)
            content = pages.fairness_tab(ctx)
        elif tab == 'review':
            ctx['recap'] = compute_peer_review_summary(d)
            content = pages.review_tab(ctx)
        elif tab == 'discussion':
            content = pages.discussion_tab(ctx)
        else:  # schedule
            week = week_start(date.fromisoformat(q.get('week', [date.today().isoformat()])[0]))
            duration = int(q.get('duration', ['60'])[0])
            duration = duration if duration in DURATIONS else 60
            uids = [int(m['id']) for m in d['members']]
            slots, ready = matching(db, uids, week, duration)
            heat, _ = matching(db, uids, week, 30)
            ctx['schedule'] = {'week': week, 'duration': duration, 'uids': uids, 'slots': slots,
                               'ready': ready, 'heat': heat}
            content = pages.schedule_tab(ctx)
        self.page(p['title'], pages.project_shell(ctx, tab, content), msg, active=f'p:{p["id"]}')

    # ------------------------------------------------------------------
    # POST
    # ------------------------------------------------------------------

    def do_POST(self):
        path = urlsplit(self.path).path
        form = self._read_form()

        def get(key, default=''):
            return self._first(form, key, default)

        with DATA_LOCK, connect() as db:
            self.user = self.session(db)
            try:
                if path in ('/login', '/register'):
                    return self.login_or_register(db, path, get)
                if not self.user:
                    return self.redirect('/login')
                self.nav_projects = self.projects(db)
                if not secrets.compare_digest(get('csrf'), self.user['csrf']):
                    return self.error_page(403, 'Akses ditolak', 'Token form tidak valid. Muat ulang halaman lalu coba lagi.')
                uid = self.user['id']
                if path == '/logout':
                    db.execute('DELETE FROM sessions WHERE token=?', (self.cookie(),))
                    db.commit()
                    return self.redirect('/login', token='')
                if path == '/settings':
                    return self.save_settings(db, form, get)
                if path == '/create':
                    title, course, desc = get('title'), get('course'), get('description')
                    deadline = date.fromisoformat(get('deadline')).isoformat()
                    assert_valid(0 < len(title) <= 100 and 0 < len(course) <= 100 and len(desc) <= 300,
                                 'Detail project tidak valid')
                    code = secrets.token_hex(5).upper()
                    pid = db.execute('INSERT INTO projects(title,course,description,deadline,owner,code) VALUES(?,?,?,?,?,?)',
                                     (title, course, desc, deadline, uid, code)).lastrowid
                    db.execute('INSERT INTO members VALUES(?,?)', (pid, uid))
                    db.commit()
                    return self.redirect(f'/p/{pid}', 'Project dibuat.')
                if path == '/join':
                    p = db.execute('SELECT * FROM projects WHERE code=?', (get('code').upper(),)).fetchone()
                    assert_valid(p is not None, 'Kode undangan tidak ditemukan')
                    db.execute('INSERT OR IGNORE INTO members VALUES(?,?)', (p['id'], uid))
                    db.commit()
                    return self.redirect(f'/p/{p["id"]}', 'Berhasil bergabung.')
                if path == '/calendar/confirm':
                    week = week_start(date.fromisoformat(get('week')))
                    db.execute('INSERT OR IGNORE INTO availability VALUES(?,?)', (uid, week.isoformat()))
                    db.commit()
                    return self.redirect('/calendar?week=' + str(week), 'Jadwal dikonfirmasi.')
                if path in ('/event/add', '/event/edit'):
                    return self.save_event(db, path, get)
                if path == '/event/delete':
                    db.execute('DELETE FROM events WHERE id=? AND uid=? AND pid IS NULL', (int(get('id')), uid))
                    db.commit()
                    week = get('week')
                    back = '/calendar?week=' + str(week_start(date.fromisoformat(week))) if week else '/calendar'
                    return self.redirect(back, 'Jadwal dihapus.')
                m = re.fullmatch(r'/p/(\d+)/(task/add|task/edit|task/status|task/delete|balance|review/add|comment|meeting|deadline)', path)
                if not m:
                    return self.error_page(404, 'Halaman tidak ditemukan', 'Alamat ini tidak tersedia.')
                p = self.project(db, int(m[1]))
                if not p:
                    return self.error_page(404, 'Halaman tidak ditemukan',
                                           'Project ini tidak ada, atau kamu bukan anggotanya.')
                return self.project_action(db, p, m[2], get)
            except (ValueError, OverflowError) as ex:
                db.rollback()
                return self.error_page(400, 'Input tidak valid', str(ex))

    def login_or_register(self, db, path, get):
        # Reject cross-origin browser form submissions, including login CSRF.
        origin = self.headers.get('Origin')
        host = self.headers.get('Host', '')
        if origin and urlsplit(origin).netloc != host:
            return self.auth_page(path == '/register', 'Origin tidak valid')
        email, pw, name = get('email').lower(), get('password'), get('name')
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) or len(email) > 160 or not 8 <= len(pw) <= 128:
            return self.auth_page(path == '/register', 'Email atau password tidak valid. Password minimal 8 karakter.')
        if path == '/register':
            if not name or len(name) > 80:
                return self.auth_page(True, 'Nama tidak valid.')
            try:
                uid = db.execute('INSERT INTO users(name,email,password) VALUES(?,?,?)',
                                 (name, email, password_hash(pw))).lastrowid
            except sqlite3.IntegrityError:
                return self.auth_page(True, 'Email sudah terdaftar. Silakan masuk.')
        else:
            u = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
            if not u or not verify(pw, u['password']):
                return self.auth_page(False, 'Email atau password salah.')
            uid = u['id']
        token = secrets.token_urlsafe(32)
        db.execute('DELETE FROM sessions WHERE expires<=?', (int(time.time()),))
        db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (token, uid, int(time.time()) + 604800, secrets.token_urlsafe(24)))
        db.commit()
        return self.redirect('/', token=token)

    def save_settings(self, db, form, get):
        uid = self.user['id']
        saved = []
        if 'name' in form:
            name = get('name')
            assert_valid(0 < len(name) <= 80, 'Nama tidak valid (1–80 karakter)')
            if name != self.user['name']:
                rename_member(db, uid, self.user['name'], name)
                db.execute('UPDATE users SET name=? WHERE id=?', (name, uid))
            saved.append('Profil disimpan.')
        if 'capacity' in form:
            cap = float(get('capacity'))
            assert_valid(1 <= cap <= 80, 'Kapasitas tidak valid')
            db.execute('UPDATE users SET capacity=? WHERE id=?', (cap, uid))
            saved.append('Kapasitas disimpan.')
        db.commit()
        return self.redirect('/settings', ' '.join(saved) or 'Tidak ada perubahan.')

    def save_event(self, db, path, get):
        uid = self.user['id']
        week = week_start(date.fromisoformat(get('week')))
        day, st, en = int(get('day')), minutes(get('start')), minutes(get('end'))
        title, cat = get('title'), get('category')
        recurring = get('recurring') == '1'
        assert_valid(0 <= day < 7 and st < en and 0 < len(title) <= 100 and cat in EVENT_CATEGORIES,
                     'Jadwal tidak valid. Pastikan jam selesai setelah jam mulai.')
        dt = None if recurring else str(week + timedelta(days=day))
        eid = int(get('id', '0'))
        assert_valid(path == '/event/add' or
                     db.execute('SELECT 1 FROM events WHERE id=? AND uid=? AND pid IS NULL', (eid, uid)).fetchone(),
                     'Jadwal tidak ditemukan')
        events = db.execute('SELECT * FROM events WHERE uid=? AND id!=? AND (on_date IS NULL OR ? IS NULL OR on_date=?)',
                            (uid, eid, dt, dt)).fetchall()
        if overlaps(events, day, st, en):
            clash = next(ev for ev in events if ev['day'] == day and ev['start'] < en and ev['end'] > st)
            raise ValueError(f'Jadwal bertabrakan dengan "{clash["title"]}" '
                             f'({clock(clash["start"])}–{clock(clash["end"])}). Pilih jam lain.')
        if path == '/event/edit':
            db.execute('UPDATE events SET title=?,category=?,day=?,start=?,end=?,on_date=? WHERE id=? AND uid=?',
                       (title, cat, day, st, en, dt, eid, uid))
        else:
            db.execute('INSERT INTO events(uid,title,category,day,start,end,on_date) VALUES(?,?,?,?,?,?,?)',
                       (uid, title, cat, day, st, en, dt))
        db.commit()
        return self.redirect('/calendar?week=' + str(week), 'Jadwal disimpan.')

    def project_action(self, db, p, action, get):
        uid = self.user['id']
        pid = p['id']
        d = project_data(db, p)
        members = d['members']
        mine = next(x['name'] for x in members if x['id'] == str(uid))
        names = {x['name'] for x in members}
        owner = p['owner'] == uid
        base = f'/p/{pid}'
        dest = base
        msg = 'Perubahan disimpan.'

        if action in ('task/add', 'task/edit'):
            if action == 'task/edit':
                assert_valid(owner, 'Hanya owner dapat mengedit tugas')
                t = next((t for t in d['tasks'] if t['id'] == get('id')), None)
                assert_valid(t is not None, 'Tugas tidak ditemukan')
            else:
                t = {'id': new_id('t'), 'status': 'To Do', 'completed_at': None}
                d['tasks'].append(t)
            title, pic, diff, desc = get('title'), get('pic'), get('difficulty'), get('description')
            hours = float(get('hours'))
            deadline = date.fromisoformat(get('deadline')).isoformat()
            assert_valid(0 < len(title) <= 100 and len(desc) <= 500 and math.isfinite(hours) and 0.5 <= hours <= 80
                         and pic in names and diff in DIFFICULTIES, 'Detail tugas tidak valid')
            t.update(title=title, hours=hours, pic=pic, difficulty=diff, description=desc, deadline=deadline)
            dest += '/tasks'
            msg = 'Tugas ditambahkan.' if action == 'task/add' else 'Tugas diperbarui.'
        elif action in ('task/status', 'task/delete'):
            t = next((t for t in d['tasks'] if t['id'] == get('id')), None)
            assert_valid(t is not None, 'Tugas tidak ditemukan')
            if action == 'task/delete':
                assert_valid(owner, 'Hanya owner dapat menghapus tugas')
                d['tasks'].remove(t)
                msg = 'Tugas dihapus.'
            else:
                status = get('status')
                assert_valid((owner or t['pic'] == mine) and status in TASK_STATUSES, 'Perubahan status tidak diizinkan')
                t['completed_at'] = (t.get('completed_at') or date.today().isoformat()) if status == 'Done' else None
                t['status'] = status
                msg = f'Status diubah ke {status}.'
            dest += '/tasks'
            # Kembali ke halaman asal jika status diubah dari Dashboard atau My Tasks.
            if get('next') in ('/', '/my-tasks'):
                dest = get('next')
        elif action == 'balance':
            assert_valid(owner, 'Hanya owner dapat menerapkan Auto-Balance')
            moves = execute_auto_balance(d, max_moves=1)
            msg = f'{len(moves)} tugas dipindahkan.'
            dest += '/fairness'
        elif action == 'review/add':
            target = get('reviewee')
            ratings = {k: int(get(k)) for k in ('contribution', 'communication', 'punctuality')}
            assert_valid(target in names and target != mine and all(1 <= v <= 5 for v in ratings.values()),
                         'Evaluasi tidak valid')
            d['reviews'] = [r for r in d['reviews'] if not (r['reviewer'] == mine and r['reviewee'] == target)]
            d['reviews'].append({'id': new_id('r'), 'reviewer': mine, 'reviewee': target, **ratings})
            dest += '/review'
            msg = 'Penilaian disimpan.'
        elif action == 'comment':
            text = get('text')
            assert_valid(0 < len(text) <= 500, 'Pesan tidak valid')
            d['comments'].append({'author': mine, 'text': text,
                                  'created_at': datetime.now().isoformat(timespec='minutes')})
            dest += '/discussion'
            msg = 'Pesan terkirim.'
        elif action == 'deadline':
            assert_valid(owner, 'Hanya owner dapat mengubah deadline project')
            deadline = date.fromisoformat(get('deadline')).isoformat()
            db.execute('UPDATE projects SET deadline=? WHERE id=?', (deadline, pid))
            # Kembali ke tab yang sedang dibuka (hanya tab yang dikenal).
            if get('tab') in ('/tasks', '/team', '/fairness', '/schedule', '/discussion', '/review'):
                dest += get('tab')
            msg = 'Deadline project diperbarui.'
        elif action == 'meeting':
            assert_valid(owner, 'Hanya owner dapat menjadwalkan rapat')
            dt = date.fromisoformat(get('date'))
            st, duration = int(get('start')), int(get('duration'))
            assert_valid(dt >= date.today() and duration in DURATIONS and 420 <= st and st + duration <= 1320 and st % 30 == 0,
                         'Waktu rapat tidak valid')
            week = week_start(dt)
            uids = [int(x['id']) for x in members]
            slots, ready = matching(db, uids, week, duration)
            assert_valid(any(day == dt.weekday() and start == st and len(free) == len(uids) for day, start, free in slots),
                         'Jadwal sudah tidak tersedia')
            db.executemany('INSERT INTO events(uid,title,category,day,start,end,on_date,pid) VALUES(?,?,?,?,?,?,?,?)',
                           [(i, 'Rapat: ' + p['title'], 'Meeting', dt.weekday(), st, st + duration, str(dt), pid) for i in uids])
            dest += '/schedule?week=' + str(week)
            msg = 'Rapat masuk ke kalender semua anggota.'
        save_project(db, pid, d)
        db.commit()
        return self.redirect(dest, msg)


def main():
    host = os.environ.get('ANTI_MATIL_HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', '8000'))
    print(f'ANTI MATIL: http://{host}:{port}')
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == '__main__':
    main()
