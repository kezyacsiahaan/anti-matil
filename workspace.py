"""Multi-user persistence and weekly scheduling. No external dependencies."""
import sqlite3, secrets, hashlib, hmac, json, os
from datetime import date, timedelta
from pathlib import Path
from contextlib import contextmanager

DB = Path(os.environ.get('ANTI_MATIL_DB', Path(__file__).with_name('workspace.sqlite3')))
DAYS = ['Senin','Selasa','Rabu','Kamis','Jumat','Sabtu','Minggu']
SCHEMA = '''
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,capacity REAL NOT NULL DEFAULT 10,cat_name TEXT NOT NULL DEFAULT 'Cungpruy',cat_color TEXT NOT NULL DEFAULT 'oren');
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER NOT NULL REFERENCES users(id),expires INTEGER NOT NULL,csrf TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,title TEXT NOT NULL,course TEXT NOT NULL,description TEXT NOT NULL,deadline TEXT NOT NULL,owner INTEGER NOT NULL REFERENCES users(id),code TEXT UNIQUE NOT NULL,state TEXT NOT NULL DEFAULT '{"tasks":[],"reviews":[],"comments":[],"activity_log":[],"barters":[]}');
CREATE TABLE IF NOT EXISTS members(pid INTEGER REFERENCES projects(id),uid INTEGER REFERENCES users(id),PRIMARY KEY(pid,uid));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id),title TEXT NOT NULL,category TEXT NOT NULL,day INTEGER NOT NULL,start INTEGER NOT NULL,end INTEGER NOT NULL,on_date TEXT, pid INTEGER REFERENCES projects(id));
CREATE TABLE IF NOT EXISTS availability(uid INTEGER REFERENCES users(id),week TEXT NOT NULL,PRIMARY KEY(uid,week));
'''
@contextmanager
def connect():
    db=sqlite3.connect(DB,timeout=10); db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        db.executescript(SCHEMA)
        cols = {row['name'] for row in db.execute('PRAGMA table_info(users)').fetchall()}
        if 'cat_name' not in cols:
            db.execute("ALTER TABLE users ADD COLUMN cat_name TEXT NOT NULL DEFAULT 'Cungpruy'")
        if 'cat_color' not in cols:
            db.execute("ALTER TABLE users ADD COLUMN cat_color TEXT NOT NULL DEFAULT 'oren'")
        yield db
        db.commit()
    except BaseException:
        db.rollback(); raise
    finally: db.close()

def password_hash(password, salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+':'+hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def verify(password,stored):
    return hmac.compare_digest(password_hash(password,stored.split(':')[0]),stored)

def week_start(day=None):
    day=day or date.today(); return day-timedelta(days=day.weekday())

def minutes(value):
    h,m=map(int,value.split(':'))
    if not (0<=h<24 and 0<=m<60): raise ValueError('Jam tidak valid')
    return 60*h+m

def clock(value): return f'{value//60:02d}:{value%60:02d}'

def events_for(db,uid,week):
    return db.execute('SELECT * FROM events WHERE uid=? AND (on_date IS NULL OR on_date BETWEEN ? AND ?) ORDER BY day,start',(uid,week.isoformat(),(week+timedelta(days=6)).isoformat())).fetchall()

def overlaps(events,day,start,end):
    return any(e['day']==day and e['start']<end and e['end']>start for e in events)

def matching(db,uids,week,duration=60):
    calendars={uid:events_for(db,uid,week) for uid in uids}
    ready={uid for uid in uids if db.execute('SELECT 1 FROM availability WHERE uid=? AND week=?',(uid,week.isoformat())).fetchone()}
    slots=[]
    for day in range(7):
        for start in range(7*60,22*60-duration+1,30):
            free=[uid for uid in uids if uid in ready and not overlaps(calendars[uid],day,start,start+duration)]
            slots.append((day,start,free))
    return slots,ready

def project_data(db,p):
    state=json.loads(p['state']); rows=db.execute('SELECT users.* FROM users JOIN members ON users.id=members.uid WHERE pid=? ORDER BY users.id',(p['id'],)).fetchall()
    # Stable, unique display labels for the original name-keyed algorithms.
    members=[{'id':str(u['id']),'name':f"{u['name']} · #{u['id']}",'weekly_capacity':u['capacity']} for u in rows]
    return {
        'members': members,
        'tasks': state.get('tasks', []),
        'reviews': state.get('reviews', []),
        'comments': state.get('comments', []),
        'activity_log': state.get('activity_log', []),
        'barters': state.get('barters', []),
        'busy_blocks': [],
    }

def save_project(db,pid,data):
    db.execute('UPDATE projects SET state=? WHERE id=?',(json.dumps({k:data.get(k,[]) for k in ('tasks','reviews','comments','activity_log','barters')},ensure_ascii=False),pid))
