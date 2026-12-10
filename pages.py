"""Halaman-halaman ANTI MATIL.

Setiap fungsi menerima data yang sudah diambil oleh web_workspace.py (dari
database dan algoritma di logic.py), lalu mengembalikan HTML untuk isi halaman.
Fungsi di sini TIDAK mengakses database dan TIDAK mengubah data.

Komponen kecil (tombol, kartu, badge, ikon) ada di ui.py.
"""
import json
from datetime import date, datetime, timedelta

import ui
from ui import (e, icon, badge, button, link_button, field, select, textarea, hidden, card, stat,
                progress, ring, empty_state, modal, open_button, page_header, avatar, avatar_stack,
                display_name, format_date, relative_deadline, deadline_tone, tip, table)
from workspace import DAYS, clock
from logic import calc_task_score, get_fairness_status

EVENT_CATEGORIES = ['Kuliah', 'Praktikum', 'Organisasi', 'Internship', 'Meeting', 'Personal', 'Lainnya']
TASK_STATUSES = ['To Do', 'In Progress', 'Done']
DIFFICULTIES = ['Easy', 'Medium', 'Hard']
DURATIONS = [30, 60, 90, 120]


# ===========================================================================
# Bagian umum
# ===========================================================================

def week_label(week):
    end = week + timedelta(days=6)
    if week.month == end.month:
        return f'{week.day} – {end.day} {ui.MONTHS[end.month - 1]} {end.year}'
    return f'{format_date(week)} – {format_date(end)} {end.year}'


def error_state(title, message, back_href='/'):
    actions = (link_button('Kembali', back_href, 'secondary', 'arrow-left') +
               link_button('Ke Dashboard', '/', 'primary', 'home'))
    return (f'<div class="error-page">{ui.cat_mini("shy", 110)}'
            f'<h1>{e(title)}</h1><p>{e(message)}</p><div class="row-actions">{actions}</div></div>')


def project_status(summary, deadline, today):
    """Status singkat project berdasarkan progres dan deadline."""
    total, done = summary['total_tasks'], summary['done_count']
    d = ui.to_date(deadline)
    if total and done == total:
        return 'Selesai', 'success'
    if d and d < today:
        return 'Lewat deadline', 'danger'
    if d and (d - today).days <= 7:
        return 'Mendekati deadline', 'warning'
    return 'Aktif', 'accent'


def create_project_modal(form, auto_open=False):
    body = form('/create',
                field('Nama project', 'title', extra='required maxlength="100" placeholder="Misal: Tugas Akhir DDP1"') +
                field('Mata kuliah', 'course', extra='required maxlength="100" placeholder="Misal: Dasar-Dasar Pemrograman 1"') +
                textarea('Deskripsi', 'description', extra='maxlength="300" placeholder="Tujuan singkat project (opsional)"') +
                field('Deadline', 'deadline', 'date', date.today() + timedelta(days=14), 'required') +
                f'<div class="form-actions">{button("Batal", "ghost", attrs="data-close", button_type="button")}'
                f'{button("Buat project", "primary", "plus")}</div>')
    html = modal('modal-create', 'Buat project baru', body, 'Kamu otomatis menjadi owner dan mendapat kode undangan.')
    return html.replace('<dialog', '<dialog data-autoopen', 1) if auto_open else html


def join_project_modal(form, auto_open=False):
    body = form('/join',
                field('Kode undangan', 'code', extra='required maxlength="20" autocomplete="off" '
                                                     'placeholder="Misal: 3FA9C1D2E0" class="input-code"',
                      hint='Minta kode ini ke owner project (tab Members).') +
                f'<div class="form-actions">{button("Batal", "ghost", attrs="data-close", button_type="button")}'
                f'{button("Gabung project", "primary", "login")}</div>')
    html = modal('modal-join', 'Gabung ke project', body, 'Masukkan kode yang dibagikan teman kelompokmu.')
    return html.replace('<dialog', '<dialog data-autoopen', 1) if auto_open else html


def status_form(form, project_id, task, next_url=''):
    """Form kecil untuk mengubah status tugas. Dengan JavaScript, form terkirim otomatis saat diubah."""
    options = [(s, s) for s in TASK_STATUSES]
    body = (hidden('id', task['id']) + (hidden('next', next_url) if next_url else '') +
            select('', 'status', options, task['status'],
                   extra=f'data-autosubmit aria-label="Status {e(task["title"])}" class="select-sm"') +
            '<noscript><button class="btn btn-secondary btn-sm">Ubah</button></noscript>')
    return form(f'/p/{project_id}/task/status', body, cls='inline-form')


# ===========================================================================
# Landing page
# ===========================================================================

# Ilustrasi timbangan melayang asli dari templates/dashboard.html (commit ff2b137).
HERO_ART_SVG = (
    '<svg class="hero-svg" viewBox="0 0 320 220" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path class="svg-blob-a" d="M248 34C284 48 308 88 298 130C288 172 246 198 198 198C150 198 94 184 74 146C54 108 78 52 122 34C166 16 212 20 248 34Z" fill="#D7D4B1"/>'
    '<circle class="svg-blob-b" cx="84" cy="56" r="28" fill="#D8EBF9"/>'
    '<circle class="svg-blob-c" cx="272" cy="166" r="22" fill="#FCE6B7"/>'
    '<g class="svg-float">'
    '<rect x="122" y="176" width="76" height="14" rx="7" fill="#513229"/>'
    '<rect x="154" y="64" width="12" height="114" rx="6" fill="#513229"/>'
    '<circle cx="160" cy="64" r="10" fill="#FCE6B7" stroke="#513229" stroke-width="3.5"/>'
    '<g class="svg-tilt">'
    '<line x1="78" y1="74" x2="242" y2="74" stroke="#513229" stroke-width="4.5" stroke-linecap="round"/>'
    '<line x1="88" y1="76" x2="66" y2="122" stroke="#513229" stroke-width="2.5"/>'
    '<line x1="88" y1="76" x2="110" y2="122" stroke="#513229" stroke-width="2.5"/>'
    '<path d="M56 122H120C118 136 105 144 88 144C71 144 58 136 56 122Z" fill="#D8EBF9" stroke="#513229" stroke-width="3"/>'
    '<rect x="70" y="102" width="36" height="18" rx="6" fill="#FAF8EE" stroke="#513229" stroke-width="2.5"/>'
    '<line x1="78" y1="111" x2="98" y2="111" stroke="#513229" stroke-width="2.5" stroke-linecap="round"/>'
    '<line x1="232" y1="76" x2="210" y2="122" stroke="#513229" stroke-width="2.5"/>'
    '<line x1="232" y1="76" x2="254" y2="122" stroke="#513229" stroke-width="2.5"/>'
    '<path d="M200 122H264C262 136 249 144 232 144C215 144 202 136 200 122Z" fill="#FCE6B7" stroke="#513229" stroke-width="3"/>'
    '<rect x="214" y="100" width="36" height="20" rx="6" fill="#FAF8EE" stroke="#513229" stroke-width="2.5"/>'
    '<path d="M225 110L230 114L239 105" stroke="#513229" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '</g>'
    '</g>'
    '<g class="svg-float-alt">'
    '<rect x="212" y="22" width="66" height="26" rx="13" fill="#FAF8EE" stroke="#513229" stroke-width="2.5"/>'
    '<circle cx="226" cy="35" r="5" fill="#D7D4B1" stroke="#513229" stroke-width="2"/>'
    '<line x1="237" y1="35" x2="266" y2="35" stroke="#513229" stroke-width="2.5" stroke-linecap="round"/>'
    '</g>'
    '<g class="svg-sparkle">'
    '<path d="M46 82L49 91L58 94L49 97L46 106L43 97L34 94L43 91L46 82Z" fill="#513229"/>'
    '</g>'
    '<g class="svg-sparkle-delay">'
    '<path d="M286 78L288.5 85L295.5 87.5L288.5 90L286 97L283.5 90L276.5 87.5L283.5 85L286 78Z" fill="#513229"/>'
    '</g>'
    '</svg>'
)


def landing_page():
    nav = (f'<header class="landing-nav">{ui.brand()}<nav aria-label="Landing">'
           '<a href="#fitur">Fitur</a><a href="#cara-kerja">Cara kerja</a></nav>'
           f'<div class="row-actions">{link_button("Masuk", "/login", "ghost")}'
           f'{link_button("Daftar", "/register", "primary")}</div></header>')

    hero = (
        '<section class="hero"><div class="hero-copy">'
        f'<span class="hero-tag">{icon("sparkles", 14)} Untuk tugas kelompok mahasiswa</span>'
        '<h1>Kerja kelompok yang adil, <span>tanpa ada yang matil.</span></h1>'
        '<p class="hero-lead">ANTI MATIL membantu timmu membagi tugas secara objektif (jam &times; kesulitan), '
        'menemukan waktu rapat yang cocok untuk semua, dan melihat kontribusi setiap anggota dalam satu workspace.</p>'
        f'<div class="row-actions">{link_button("Daftar gratis", "/register", "primary btn-lg", "arrow-right")}'
        f'{link_button("Masuk ke akun", "/login", "secondary btn-lg")}</div>'
        '<p class="hero-note">Gratis · Tanpa iklan · Dibuat di Fasilkom UI untuk DDP1</p></div>'
        f'<div class="hero-art">{HERO_ART_SVG}<div class="hero-cat">{ui.cat_mini("", 128)}'
        '<span class="hero-cat-tag">Hai, aku Cungpruy!</span></div></div></section>')

    features = [
        ('scale', 'Fairness Analytics',
         "Jain's Fairness Index mengukur seberapa merata beban aktif dibanding kapasitas tiap anggota. "
         'Auto-Balance menyarankan pemindahan tugas yang aman.'),
        ('grid', 'Smart Schedule Matcher',
         'Heatmap ketersediaan mingguan dari kalender anggota. Rekomendasi waktu rapat muncul otomatis, '
         'tanpa membuka detail kegiatan pribadi.'),
        ('check-square', 'Task board & Peer Review',
         'Bagi tugas dengan PIC, estimasi jam, dan tingkat kesulitan. Akhiri project dengan evaluasi '
         'antaranggota yang terstruktur.'),
    ]
    feature_cards = ''.join(
        f'<article class="feature"><span class="feature-icon">{icon(ic, 22)}</span>'
        f'<h3>{title}</h3><p>{text}</p></article>' for ic, title, text in features)
    steps = [
        ('Buat project & undang tim', 'Satu kode undangan untuk semua anggota kelompok.'),
        ('Isi kalender & bagi tugas', 'Masukkan jadwal kuliah mingguan, lalu tentukan PIC tiap tugas.'),
        ('Pantau keadilan & rapat', 'Lihat Fairness Index, terapkan Auto-Balance, dan jadwalkan rapat.'),
    ]
    step_items = ''.join(f'<li><span class="step-num">{i}</span><div><h3>{t}</h3><p>{d}</p></div></li>'
                         for i, (t, d) in enumerate(steps, 1))
    return (
        f'<div class="landing">{nav}{hero}'
        '<section id="fitur" class="landing-section"><p class="eyebrow">Fitur utama</p>'
        '<h2>Semua yang dibutuhkan tim untuk kerja bareng</h2>'
        f'<div class="feature-grid">{feature_cards}</div></section>'
        '<section id="cara-kerja" class="landing-section"><p class="eyebrow">Cara kerja</p>'
        f'<h2>Mulai dalam tiga langkah</h2><ol class="steps">{step_items}</ol></section>'
        '<section class="cta-band"><h2>Siap kerja kelompok dengan lebih adil?</h2>'
        '<p>Buat akun dalam kurang dari satu menit.</p>'
        f'<div class="row-actions">{link_button("Daftar gratis", "/register", "primary btn-lg", "arrow-right")}'
        f'{link_button("Masuk ke akun", "/login", "secondary btn-lg")}</div></section>'
        '<footer class="landing-footer">'
        '<img src="/static/Anti%20Matil%20Cat%20Logo%20(2).png" alt="ANTI MATIL" class="footer-logo" width="160" height="53">'
        '<p>Kerja bareng, bagi beban dengan adil. · Proyek DDP1, Fakultas Ilmu Komputer Universitas Indonesia</p>'
        '</footer></div>')


# ===========================================================================
# Login & daftar
# ===========================================================================

def auth_page(register, message=''):
    path = '/register' if register else '/login'
    title = 'Buat akun' if register else 'Masuk ke akun'
    subtitle = ('Satu akun untuk semua tugas kelompok dan jadwal kuliahmu.' if register
                else 'Selamat datang kembali. Lanjutkan kerja kelompokmu.')
    fields = ''
    if register:
        fields += field('Nama lengkap', 'name', extra='required maxlength="80" autocomplete="name" placeholder="Nama yang dilihat tim"')
    fields += field('Email', 'email', 'email', extra='required maxlength="160" autocomplete="email" placeholder="nama@ui.ac.id"')
    fields += ui.password_field('Password', extra=f'required minlength="8" maxlength="128" autocomplete="{"new-password" if register else "current-password"}"',
                                hint='Minimal 8 karakter.' if register else '')
    switch = ('Sudah punya akun? <a href="/login">Masuk</a>' if register
              else 'Belum punya akun? <a href="/register">Daftar gratis</a>')
    benefits = ['Pembagian tugas yang transparan', 'Waktu rapat dari kalender semua anggota',
                'Kontribusi tim yang terukur, bukan tebak-tebakan']
    benefit_items = ''.join(f'<li>{icon("check", 16)}{b}</li>' for b in benefits)
    error_cat = (f'<div class="auth-alert">{ui.cat_mini("shy", 56)}{ui.alert(message)}</div>' if message else '')
    return (
        '<div class="auth">'
        f'<section class="auth-panel">{ui.brand()}<div><span class="hero-tag">{icon("sparkles", 14)} ANTI MATIL</span>'
        f'<h2>Fair work.<br>Better teamwork.</h2>'
        f'<p>Kerja bareng, bagi beban dengan adil.</p><ul class="check-list">{benefit_items}</ul></div>'
        f'<div class="auth-cat">{ui.cat_mini("happy" if register else "", 150)}'
        f'<p class="auth-cat-say">{"Meow~ Selamat bergabung!" if register else "Meow~ Cungpruy kangen timmu!"}</p></div>'
        '<p class="auth-foot">ANTI MATIL · DDP1 Fasilkom UI</p></section>'
        f'<section class="auth-form"><div class="auth-card"><a class="back-link" href="/">{icon("arrow-left", 16)}Beranda</a>'
        f'<h1>{title}</h1><p class="page-subtitle">{subtitle}</p>'
        f'{error_cat}'
        f'<form method="post" action="{path}" class="stack">{fields}'
        f'{button("Daftar" if register else "Login", "primary btn-block btn-lg")}</form>'
        f'<p class="auth-switch">{switch}</p></div></section></div>')


# ===========================================================================
# Dashboard pribadi
# ===========================================================================

def greeting(now=None):
    hour = (now or datetime.now()).hour
    if hour < 11:
        return 'Selamat pagi'
    if hour < 15:
        return 'Selamat siang'
    if hour < 18:
        return 'Selamat sore'
    return 'Selamat malam'


def task_row(project, task, today, show_project=True, form=None, next_url=''):
    done = task['status'] == 'Done'
    project_html = (f'<a class="muted-link" href="/p/{project["id"]}/tasks">{e(project["title"])}</a>'
                    if show_project else '')
    tone = deadline_tone(task['deadline'], done, today)
    deadline = badge(relative_deadline(task['deadline'], today) if not done else format_date(task['deadline']),
                     tone, 'clock')
    action = status_form(form, project['id'], task, next_url) if form else ui.status_badge(task['status'])
    return (f'<li class="task-row{" is-done" if done else ""}"><span class="status-dot status-{task["status"].lower().replace(" ", "-")}"></span>'
            f'<div class="task-row-main"><strong>{e(task["title"])}</strong>'
            f'<span class="task-row-meta">{project_html}{ui.difficulty_badge(task["difficulty"])}'
            f'<span class="meta">{icon("clock", 14)}{ui.hours(task["hours"])} jam</span></span></div>'
            f'{deadline}{action}</li>')


def event_item(event):
    cat = event['category']
    cat_index = EVENT_CATEGORIES.index(cat) if cat in EVENT_CATEGORIES else 6
    return (f'<li class="agenda-item"><span class="agenda-bar cat-{cat_index}"></span>'
            f'<div><strong>{e(event["title"])}</strong><span class="meta">{clock(event["start"])}–{clock(event["end"])} · {e(cat)}</span></div></li>')


def dashboard_page(user, summaries, today_events, meetings, form, today):
    first_name = display_name(user['name']).split()[0] if user['name'].split() else user['name']
    my_tasks = [(s['p'], t) for s in summaries for t in s['d']['tasks'] if t['pic'] == s['mine']]
    active = [(p, t) for p, t in my_tasks if t['status'] != 'Done']
    done_count = len(my_tasks) - len(active)
    due_soon = [x for x in active if (ui.to_date(x[1]['deadline']) or today) <= today + timedelta(days=7)]
    completion = round(done_count / len(my_tasks) * 100) if my_tasks else 0

    # --- ringkasan di bawah judul
    if not summaries:
        summary_text = 'Mulai dengan membuat project atau bergabung lewat kode undangan.'
    elif active:
        summary_text = f'Kamu punya {len(active)} tugas aktif' + (
            f', {len(due_soon)} di antaranya jatuh tempo minggu ini.' if due_soon else '.')
    else:
        summary_text = 'Tidak ada tugas aktif. Kerja bagus!'
    day_text = f'{DAYS[today.weekday()]}, {format_date(today, True)}'

    add_task_menu = ''
    if summaries:
        links = ''.join(f'<a href="/p/{s["p"]["id"]}/tasks?add=1">{e(s["p"]["title"])}</a>' for s in summaries)
        add_task_menu = (f'<details class="menu"><summary class="btn btn-secondary">{icon("check-square", 16)}'
                         f'<span>Tambah tugas</span>{icon("chevron-down", 14)}</summary>'
                         f'<div class="menu-list" role="menu"><p class="menu-label">Pilih project</p>{links}</div></details>')
    actions = (link_button('Tambah jadwal', '/calendar?add=1', 'secondary', 'calendar') + add_task_menu +
               open_button('modal-join', 'Gabung', 'secondary', 'login') +
               open_button('modal-create', 'Project baru', 'primary', 'plus'))
    overdue = [x for x in active if (ui.to_date(x[1]['deadline']) or today) < today]
    cat_expr = 'shy' if overdue else ('happy' if my_tasks and not active else '')
    header = ('<section class="dash-hero">' +
              page_header(f'{greeting()}, {first_name}', f'{day_text} · {e(summary_text)}', actions,
                          eyebrow='Dashboard pribadi') +
              f'<div class="dash-hero-cat">{ui.cat_mini(cat_expr, 112)}</div></section>')
    cat_lines = [f'Meow~ {greeting()}, {first_name}! {summary_text}']
    if overdue:
        cat_lines.append(f'Ada {len(overdue)} tugas terlambat nih. Yuk kerjain yang paling dekat dulu!')
    elif due_soon:
        cat_lines.append(f'{len(due_soon)} tugas jatuh tempo minggu ini. Cungpruy temenin ya!')
    if today_events:
        cat_lines.append(f'Hari ini kamu punya {len(today_events)} kegiatan di kalender.')
    header += ui.cat_say(cat_lines, 'warn' if overdue else 'ok', cat_expr)

    stats = ('<div class="stats">' +
             stat('Project aktif', len(summaries), icon_name='folder') +
             stat('Tugas aktif', len(active), icon_name='check-square') +
             stat('Jatuh tempo ≤ 7 hari', len(due_soon), icon_name='clock', tone='warning' if due_soon else 'accent') +
             f'<div class="stat">{ring(completion, 44, "success")}<div><span class="stat-label">Tugasku selesai</span>'
             f'<strong class="stat-value">{done_count}/{len(my_tasks)}</strong></div></div>' +
             '</div>')

    # --- tugas saya, dikelompokkan berdasarkan deadline
    groups = [('Terlambat', [x for x in active if (ui.to_date(x[1]['deadline']) or today) < today]),
              ('7 hari ke depan', [x for x in active if today <= (ui.to_date(x[1]['deadline']) or today) <= today + timedelta(days=7)]),
              ('Nanti', [x for x in active if (ui.to_date(x[1]['deadline']) or today) > today + timedelta(days=7)])]
    task_html = ''
    for label, items in groups:
        if not items:
            continue
        items.sort(key=lambda x: x[1]['deadline'])
        rows = ''.join(task_row(p, t, today, form=form, next_url='/') for p, t in items[:6])
        task_html += f'<div class="group"><p class="group-label">{label} <span>{len(items)}</span></p><ul class="task-list">{rows}</ul></div>'
    if not task_html:
        task_html = empty_state('check-circle', 'Tidak ada tugas aktif',
                                'Tugas yang ditugaskan kepadamu di semua project akan muncul di sini.')
    tasks_card = card('Tugas saya', task_html, link_button('Lihat semua', '/my-tasks', 'ghost btn-sm'),
                      icon_name='check-square')

    # --- daftar project
    if summaries:
        rows = ''
        for s in summaries:
            p, summ = s['p'], s['stats']['summary']
            label, tone = project_status(summ, p['deadline'], today)
            rows += (f'<li><a class="project-row" href="/p/{p["id"]}"><span class="dot" style="--dot:{ui.project_color(p["id"])}"></span>'
                     f'<div class="project-row-main"><strong>{e(p["title"])}</strong><span class="meta">{e(p["course"])}</span></div>'
                     f'<div class="project-row-progress">{progress(summ["progress_pct"])}<span class="meta">{summ["progress_pct"]:.0f}%</span></div>'
                     f'{badge(label, tone)}{avatar_stack(m["name"] for m in s["d"]["members"])}</a></li>')
        projects_html = f'<ul class="project-list">{rows}</ul>'
    else:
        projects_html = empty_state('folder', 'Belum ada project',
                                    'Buat project untuk tugas kelompokmu atau gabung dengan kode undangan dari teman.',
                                    '<div class="row-actions">' + open_button('modal-create', 'Buat project') +
                                    open_button('modal-join', 'Gabung project', 'secondary', 'login') + '</div>')
    projects_card = card('Project aktif', projects_html, link_button('Semua project', '/projects', 'ghost btn-sm'),
                         icon_name='folder')

    # --- kolom kanan: hari ini, rapat, deadline project
    today_html = (f'<ul class="agenda">{"".join(event_item(ev) for ev in today_events)}</ul>' if today_events
                  else '<p class="muted">Tidak ada kegiatan terjadwal hari ini.</p>')
    today_card = card('Hari ini', today_html, link_button('Kalender', '/calendar', 'ghost btn-sm'),
                      subtitle=day_text, icon_name='calendar')
    if meetings:
        items = ''.join(
            f'<li class="agenda-item"><span class="date-chip"><small>{ui.DAY_SHORT[ev["day"]]}</small>'
            f'<strong>{ui.to_date(ev["on_date"]).day}</strong></span><div><strong>{e(ev["title"])}</strong>'
            f'<span class="meta">{format_date(ev["on_date"])} · {clock(ev["start"])}–{clock(ev["end"])}</span></div></li>'
            for ev in meetings)
        meetings_html = f'<ul class="agenda">{items}</ul>'
    else:
        meetings_html = '<p class="muted">Belum ada rapat. Cari waktu yang cocok di tab Schedule pada project.</p>'
    meetings_card = card('Rapat mendatang', meetings_html, icon_name='users')
    deadlines = sorted((s['p'] for s in summaries if (ui.to_date(s['p']['deadline']) or today) >= today),
                       key=lambda p: p['deadline'])[:4]
    deadline_html = ''.join(
        f'<li class="agenda-item"><span class="date-chip"><small>{ui.MONTHS[ui.to_date(p["deadline"]).month - 1]}</small>'
        f'<strong>{ui.to_date(p["deadline"]).day}</strong></span><div><strong>{e(p["title"])}</strong>'
        f'<span class="meta">{relative_deadline(p["deadline"], today)}</span></div></li>' for p in deadlines)
    deadline_card = card('Deadline project', f'<ul class="agenda">{deadline_html}</ul>' if deadlines
                         else '<p class="muted">Tidak ada deadline project mendatang.</p>', icon_name='flag')

    return (header + stats +
            f'<div class="dash-grid"><div class="stack-lg">{tasks_card}{projects_card}</div>'
            f'<div class="stack-lg">{today_card}{meetings_card}{deadline_card}</div></div>' +
            create_project_modal(form) + join_project_modal(form))


# ===========================================================================
# My Projects
# ===========================================================================

def project_card(s, today):
    p, summ, members = s['p'], s['stats']['summary'], s['d']['members']
    label, tone = project_status(summ, p['deadline'], today)
    desc = f'<p class="project-desc">{e(p["description"])}</p>' if p['description'] else '<p class="project-desc muted">Tanpa deskripsi.</p>'
    role = badge('Owner', 'accent') if s['owner'] else ''
    return (f'<a class="project-card" href="/p/{p["id"]}" style="--dot:{ui.project_color(p["id"])}">'
            f'<div class="project-card-top"><span class="eyebrow">{e(p["course"])}</span>{badge(label, tone)}</div>'
            f'<h3>{e(p["title"])}</h3>{desc}'
            f'<div class="project-progress"><div class="split"><span class="meta">{summ["done_count"]}/{summ["total_tasks"]} tugas selesai</span>'
            f'<strong>{summ["progress_pct"]:.0f}%</strong></div>{progress(summ["progress_pct"], "success" if label == "Selesai" else "accent")}</div>'
            f'<div class="project-card-foot">{avatar_stack(m["name"] for m in members)}'
            f'<span class="meta">{icon("calendar", 14)}{format_date(p["deadline"], True)}</span>{role}</div></a>')


def projects_page(summaries, form, today, auto_create=False, auto_join=False):
    actions = open_button('modal-join', 'Gabung dengan kode', 'secondary', 'login') + open_button('modal-create', 'Project baru')
    header = page_header('My Projects', 'Semua project kelompok yang kamu ikuti.', actions)
    if summaries:
        body = '<div class="project-grid">' + ''.join(project_card(s, today) for s in summaries) + '</div>'
    else:
        body = card(body=empty_state(
            'folder', 'Belum ada project',
            'Project adalah ruang kerja untuk satu tugas kelompok: tugas, anggota, jadwal rapat, dan evaluasi.',
            '<div class="row-actions">' + open_button('modal-create', 'Buat project') +
            open_button('modal-join', 'Gabung dengan kode', 'secondary', 'login') + '</div>'))
    return header + body + create_project_modal(form, auto_create) + join_project_modal(form, auto_join)


# ===========================================================================
# My Tasks
# ===========================================================================

def my_tasks_page(summaries, form, today):
    my_tasks = [(s['p'], t) for s in summaries for t in s['d']['tasks'] if t['pic'] == s['mine']]
    header = page_header('My Tasks', 'Tugas yang menjadi tanggung jawabmu di semua project.')
    search_html = '''
    <div class="search-tools">
        <input type="search"
            id="my-task-search"
            placeholder="Cari tugas atau nama project..."
            aria-label="Cari tugas">
    </div>
    '''
    if not my_tasks:
        return header + search_html + card(body=empty_state(
            'inbox', 'Belum ada tugas untukmu',
            'Saat anggota tim menunjukmu sebagai PIC sebuah tugas, tugas itu akan muncul di sini.',
            link_button('Buka My Projects', '/projects', 'secondary', 'folder')))
    active = [x for x in my_tasks if x[1]['status'] != 'Done']
    done = [x for x in my_tasks if x[1]['status'] == 'Done']

    def due(x):
        return ui.to_date(x[1]['deadline']) or today
    groups = [('Terlambat', 'alert', [x for x in active if due(x) < today]),
              ('7 hari ke depan', 'clock', [x for x in active if today <= due(x) <= today + timedelta(days=7)]),
              ('Nanti', 'calendar', [x for x in active if due(x) > today + timedelta(days=7)])]
    html = ''
    for label, ic, items in groups:
        if items:
            items.sort(key=lambda x: x[1]['deadline'])
            rows = ''.join(task_row(p, t, today, form=form, next_url='/my-tasks') for p, t in items)
            html += card(f'{label} · {len(items)}', f'<ul class="task-list">{rows}</ul>', icon_name=ic)
    if done:
        rows = ''.join(task_row(p, t, today, form=form, next_url='/my-tasks') for p, t in done)
        html += (f'<details class="card collapsible"><summary><span class="card-icon">{icon("check-circle", 18)}</span>'
                 f'<h2>Selesai · {len(done)}</h2>{icon("chevron-down", 16)}</summary><ul class="task-list">{rows}</ul></details>')
    pct = round(len(done) / len(my_tasks) * 100)
    stats = ('<div class="stats">' + stat('Aktif', len(active), icon_name='check-square') +
             stat('Terlambat', len(groups[0][2]), icon_name='alert', tone='danger' if groups[0][2] else 'accent') +
             stat('Selesai', f'{len(done)} ({pct}%)', icon_name='check-circle', tone='success') + '</div>')
    return header + search_html + stats + html + '<p id="my-task-search-empty" class="card muted" hidden>Tidak ada tugas yang cocok dengan pencarianmu.</p>'


# ===========================================================================
# My Calendar
# ===========================================================================

def category_index(category):
    return EVENT_CATEGORIES.index(category) if category in EVENT_CATEGORIES else len(EVENT_CATEGORIES) - 1


def event_fields(week, event=None, day=0, start='08:00', end='10:00'):
    """Field form tambah/edit jadwal. Nama field sama dengan yang diperiksa server."""
    title = event['title'] if event else ''
    category = event['category'] if event else 'Kuliah'
    day = event['day'] if event else day
    start = clock(event['start']) if event else start
    end = clock(event['end']) if event else end
    recurring = event['on_date'] is None if event else True
    cats = [(c, c) for c in EVENT_CATEGORIES]
    return (field('Nama kegiatan', 'title', value=title, extra='required maxlength="100" placeholder="Misal: Kuliah DDP1"') +
            '<div class="form-grid">' + select('Kategori', 'category', cats, category) +
            select('Hari', 'day', list(enumerate(DAYS)), day) + '</div>' +
            '<div class="form-grid">' + field('Mulai', 'start', 'time', start, 'required') +
            field('Selesai', 'end', 'time', end, 'required') + '</div>' +
            hidden('week', week) +
            f'<label class="check"><input type="checkbox" name="recurring" value="1"{" checked" if recurring else ""}>'
            '<span>Ulangi setiap minggu <small class="hint">Matikan untuk kegiatan sekali saja di minggu ini.</small></span></label>'
            '<p class="conflict-hint" data-conflict-hint hidden></p>')


def calendar_page(events, week, ready, form, today, auto_add=False):
    prev_week, next_week = week - timedelta(days=7), week + timedelta(days=7)
    this_week = today - timedelta(days=today.weekday())

    # Rentang jam grid: minimal 07:00–22:00, diperluas jika ada kegiatan di luar itu.
    grid_start = min([7 * 60] + [ev['start'] // 60 * 60 for ev in events])
    grid_end = max([22 * 60] + [-(-ev['end'] // 60) * 60 for ev in events])
    hours = list(range(grid_start, grid_end, 60))

    actions = open_button('modal-event-new', 'Tambah jadwal')
    header = page_header('My Calendar', 'Jadwal kuliah, praktikum, organisasi, dan kegiatan pribadimu. '
                                        'Hanya status sibuk/kosong yang dilihat tim.', actions)
    legend = ''.join(f'<span class="legend-item"><span class="legend-dot cat-{i}"></span>{c}</span>'
                     for i, c in enumerate(EVENT_CATEGORIES))
    today_btn = link_button('Hari ini', f'?week={this_week}', 'secondary btn-sm') if week != this_week else ''
    toolbar = (f'<div class="cal-toolbar"><div class="row-actions">'
               f'<a class="btn btn-secondary btn-icon btn-sm" href="?week={prev_week}" aria-label="Minggu sebelumnya">{icon("chevron-left", 18)}</a>'
               f'<a class="btn btn-secondary btn-icon btn-sm" href="?week={next_week}" aria-label="Minggu berikutnya">{icon("chevron-right", 18)}</a>'
               f'{today_btn}<h2 class="cal-title">{week_label(week)}</h2></div><div class="legend">{legend}</div></div>')

    if ready:
        banner = (f'<div class="banner banner-success">{icon("check-circle", 20)}<div><strong>Ketersediaan minggu ini sudah dikonfirmasi</strong>'
                  '<p>Timmu bisa melihat kapan kamu kosong (tanpa detail kegiatan). Jadwal yang kamu ubah tetap langsung terhitung.</p></div></div>')
    else:
        banner = (f'<div class="banner banner-accent">{icon("info", 20)}<div><strong>Konfirmasi ketersediaan minggu ini</strong>'
                  '<p>Setelah jadwal lengkap, konfirmasi agar Schedule Matcher menghitungmu. Waktu tanpa kegiatan '
                  'pukul 07.00–22.00 dianggap tersedia.</p></div>' +
                  form('/calendar/confirm', hidden('week', week) + button('Konfirmasi minggu ini', 'primary', 'check'), cls='inline-form') +
                  '</div>')

    head = '<div class="cal-corner"></div>'
    for i in range(7):
        d = week + timedelta(days=i)
        cls = ' is-today' if d == today else ''
        head += f'<div class="cal-dayhead{cls}"><small>{ui.DAY_SHORT[i]}</small><strong>{d.day}</strong></div>'
    times = ''.join(f'<span>{clock(h)}</span>' for h in hours)
    columns = ''
    modals = ''
    for i in range(7):
        d = week + timedelta(days=i)
        blocks = ''
        for ev in events:
            if ev['day'] != i:
                continue
            top = (ev['start'] - grid_start) / 60
            height = (ev['end'] - ev['start']) / 60
            short = ' is-short' if height < 0.75 else ''
            repeat = icon('repeat', 12, 'Mingguan') if ev['on_date'] is None else ''
            inner = (f'<strong>{e(ev["title"])}</strong>'
                     f'<span>{clock(ev["start"])}–{clock(ev["end"])} {repeat}</span>')
            style = f'style="--s:{top:.3f};--d:{height:.3f}"'
            cls = f'cal-event cat-{category_index(ev["category"])}{short}'
            if ev['pid'] is None:
                blocks += (f'<button type="button" class="{cls}" {style} data-open="ev-{ev["id"]}" '
                           f'aria-label="Edit {e(ev["title"])}, {DAYS[i]} {clock(ev["start"])}–{clock(ev["end"])}">{inner}</button>')
                delete = form('/event/delete', hidden('id', ev['id']) + hidden('week', week) +
                              button('Hapus', 'danger-ghost', 'trash', 'data-confirm="Hapus jadwal ini?"'), cls='inline-form')
                edit = form('/event/edit', hidden('id', ev['id']) + event_fields(week, ev) +
                            f'<div class="form-actions">{button("Simpan perubahan", "primary", "check")}</div>')
                modals += modal(f'ev-{ev["id"]}', 'Edit jadwal', edit + f'<div class="modal-danger">{delete}</div>',
                                'Mingguan' if ev['on_date'] is None else f'Sekali · {format_date(ev["on_date"], True)}')
            else:
                blocks += (f'<div class="{cls} is-project" {style} title="Rapat project · otomatis dari Schedule Matcher">'
                           f'{inner}</div>')
        now_line = ''
        if d == today:
            now = datetime.now()
            now_min = now.hour * 60 + now.minute
            if grid_start <= now_min <= grid_end:
                now_line = f'<div class="cal-now" style="--s:{(now_min - grid_start) / 60:.3f}"></div>'
        cls = ' is-today' if d == today else ''
        columns += (f'<div class="cal-day{cls}" data-day="{i}" aria-label="{DAYS[i]} {format_date(d)}">'
                    f'{blocks}{now_line}</div>')
    grid = (f'<div class="cal-scroll"><div class="cal" style="--rows:{len(hours)}" data-grid-start="{grid_start}">'
            f'<div class="cal-head">{head}</div><div class="cal-body"><div class="cal-times">{times}</div>{columns}</div>'
            '</div></div><p class="hint">Klik area kosong di kalender untuk menambah jadwal pada jam tersebut.</p>')

    # Data untuk peringatan bentrok di browser. Server tetap memeriksa ulang saat disimpan.
    data = [{'id': ev['id'], 'title': ev['title'], 'day': ev['day'], 'start': ev['start'], 'end': ev['end'],
             'recurring': ev['on_date'] is None} for ev in events]
    data_json = json.dumps(data).replace('<', '\\u003c')
    add_form = form('/event/add', event_fields(week) +
                    f'<div class="form-actions">{button("Batal", "ghost", attrs="data-close", button_type="button")}'
                    f'{button("Tambah jadwal", "primary", "plus")}</div>')
    add_modal = modal('modal-event-new', 'Tambah jadwal', add_form, f'Minggu {week_label(week)}')
    if auto_add:
        add_modal = add_modal.replace('<dialog', '<dialog data-autoopen', 1)
    cal_say = (['Purr~ Ketersediaan minggu ini sudah dikonfirmasi. Tim bisa cari waktu rapat!'] if ready else
               ['Meow~ Jangan lupa konfirmasi ketersediaan minggu ini ya, biar Schedule Matcher menghitungmu.'])
    cal_say.append('Klik area kosong di kalender untuk menambah jadwal dengan cepat.')
    return (ui.cat_say(cal_say, 'ok' if ready else 'warn', 'happy' if ready else '') +
            header + banner + card(body=toolbar + grid, cls='cal-card') + add_modal + modals +
            f'<script type="application/json" id="calendar-data">{data_json}</script>')


# ===========================================================================
# Settings
# ===========================================================================

def settings_page(user, form):
    header = page_header('Settings', 'Kelola profil dan preferensi beban kerjamu.')
    profile = form('/settings',
                   f'<div class="profile-row">{avatar(user["name"], "lg")}<div><strong>{e(user["name"])}</strong>'
                   f'<span class="meta">{e(user["email"])}</span></div></div>' +
                   field('Nama tampilan', 'name', value=user['name'], extra='required maxlength="80" autocomplete="name"',
                         hint='Nama ini dilihat anggota tim di semua project.') +
                   f'<label class="field"><span class="field-label">Email</span><input type="email" value="{e(user["email"])}" disabled>'
                   '<small class="hint">Email digunakan untuk login dan tidak dapat diubah.</small></label>' +
                   f'<div class="form-actions">{button("Simpan profil", "primary", "check")}</div>')
    capacity = form('/settings',
                    field('Jam tersedia per minggu (per project)', 'capacity', 'number', user['capacity'],
                          'min="1" max="80" step="0.5" required',
                          hint='Antara 1 sampai 80 jam. Contoh: 10 berarti kamu sanggup mengerjakan sekitar 10 jam tugas per minggu.') +
                    f'<div class="form-actions">{button("Simpan kapasitas", "primary", "check")}</div>')
    explain = ('<ul class="explain-list">'
               f'<li>{icon("scale", 16)}<span>Kapasitas dipakai untuk menghitung <strong>Fairness Index</strong> dan status '
               'Overload/Underload di setiap project.</span></li>'
               f'<li>{icon("info", 16)}<span>Nilai ini diatur manual dan berlaku <strong>per project</strong>, '
               'bukan dihitung otomatis dari kalender.</span></li></ul>')
    cat_name = user['cat_name'] if 'cat_name' in user.keys() and user['cat_name'] else 'Cungpruy'
    cat_color = user['cat_color'] if 'cat_color' in user.keys() and user['cat_color'] in ui.CAT_COLORS else 'oren'
    color_label = ui.CAT_COLORS[cat_color][0]
    mascot_form = form('/settings',
                       f'<div class="profile-row">{ui.cat_mini("happy", 64)}<div><strong>{e(cat_name)}</strong>'
                       f'<span class="meta">Warna: {e(color_label)} · Maskot penjaga tim</span></div></div>' +
                       field('Nama kucing maskot', 'cat_name', value=cat_name, extra='required maxlength="24"',
                             hint='Maksimal 24 karakter.') +
                       f'<div class="field"><span class="field-label">Warna bulu &amp; kalung</span>'
                       f'{ui.cat_color_swatches(cat_color, "cat-swatches is-lg")}'
                       '<small class="hint">Klik lingkaran warna untuk langsung preview di semua kucing.</small></div>' +
                       f'<div class="form-actions">{button("Simpan kustomisasi kucing", "primary", "check")}</div>')
    return (header + '<div class="settings-grid">' +
            card('Profil', profile, icon_name='user') +
            card('Kapasitas kerja', capacity + explain, icon_name='clock') +
            card('Maskot kucing', mascot_form, icon_name='sparkles') + '</div>')


# ===========================================================================
# Workspace project: kerangka + tab
# ===========================================================================

PROJECT_TABS = [('overview', '', 'layout', 'Overview'), ('tasks', '/tasks', 'check-square', 'Tasks'),
                ('team', '/team', 'users', 'Members'), ('fairness', '/fairness', 'scale', 'Fairness'),
                ('barter', '/barter', 'repeat', 'Barter'), ('schedule', '/schedule', 'grid', 'Schedule'),
                ('discussion', '/discussion', 'message', 'Discussion'), ('review', '/review', 'star', 'Peer Review'),
                ('activity', '/activity', 'clock', 'Activity Log')]


def project_shell(ctx, tab, content):
    p, d = ctx['p'], ctx['d']
    today = ctx['today']
    deadline = badge(f'{format_date(p["deadline"], True)} · {relative_deadline(p["deadline"], today)}',
                     deadline_tone(p['deadline'], ctx['stats']['summary']['progress_pct'] >= 100, today), 'flag')
    role = badge('Owner', 'accent', 'shield') if ctx['owner'] else badge('Member', 'neutral', 'user')
    actions = open_button('modal-invite', 'Undang anggota', 'secondary', 'link')
    deadline_modal = ''
    if ctx['owner']:
        # Owner dapat mengubah deadline project; badge deadline juga bisa diklik.
        deadline = (f'<button type="button" class="badge-button" data-open="modal-deadline" '
                    f'aria-label="Ubah deadline project" title="Ubah deadline project">{deadline}{icon("edit", 14)}</button>')
        actions = open_button('modal-deadline', 'Ubah deadline', 'secondary', 'calendar') + actions
        current_tab = next((suffix for key, suffix, _, _ in PROJECT_TABS if key == tab), '')
        deadline_form = ctx['form'](ctx['base'] + '/deadline',
                                    hidden('tab', current_tab) +
                                    field('Deadline project', 'deadline', 'date', p['deadline'], 'required',
                                          hint='Deadline tugas yang sudah ada tidak ikut berubah.') +
                                    f'<div class="form-actions">{button("Batal", "ghost", attrs="data-close", button_type="button")}'
                                    f'{button("Simpan deadline", "primary", "check")}</div>')
        deadline_modal = modal('modal-deadline', 'Ubah deadline project', deadline_form,
                               f'Saat ini: {format_date(p["deadline"], True)} ({relative_deadline(p["deadline"], today)})')
    invite_body = (f'<p>Bagikan kode ini ke teman yang sudah punya akun ANTI MATIL. Mereka bisa bergabung lewat '
                   f'<strong>My Projects → Gabung dengan kode</strong>.</p>'
                   f'<div class="code-box"><code data-copy-source>{e(p["code"])}</code>'
                   f'{button("Salin", "secondary", "copy", "data-copy", "button")}</div>')
    header = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb"><a href="/projects">My Projects</a>{icon("chevron-right", 14)}'
        f'<span aria-current="page">{e(p["title"])}</span></nav>'
        '<header class="project-header"><div class="project-title">'
        f'<span class="project-mark" style="--dot:{ui.project_color(p["id"])}">{e(ui.initials(p["title"]))}</span>'
        f'<div><p class="eyebrow">{e(p["course"])}</p><h1>{e(p["title"])}</h1>'
        f'<div class="project-meta">{deadline}{role}{avatar_stack(m["name"] for m in d["members"])}'
        f'<span class="meta">{len(d["members"])} anggota</span></div></div></div>'
        f'<div class="page-actions">{actions}</div></header>')
    if p['description']:
        header += f'<p class="project-description">{e(p["description"])}</p>'
    counts = {'tasks': len(d['tasks']), 'discussion': len(d['comments'])}
    tabs = ''
    for key, suffix, ic, label in PROJECT_TABS:
        count = f'<span class="tab-count">{counts[key]}</span>' if counts.get(key) else ''
        current = ' aria-current="page"' if key == tab else ''
        tabs += f'<a class="tab" href="{ctx["base"]}{suffix}"{current}>{icon(ic, 16)}<span>{label}</span>{count}</a>'
    return (header + f'<nav class="tabs" aria-label="Bagian project">{tabs}</nav>'
            f'<div class="tab-panel">{content}</div>' +
            modal('modal-invite', 'Undang anggota', invite_body, 'Kode undangan project') + deadline_modal)


# --- Overview ----------------------------------------------------------------

def fairness_tone(status):
    return {'Well Balanced': 'success', 'Needs Improvement': 'warning',
            'High Imbalance': 'danger'}.get(status, 'neutral')


def comment_html(comment, mine):
    is_mine = comment['author'] == mine
    when = ui.format_timestamp(comment['created_at']) if comment.get('created_at') else ''
    time_html = f'<time datetime="{e(comment["created_at"])}">{when}</time>' if when else ''
    you = ' <span class="you">(kamu)</span>' if is_mine else ''
    return (f'<li class="message{" is-mine" if is_mine else ""}">{avatar(comment["author"])}'
            f'<div class="message-body"><div class="message-head"><strong>{e(display_name(comment["author"]))}{you}</strong>{time_html}</div>'
            f'<p>{e(comment["text"])}</p></div></li>')


def overview_tab(ctx):
    d, s, base, today = ctx['d'], ctx['stats']['summary'], ctx['base'], ctx['today']
    f = s['fairness_index']
    status = get_fairness_status(f)
    stats = ('<div class="stats">' +
             f'<div class="stat">{ring(s["progress_pct"], 44, "success")}<div><span class="stat-label">Progress</span>'
             f'<strong class="stat-value">{s["done_count"]}/{s["total_tasks"]} tugas</strong></div></div>' +
             stat('To Do', s['todo_count'], icon_name='inbox', tone='neutral') +
             stat('In Progress', s['in_progress_count'], icon_name='clock') +
             stat('Fairness Index', f if f is not None else '—', badge(status, fairness_tone(status)),
                  icon_name='scale', tone=fairness_tone(status)) + '</div>')
    upcoming = sorted((t for t in d['tasks'] if t['status'] != 'Done'), key=lambda t: t['deadline'])[:5]
    if upcoming:
        rows = ''.join(
            f'<li class="task-row"><span class="status-dot status-{t["status"].lower().replace(" ", "-")}"></span>'
            f'<div class="task-row-main"><strong>{e(t["title"])}</strong><span class="task-row-meta">{avatar(t["pic"], "xs")}'
            f'<span class="meta">{e(display_name(t["pic"]))}</span>{ui.status_badge(t["status"])}</span></div>'
            f'{badge(relative_deadline(t["deadline"], today), deadline_tone(t["deadline"], False, today), "clock")}</li>'
            for t in upcoming)
        upcoming_html = f'<ul class="task-list">{rows}</ul>'
    else:
        upcoming_html = empty_state('check-square', 'Belum ada tugas aktif', 'Tambahkan tugas dan tentukan PIC-nya.',
                                    link_button('Buka Tasks', base + '/tasks?add=1', 'secondary', 'plus'))
    meeting = ctx.get('next_meeting')
    if meeting:
        meeting_html = (f'<div class="agenda-item"><span class="date-chip"><small>{ui.DAY_SHORT[meeting["day"]]}</small>'
                        f'<strong>{ui.to_date(meeting["on_date"]).day}</strong></span><div><strong>{e(meeting["title"])}</strong>'
                        f'<span class="meta">{format_date(meeting["on_date"], True)} · {clock(meeting["start"])}–{clock(meeting["end"])}</span></div></div>')
    else:
        meeting_html = (f'<p class="muted">Belum ada rapat terjadwal.</p>'
                        f'{link_button("Cari waktu rapat", base + "/schedule", "secondary btn-sm", "grid")}')
    comments = d['comments'][-3:]
    discussion = (f'<ul class="messages compact">{"".join(comment_html(c, ctx["mine"]) for c in comments)}</ul>' if comments
                  else '<p class="muted">Belum ada pesan. Mulai diskusi dengan tim.</p>')
    return (stats + '<div class="dash-grid"><div class="stack-lg">' +
            card('Tugas berikutnya', upcoming_html, link_button('Semua tugas', base + '/tasks', 'ghost btn-sm'), icon_name='check-square') +
            card('Diskusi terbaru', discussion, link_button('Buka diskusi', base + '/discussion', 'ghost btn-sm'), icon_name='message') +
            '</div><div class="stack-lg">' +
            card('Keadilan beban', f'<div class="mini-fair">{ring(f or 0, 64, fairness_tone(status), str(f) if f is not None else "—")}'
                 f'<div><strong>{e(status)}</strong><p class="muted">{fairness_explanation(status)}</p></div></div>'
                 f'{link_button("Lihat Fairness Analytics", base + "/fairness", "secondary btn-sm btn-block", "arrow-right")}',
                 icon_name='scale') +
            card('Rapat berikutnya', meeting_html, icon_name='users') + '</div></div>')


# --- Tasks ---------------------------------------------------------------------

def task_fields(ctx, task=None):
    p = ctx['p']
    options = [(m['name'], display_name(m['name'])) for m in ctx['d']['members']]
    t = task or {}
    if task is None and len(options) >= 2:
        options = [('__auto__', 'Auto-pilih PIC (beban paling seimbang)')] + options
    default_pic = t.get('pic', '__auto__' if (task is None and len(ctx['d']['members']) >= 2) else ctx['mine'])
    return (field('Nama tugas', 'title', value=t.get('title', ''), extra='required maxlength="100" placeholder="Misal: Implementasi fitur login"') +
            textarea('Deskripsi', 'description', t.get('description', ''), 'maxlength="500" placeholder="Detail singkat (opsional)"') +
            '<div class="form-grid">' + select('PIC (penanggung jawab)', 'pic', options, default_pic) +
            field('Deadline', 'deadline', 'date', t.get('deadline', p['deadline']), 'required') + '</div>' +
            '<div class="form-grid">' +
            field('Estimasi jam', 'hours', 'number', t.get('hours', 2), 'required min="0.5" max="80" step="0.5"') +
            select('Kesulitan', 'difficulty', [(x, x) for x in DIFFICULTIES], t.get('difficulty', 'Medium')) + '</div>' +
            '<p class="hint">Skor beban = jam × bobot kesulitan (Easy 1.0 · Medium 1.5 · Hard 2.0). Pilih Auto-PIC agar sistem membagi otomatis ke anggota paling seimbang.</p>')


def task_card(ctx, t):
    base, today = ctx['base'], ctx['today']
    done = t['status'] == 'Done'
    can_update = ctx['owner'] or t['pic'] == ctx['mine']
    menu = ''
    edit_modal = ''
    if ctx['owner']:
        menu = ui.icon_button('more', f'Edit tugas {t["title"]}', f'data-open="task-{e(t["id"])}"')
        edit = ctx['form'](base + '/task/edit', hidden('id', t['id']) + task_fields(ctx, t) +
                           f'<div class="form-actions">{button("Simpan perubahan", "primary", "check")}</div>')
        delete = ctx['form'](base + '/task/delete', hidden('id', t['id']) +
                             button('Hapus tugas', 'danger-ghost', 'trash', 'data-confirm="Hapus tugas ini? Tindakan ini tidak bisa dibatalkan."'),
                             cls='inline-form')
        edit_modal = modal(f'task-{t["id"]}', 'Edit tugas', edit + f'<div class="modal-danger">{delete}</div>')
    desc = f'<p class="task-desc">{e(t.get("description", ""))}</p>' if t.get('description') else ''
    deadline = badge(format_date(t['deadline']) if done else relative_deadline(t['deadline'], today),
                     deadline_tone(t['deadline'], done, today), 'clock')
    status = status_form(ctx['form'], ctx['p']['id'], t) if can_update else ui.status_badge(t['status'])
    mine = ' is-mine' if t['pic'] == ctx['mine'] else ''
    mine += {'To Do': ' st-todo', 'In Progress': ' st-progress', 'Done': ' st-done'}.get(t['status'], '')
    return (f'<article class="task-card{mine}"><div class="task-card-top"><h3>{e(t["title"])}</h3>{menu}</div>{desc}'
            f'<div class="task-meta">{ui.difficulty_badge(t["difficulty"])}<span class="meta">{icon("clock", 14)}{ui.hours(t["hours"])} jam</span>{deadline}</div>'
            f'<div class="task-card-foot"><span class="assignee">{avatar(t["pic"], "xs")}<span class="truncate">{e(display_name(t["pic"]))}</span></span>'
            f'{status}</div></article>' + edit_modal)


def tasks_tab(ctx, auto_add=False):
    d = ctx['d']
    add = ctx['form'](ctx['base'] + '/task/add', task_fields(ctx) +
                      f'<div class="form-actions">{button("Batal", "ghost", attrs="data-close", button_type="button")}'
                      f'{button("Tambah tugas", "primary", "plus")}</div>')
    add_modal = modal('modal-task-new', 'Tambah tugas', add, 'Semua anggota dapat menambah tugas.')
    if auto_add:
        add_modal = add_modal.replace('<dialog', '<dialog data-autoopen', 1)
    note = ('Sebagai owner, kamu bisa mengedit, menghapus, dan mengubah status semua tugas.' if ctx['owner']
            else 'Kamu bisa mengubah status tugas yang PIC-nya kamu. Edit dan hapus dilakukan oleh owner.')
    toolbar = (f'<div class="toolbar"><p class="muted">{icon("info", 16)} {note}</p>'
               f'{open_button("modal-task-new", "Tambah tugas")}</div>')
    columns = ''
    for status in TASK_STATUSES:
        tasks = sorted((t for t in d['tasks'] if t['status'] == status), key=lambda t: t['deadline'])
        cards = ''.join(task_card(ctx, t) for t in tasks)
        if not cards:
            cards = f'<p class="column-empty">{"Belum ada tugas." if status == "To Do" else "Kosong."}</p>'
        slug = status.lower().replace(' ', '-')
        columns += (f'<section class="column" aria-label="{status}"><header class="column-head">'
                    f'<span class="status-dot status-{slug}"></span><h2>{status}</h2><span class="tab-count">{len(tasks)}</span></header>'
                    f'<div class="column-body">{cards}</div></section>')
    if not d['tasks']:
        board = card(body=empty_state('check-square', 'Belum ada tugas',
                                      'Pecah project menjadi tugas kecil, tentukan PIC, estimasi jam, dan kesulitannya.',
                                      open_button('modal-task-new', 'Tambah tugas pertama')))
    else:
        board = f'<div class="board">{columns}</div>'
    return toolbar + board + add_modal


# --- Members -------------------------------------------------------------------

def members_tab(ctx):
    p, d, stats = ctx['p'], ctx['d'], ctx['stats']
    by_name = {m['name']: m for m in stats['members']}
    invite = (f'<p class="muted">Bagikan kode ini ke teman yang sudah punya akun. Mereka memasukkannya di '
              f'<strong>My Projects → Gabung dengan kode</strong>.</p>'
              f'<div class="code-box"><code data-copy-source>{e(p["code"])}</code>'
              f'{button("Salin kode", "secondary", "copy", "data-copy", "button")}</div>')
    rows = []
    for m in d['members']:
        ms = by_name.get(m['name'], {})
        you = ' <span class="you">(kamu)</span>' if m['name'] == ctx['mine'] else ''
        role = badge('Owner', 'accent', 'shield') if m['id'] == str(p['owner']) else badge('Member')
        rows.append([f'<span class="person">{avatar(m["name"])}<strong>{e(display_name(m["name"]))}</strong>{you}</span>',
                     role, f'{e(m["weekly_capacity"])} jam/minggu',
                     f'{ms.get("active_count", 0)} tugas · {ms.get("active_hours", 0)} jam',
                     badge(ms.get('status', '—'), status_tone(ms.get('status', '')))])
    members = table(['Anggota', 'Peran', 'Kapasitas', 'Beban aktif', 'Status'], rows)
    return ('<div class="settings-grid">' + card('Undang anggota', invite, icon_name='link') +
            card('Tentang kapasitas', '<p class="muted">Kapasitas adalah jam per minggu yang diatur setiap anggota di '
                 '<a href="/settings">Settings</a>. Angka ini dipakai untuk Fairness Index dan status beban.</p>',
                 icon_name='info') + '</div>' +
            card(f'Anggota tim · {len(d["members"])}', members, icon_name='users'))


# --- Fairness Analytics ----------------------------------------------------------

def status_tone(status):
    return {'Overload': 'danger', 'Underload': 'warning', 'Seimbang': 'success'}.get(status, 'neutral')


def fairness_explanation(status):
    return {
        'Well Balanced': 'Beban aktif tersebar merata dibanding kapasitas masing-masing anggota.',
        'Needs Improvement': 'Ada ketimpangan ringan. Perhatikan anggota dengan beban relatif tertinggi.',
        'High Imbalance': 'Beban menumpuk pada sebagian anggota. Pertimbangkan rekomendasi Auto-Balance.',
    }.get(status, 'Belum ada tugas aktif, jadi indeks belum bisa dihitung.')


def gauge(value, tone):
    """Setengah lingkaran 0–100 untuk Team Fairness Index."""
    pct = 0 if value is None else max(0, min(100, float(value)))
    text = '—' if value is None else f'{value}'
    # Panjang busur setengah lingkaran dengan r=80 adalah pi * 80 ≈ 251.3
    return (f'<div class="gauge tone-{tone}"><svg viewBox="0 0 200 116" aria-hidden="true">'
            '<path d="M20 100 A80 80 0 0 1 180 100" class="gauge-track"/>'
            f'<path d="M20 100 A80 80 0 0 1 180 100" class="gauge-value" stroke-dasharray="{pct * 2.513:.1f} 251.3"/>'
            '</svg><div class="gauge-label"><strong>' + e(text) + '</strong><span>dari 100</span></div>'
            '<div class="gauge-scale"><span>0</span><span>70</span><span>90</span><span>100</span></div></div>')


def compare_bar(label, before, after, unit='%', scale=150):
    """Dua batang: sebelum dan sesudah Auto-Balance."""
    def bar(value, cls):
        width = max(0, min(100, value / scale * 100))
        return f'<div class="cmp-track"><span class="{cls}" style="width:{width:.1f}%"></span><i style="left:{100 / scale * 100:.1f}%"></i></div>'
    return (f'<div class="cmp"><div class="split"><span>{label}</span><span class="meta">{before:g}{unit} → <strong>{after:g}{unit}</strong></span></div>'
            f'{bar(before, "cmp-before")}{bar(after, "cmp-after")}</div>')


def fairness_tab(ctx):
    stats, s, base = ctx['stats'], ctx['stats']['summary'], ctx['base']
    f = s['fairness_index']
    status = get_fairness_status(f)
    tone = fairness_tone(status)
    members = stats['members']
    overload = sum(1 for m in members if m['status'] == 'Overload')
    underload = sum(1 for m in members if m['status'] == 'Underload')
    cat_expr = {'Well Balanced': 'happy', 'High Imbalance': 'shy'}.get(status, '')

    hero = (
        '<section class="card fair-hero"><div class="fair-gauge">' + gauge(f, tone) +
        f'<div class="fair-cat">{ui.cat_mini(cat_expr, 92)}</div></div>' +
        f'<div class="fair-copy"><p class="eyebrow">Team Fairness Index {tip("Jains Fairness Index: 100 berarti rasio beban/kapasitas semua anggota sama. Semakin rendah, semakin timpang.")}</p>'
        f'<h2>{badge(status, tone)}</h2><p class="fair-lead">{fairness_explanation(status)}</p>'
        '<p class="muted">Dihitung dari skor aktif (jam × bobot kesulitan) dibagi kapasitas tiap anggota. '
        'Skor tinggi tidak berarti semua anggota bebas overload, jadi tetap cek status per anggota di bawah.</p>'
        '<div class="mini-stats">' +
        stat('Overload', overload, icon_name='alert', tone='danger' if overload else 'neutral') +
        stat('Underload', underload, icon_name='info', tone='warning' if underload else 'neutral') +
        stat('Jam aktif tim', s['active_hours'], icon_name='clock') + '</div></div></section>')

    avg_ratio = sum(m['workload_ratio'] for m in members) / len(members) if members else 0
    max_score = max([m['active_score'] + m['completed_score'] for m in members] + [1])
    scale = max([150] + [m['capacity_pct'] for m in members])
    rows = ''
    for m in members:
        relative = f'{m["workload_ratio"] / avg_ratio * 100:.0f}% dari rata-rata tim' if avg_ratio else 'Belum ada beban aktif'
        cap_width = min(100, m['capacity_pct'] / scale * 100)
        cap_tone = 'danger' if m['capacity_pct'] > 100 else ('warning' if m['capacity_pct'] >= 85 else 'accent')
        active_w = m['active_score'] / max_score * 100
        done_w = m['completed_score'] / max_score * 100
        you = ' <span class="you">(kamu)</span>' if m['name'] == ctx['mine'] else ''
        rows += (
            '<div class="member-load">'
            f'<div class="member-load-head"><span class="person">{avatar(m["name"])}<span><span><strong>{e(display_name(m["name"]))}</strong>{you}</span>'
            f'<span class="meta">{e(m["status_reason"])}</span></span></span>{badge(m["status"], status_tone(m["status"]))}</div>'
            '<div class="member-load-bars">'
            f'<div><div class="split"><span class="bar-label">Kapasitas waktu terpakai</span>'
            f'<span class="meta"><strong>{ui.hours(m["active_hours"])}</strong> / {m["weekly_capacity"]:g} jam · {m["capacity_pct"]:g}%</span></div>'
            f'<div class="cap-track tone-{cap_tone}"><span style="width:{cap_width:.1f}%"></span><i style="left:{100 / scale * 100:.1f}%" title="100% kapasitas"></i></div></div>'
            f'<div><div class="split"><span class="bar-label">Skor beban</span>'
            f'<span class="meta">aktif <strong>{m["active_score"]:g}</strong> · selesai <strong>{m["completed_score"]:g}</strong> · {relative}</span></div>'
            f'<div class="stack-track"><span class="seg-active" style="width:{active_w:.1f}%"></span>'
            f'<span class="seg-done" style="width:{done_w:.1f}%"></span></div></div>'
            '</div></div>')
    legend = ('<div class="legend"><span class="legend-item"><span class="legend-dot seg-active"></span>Skor aktif</span>'
              '<span class="legend-item"><span class="legend-dot seg-done"></span>Skor selesai</span>'
              '<span class="legend-item"><span class="legend-line"></span>Batas 100% kapasitas</span></div>')
    distribution = card('Distribusi beban anggota', rows + legend,
                        subtitle='Overload: >100% kapasitas atau >125% rata-rata tim · Underload: <75% rata-rata tim',
                        icon_name='chart')

    x = ctx.get('suggestion')
    if x:
        delta = round(x['fairness_after'] - x['fairness_before'], 2)
        apply_btn = (
            '<div class="form-actions" style="justify-content:flex-start">' +
            ctx['form'](base + '/balance', button('Terapkan rekomendasi', 'primary', 'sparkles',
                                                  'data-confirm="Pindahkan tugas ini sesuai rekomendasi?"'), cls='inline-form') +
            ctx['form'](base + '/balance', hidden('mode', 'all') +
                        button('Ratakan semua', 'secondary', 'scale',
                               'data-confirm="Jalankan Auto-Balance otomatis hingga beban tim seimbang?"'), cls='inline-form') +
            '</div>'
            if ctx['owner'] else f'<p class="muted">{icon("lock", 14)} Hanya owner yang dapat menerapkan rekomendasi.</p>')
        balance = card(
            'Smart Auto-Balance',
            f'<div class="move"><div class="move-task"><span class="eyebrow">Pindahkan tugas</span><strong>{e(x["task_title"])}</strong>'
            f'<span class="task-meta">{ui.difficulty_badge(x["task_difficulty"])}<span class="meta">{x["task_hours"]:g} jam · skor {x["task_score"]:g}</span></span></div>'
            f'<div class="move-people"><span class="person">{avatar(x["from_member"])}{e(display_name(x["from_member"]))}</span>'
            f'{icon("arrow-right", 18)}<span class="person">{avatar(x["to_member"])}{e(display_name(x["to_member"]))}</span></div></div>'
            '<div class="before-after">'
            f'<div class="ba-box"><span class="eyebrow">Before</span><strong>{x["fairness_before"]}</strong><span class="meta">Fairness</span></div>'
            f'{icon("arrow-right", 20)}'
            f'<div class="ba-box is-after"><span class="eyebrow">After</span><strong>{x["fairness_after"]}</strong>'
            f'<span class="meta">{"+" if delta >= 0 else ""}{delta} poin</span></div></div>' +
            compare_bar(f'Kapasitas {e(display_name(x["from_member"]))}', x['from_cap_before'], x['from_cap_after']) +
            compare_bar(f'Kapasitas {e(display_name(x["to_member"]))}', x['to_cap_before'], x['to_cap_after']) +
            f'<p class="muted">{e(x["reason"])}</p>{apply_btn}',
            subtitle='Rekomendasi otomatis yang tidak menurunkan fairness dan tidak membuat penerima overload.',
            icon_name='sparkles', cls='balance-card')
    else:
        balance = card('Smart Auto-Balance', empty_state(
            'check-circle', 'Tidak ada pemindahan yang disarankan',
            'Belum ada pemindahan aman yang meningkatkan pemerataan atau mengurangi overload.'), icon_name='sparkles')

    explain = (
        f'<details class="card collapsible"><summary><span class="card-icon">{icon("info", 18)}</span>'
        f'<h2>Cara membaca angka ini</h2>{icon("chevron-down", 16)}</summary><dl class="glossary">'
        '<dt>Skor aktif</dt><dd>Jumlah (estimasi jam × bobot kesulitan) dari tugas yang belum Done. Bobot: Easy 1.0, Medium 1.5, Hard 2.0.</dd>'
        '<dt>Kapasitas waktu</dt><dd>Jam tugas aktif dibagi jam tersedia per minggu milik anggota (diatur di Settings).</dd>'
        "<dt>Jain's Fairness Index</dt><dd>100 × (Σ rasio)² / (n × Σ rasio²), dengan rasio = skor aktif / kapasitas. "
        '≥ 90 Well Balanced, 70–89 Needs Improvement, &lt; 70 High Imbalance.</dd>'
        '<dt>Auto-Balance</dt><dd>Mengevaluasi setiap tugas To Do dan setiap calon penerima. Prioritas: kurangi jam overload, '
        'lalu naikkan fairness. Tugas In Progress dan Done tidak dipindahkan.</dd></dl></details>')
    cat_lines = [{'Well Balanced': f'Purr~ Fairness Index {f}: beban tim sudah seimbang. Keren!',
                  'Needs Improvement': f'Hmm, Fairness Index {f}. Ada ketimpangan ringan, cek anggota dengan beban tertinggi ya.',
                  'High Imbalance': f'Meow! Fairness Index {f}: beban menumpuk di sebagian anggota.'}
                 .get(status, 'Belum ada tugas aktif, jadi Cungpruy belum bisa menilai keadilan beban.')]
    if overload:
        cat_lines.append(f'Ada {overload} anggota overload nih.')
    if x:
        cat_lines.append(f'Saran Auto-Balance: pindahkan "{x["task_title"]}" ke {display_name(x["to_member"])} '
                         f'(fairness {x["fairness_before"]} → {x["fairness_after"]}).')
    mood = 'warn' if (overload or status == 'High Imbalance') else 'ok'
    return (ui.cat_say(cat_lines, mood, cat_expr) + hero +
            f'<div class="fair-grid">{distribution}<div class="stack-lg">{balance}</div></div>' + explain)


# --- Schedule Matcher ------------------------------------------------------------

def distinct_slots(slots, limit):
    """Ambil slot terbaik, paling banyak satu per hari, agar pilihan tersebar di minggu itu."""
    picked = []
    for day, start, free in slots:
        if all(d != day for d, _, _ in picked):
            picked.append((day, start, free))
        if len(picked) == limit:
            break
    return picked


def slot_rank(slot, duration):
    """Urutan rekomendasi: paling banyak anggota tersedia, lalu jam wajar (08.00–18.00), lalu paling awal."""
    day, start, free = slot
    outside_core_hours = not (480 <= start and start + duration <= 1080)
    return (-len(free), outside_core_hours, day, start)


def schedule_tab(ctx):
    sc = ctx['schedule']
    week, duration, members, today = sc['week'], sc['duration'], ctx['d']['members'], ctx['today']
    uids, ready, base = sc['uids'], sc['ready'], ctx['base']
    names = {int(m['id']): m['name'] for m in members}
    n = len(uids)

    def week_link(w):
        return f'{base}/schedule?week={w}&amp;duration={duration}'
    pills = ''.join(f'<label class="pill"><input type="radio" name="duration" value="{dur}"'
                    f'{" checked" if dur == duration else ""} data-autosubmit><span>{dur} menit</span></label>'
                    for dur in DURATIONS)
    controls = (f'<form method="get" action="{base}/schedule" class="schedule-controls">'
                f'<div class="row-actions"><a class="btn btn-secondary btn-icon btn-sm" href="{week_link(week - timedelta(days=7))}" aria-label="Minggu sebelumnya">{icon("chevron-left", 18)}</a>'
                f'<a class="btn btn-secondary btn-icon btn-sm" href="{week_link(week + timedelta(days=7))}" aria-label="Minggu berikutnya">{icon("chevron-right", 18)}</a>'
                f'<h2 class="cal-title">{week_label(week)}</h2></div>'
                f'<div class="row-actions">{field("Pilih minggu", "week", "date", week, "class=input-sm")}'
                f'<fieldset class="pills-field"><legend class="field-label">Durasi rapat</legend><div class="pills">{pills}</div></fieldset>'
                f'{button("Cari waktu", "primary btn-sm", "target")}</div></form>')

    chips = ''.join(
        f'<span class="chip{" is-ready" if int(m["id"]) in ready else ""}">{avatar(m["name"], "xs")}{e(display_name(m["name"]))}'
        f'{icon("check", 14, "Sudah konfirmasi") if int(m["id"]) in ready else icon("clock", 14, "Belum konfirmasi")}</span>'
        for m in members)
    confirm = (f'<div class="confirm-status"><div class="split"><strong>{len(ready)}/{n} anggota sudah konfirmasi jadwal minggu ini</strong>'
               f'{link_button("Perbarui kalender pribadi", "/calendar?week=" + str(week), "ghost btn-sm", "calendar")}</div>'
               f'{progress(len(ready) / n * 100 if n else 0, "success")}<div class="chips">{chips}</div>'
               '<p class="hint">Anggota yang belum mengonfirmasi tidak dihitung tersedia.</p></div>')

    # --- rekomendasi
    best = sorted((x for x in sc['slots'] if week + timedelta(days=x[0]) >= today), key=lambda x: slot_rank(x, duration))
    full = distinct_slots([x for x in best if n and len(x[2]) == n], 5)
    partial = distinct_slots([x for x in best if 0 < len(x[2]) < n], 3)
    best_cells = set()

    def slot_card(day, start, free, hero=False):
        dt = week + timedelta(days=day)
        missing = [names[u] for u in uids if u not in free]
        everyone = len(free) == n
        if hero:
            for t in range(start, start + duration, 30):
                best_cells.add((day, t))
        who = (f'<span class="meta">{icon("check-circle", 14)} Semua anggota tersedia</span>' if everyone else
               f'<span class="meta">{len(free)}/{n} tersedia · tidak bisa: {e(", ".join(display_name(x) for x in missing))}</span>')
        book = ''
        if everyone and dt >= today:
            if ctx['owner']:
                book = ctx['form'](base + '/meeting', hidden('date', dt) + hidden('start', start) + hidden('duration', duration) +
                                   button('Jadwalkan rapat', 'primary btn-sm' if hero else 'secondary btn-sm', 'calendar'),
                                   cls='inline-form')
            elif hero:
                book = f'<p class="hint">{icon("lock", 14)} Owner dapat menjadwalkan rapat di waktu ini.</p>'
        head = (f'<div class="slot-hero-head"><span class="eyebrow">{icon("sparkles", 14)} Waktu terbaik</span>'
                f'{ui.cat_mini("star" if everyone else "", 64)}</div>') if hero else ''
        # Daftar nama anggota yang tersedia (hanya status, tanpa detail kegiatan)
        avatars = avatar_stack(names[u] for u in free)
        return (f'<div class="slot{" slot-hero" if hero else ""}">{head}<div class="slot-main"><div>'
                f'<strong>{DAYS[day]}, {format_date(dt)}</strong><span class="slot-time">{clock(start)}–{clock(start + duration)}</span></div>'
                f'{avatars}</div>{who}{book}</div>')

    if not ready:
        rec = empty_state('calendar', 'Belum ada jadwal terkonfirmasi',
                          'Minta anggota mengisi My Calendar lalu menekan "Konfirmasi minggu ini".',
                          link_button('Buka My Calendar', '/calendar?week=' + str(week), 'secondary', 'calendar'))
    elif not full and not partial:
        rec = empty_state('calendar', 'Belum ada waktu yang cocok',
                          'Coba durasi lebih pendek atau minggu lain.')
    else:
        hero_slot = full[0] if full else partial[0]
        rec = slot_card(*hero_slot, hero=True)
        others = full[1:]
        if others:
            rec += '<p class="group-label">Opsi lain · semua tersedia</p>' + ''.join(slot_card(*x) for x in others)
        alternatives = partial if full else partial[1:]
        if alternatives:
            rec += ('<p class="group-label">Alternatif parsial ' +
                    tip('Waktu ketika sebagian besar anggota tersedia. Rapat hanya bisa dijadwalkan otomatis jika semua tersedia.') +
                    '</p>' + ''.join(slot_card(*x) for x in alternatives))
    if not ready:
        sched_say = ['Belum ada anggota yang konfirmasi jadwal minggu ini. Isi My Calendar dulu ya!']
    elif not full and not partial:
        sched_say = ['Meow… belum ada waktu yang cocok. Coba durasi lebih pendek atau minggu lain.']
    else:
        d0, s0, f0 = full[0] if full else partial[0]
        who = 'semua anggota kosong' if len(f0) == n else f'{len(f0)}/{n} anggota kosong'
        sched_say = [f'Rapat yuk hari {DAYS[d0]} jam {clock(s0)}–{clock(s0 + duration)} ({who})!']
    if len(ready) < n:
        sched_say.append(f'{n - len(ready)} anggota belum konfirmasi ketersediaan minggu ini.')
    rec = ui.cat_say(sched_say, 'ok' if full else 'warn', 'star' if full else '') + rec
    recommendations = card('Rekomendasi waktu rapat', rec, subtitle=f'Durasi {duration} menit · diutamakan jam 08.00–18.00, satu opsi per hari', icon_name='sparkles')

    # --- heatmap (setiap sel = 30 menit)
    cells = {(day, start): len(free) for day, start, free in sc['heat']}
    head = '<span></span>' + ''.join(
        f'<span class="heat-day{" is-today" if week + timedelta(days=i) == today else ""}"><small>{ui.DAY_SHORT[i]}</small>'
        f'{(week + timedelta(days=i)).day}</span>' for i in range(7))
    grid = ''
    for start in range(420, 1320, 30):
        grid += f'<span class="heat-time">{clock(start) if start % 60 == 0 else ""}</span>'
        for day in range(7):
            count = cells.get((day, start), 0)
            level = count / n if n else 0
            past = ' is-past' if week + timedelta(days=day) < today else ''
            best = ' is-best' if (day, start) in best_cells else ''
            label = f'{DAYS[day]} {clock(start)}: {count}/{n} tersedia'
            grid += (f'<span class="heat-cell{past}{best}" style="--level:{level:.2f}" title="{label}" aria-label="{label}">'
                     f'<b>{count if count else ""}</b></span>')
    legend = ('<div class="heat-legend"><span>0 tersedia</span><span class="heat-scale"></span>'
              f'<span>{n}/{n} tersedia</span><span class="legend-item"><span class="legend-best"></span>Waktu terbaik</span></div>')
    heatmap = card('Ketersediaan tim', f'<div class="heat-scroll"><div class="heat">{head}{grid}</div></div>{legend}'
                   f'<p class="privacy">{icon("shield", 16)} Privasi terjaga: hanya jumlah anggota yang kosong yang ditampilkan, '
                   'tanpa nama atau detail kegiatan pribadi.</p>',
                   subtitle='Semakin gelap, semakin banyak anggota yang kosong pada slot 30 menit tersebut.', icon_name='grid')
    return (card(body=controls + confirm, cls='schedule-top') +
            f'<div class="schedule-grid">{heatmap}<div class="stack-lg">{recommendations}</div></div>')


# --- Discussion ------------------------------------------------------------------

def discussion_tab(ctx):
    comments = ctx['d']['comments'][-100:]
    if comments:
        thread = f'<ul class="messages" data-scroll-bottom>{"".join(comment_html(c, ctx["mine"]) for c in comments)}</ul>'
    else:
        thread = empty_state('message', 'Belum ada diskusi',
                             'Mulai percakapan: bagikan update, tanyakan kendala, atau sepakati keputusan tim.')
    composer = ctx['form'](ctx['base'] + '/comment',
                           f'{avatar(ctx["mine"])}<label class="sr-only" for="comment-text">Pesan</label>'
                           '<div class="composer-input-wrap">'
                           '<textarea id="comment-text" name="text" rows="2" required maxlength="500" '
                           'placeholder="Tulis pesan untuk tim… (Ctrl + Enter untuk kirim)" '
                           'data-submit-shortcut data-char-counter></textarea>'
                           '<p class="character-counter">'
                           '<span data-char-count>0</span>/500 karakter'
                           '</p></div>' +
                           button('Kirim', 'primary', 'send'), cls='composer')
    return card('Diskusi kelompok', thread + composer,
                subtitle='Pesan terlihat oleh semua anggota project ini.', icon_name='message', cls='discussion')


# --- Peer Review -------------------------------------------------------------------

REVIEW_CRITERIA = [
    ('contribution', 'Kontribusi', 'Seberapa besar peran dan hasil kerjanya untuk project.'),
    ('communication', 'Komunikasi', 'Responsif, jelas, dan terbuka saat berdiskusi.'),
    ('punctuality', 'Ketepatan waktu', 'Menyelesaikan bagian tugas sesuai kesepakatan waktu.'),
]
SCALE_LABELS = {1: 'Perlu ditingkatkan', 2: 'Kadang', 3: 'Cukup', 4: 'Baik', 5: 'Sangat baik'}


def review_tab(ctx):
    d, mine = ctx['d'], ctx['mine']
    teammates = [m for m in d['members'] if m['name'] != mine]
    given = {r['reviewee']: r for r in d['reviews'] if r['reviewer'] == mine}
    if not teammates:
        form_html = card(body=empty_state('users', 'Belum ada anggota lain',
                                          'Undang teman kelompok terlebih dahulu untuk saling memberi evaluasi.',
                                          open_button('modal-invite', 'Undang anggota', 'secondary', 'link')))
    else:
        done = sum(1 for m in teammates if m['name'] in given)
        intro = (f'<div class="review-progress"><div class="split"><strong>{done} dari {len(teammates)} anggota sudah kamu nilai</strong>'
                 f'<span class="meta">{round(done / len(teammates) * 100)}%</span></div>{progress(done / len(teammates) * 100, "success")}'
                 '<p class="hint">Penilaian bisa diperbarui kapan saja. Hanya rekap rata-rata yang terlihat oleh tim.</p></div>')
        items = ''
        first_open = True
        for m in teammates:
            previous = given.get(m['name'])
            is_open = ' open' if (previous is None and first_open) else ''
            if previous is None and first_open:
                first_open = False
            state = badge('Sudah dinilai', 'success', 'check') if previous else badge('Belum dinilai', 'neutral')
            criteria = ''
            for key, label, desc in REVIEW_CRITERIA:
                current = previous.get(key) if previous else None
                options = ''.join(
                    f'<label class="rate"><input type="radio" name="{key}" value="{i}" required'
                    f'{" checked" if current is not None and int(current) == i else ""}>'
                    f'<span title="{SCALE_LABELS[i]}">{i}</span></label>' for i in range(1, 6))
                criteria += (f'<fieldset class="criterion"><legend><strong>{label}</strong><span class="meta">{desc}</span></legend>'
                             f'<div class="rating">{options}</div><div class="rating-scale"><span>{SCALE_LABELS[1]}</span>'
                             f'<span>{SCALE_LABELS[5]}</span></div></fieldset>')
            form = ctx['form'](ctx['base'] + '/review/add', hidden('reviewee', m['name']) + criteria +
                               f'<div class="form-actions">{button("Perbarui penilaian" if previous else "Simpan penilaian", "primary", "check")}</div>')
            items += (f'<details class="review-item"{is_open}><summary><span class="person">{avatar(m["name"])}'
                      f'<strong>{e(display_name(m["name"]))}</strong></span>{state}{icon("chevron-down", 16)}</summary>'
                      f'<div class="review-body">{form}</div></details>')
        form_html = card('Evaluasi rekan tim', intro + items,
                         subtitle='Nilai setiap rekan dengan jujur dan adil, skala 1–5.', icon_name='star')

    recap = ctx['recap']
    rows = []
    for r in recap:
        def score(value):
            return e(value) if value is not None else '<span class="muted">—</span>'
        final = r.get('final_score')
        final_html = (f'<div class="score-cell">{progress(final, "accent")}<strong>{e(final)}</strong></div>'
                      if final is not None else '<span class="muted">Belum ada data</span>')
        rows.append([f'<span class="person">{avatar(r["name"])}<strong>{e(display_name(r["name"]))}</strong></span>',
                     f'{score(r.get("peer_score_100"))}<span class="meta">{r["review_count"]} ulasan</span>',
                     f'{score(r.get("ontime_score_100"))}<span class="meta">{r["on_time_done"]}/{r["evaluated_tasks"]} tepat waktu</span>',
                     final_html])
    summary = card('Rekap kontribusi',
                   table(['Anggota', 'Peer review', 'Ketepatan waktu', 'Skor akhir ' + tip('60% peer review + 40% ketepatan waktu. Jika salah satu belum ada, dipakai komponen yang tersedia.')], rows) +
                   f'<p class="privacy">{icon("info", 16)} Skor merupakan bahan diskusi tim, bukan bukti seseorang matil. '
                   'Evaluasi dapat diperbarui; satu evaluasi per pasangan anggota.</p>',
                   icon_name='chart')
    return f'<div class="review-grid">{form_html}{summary}</div>'


# --- Activity Log ------------------------------------------------------------------

ACTIVITY_TONES = {
    'Buat Project': 'accent',
    'Anggota Bergabung': 'info',
    'Tambah Tugas': 'success',
    'Edit Tugas': 'info',
    'Ubah Status': 'info',
    'Hapus Tugas': 'danger',
    'Auto-Balance': 'warning',
    'Peer Review': 'accent',
    'Diskusi': 'neutral',
    'Barter Tugas': 'info',
    'Barter Diterima': 'success',
    'Ubah Deadline': 'warning',
    'Jadwalkan Rapat': 'success',
}


# --- Barter Tugas ------------------------------------------------------------------

BARTER_STATUS_META = {
    'pending': ('Menunggu', 'warning'),
    'accepted': ('Diterima', 'success'),
    'rejected': ('Ditolak', 'danger'),
    'cancelled': ('Dibatalkan', 'neutral'),
}


def barter_tab(ctx):
    d, mine, base, owner = ctx['d'], ctx['mine'], ctx['base'], ctx['owner']
    active_tasks = [t for t in d['tasks'] if t.get('status') != 'Done']
    my_tasks = [t for t in active_tasks if t.get('pic') == mine]
    other_tasks = [t for t in active_tasks if t.get('pic') != mine]
    barters = d.get('barters', [])

    incoming_pending = [b for b in barters if b.get('status') == 'pending' and b.get('receiver') == mine]
    if incoming_pending:
        say = ui.cat_say([f'Meow! Ada {len(incoming_pending)} tawaran barter masuk untukmu. Cek dan putuskan di bawah ya!'], 'warn', 'star')
    elif barters:
        say = ui.cat_say(['Barter tugas bikin tim bisa tukar pekerjaan sesuai keahlian tanpa nunggu owner!'], 'ok')
    else:
        say = ui.cat_say(['Meow~ Mau tukar tugas sama teman satu tim? Ajukan barter di sebelah kiri ya!'], 'ok')

    if my_tasks and other_tasks:
        my_opts = [
            (t['id'], f'{t["title"]} ({ui.hours(t["hours"])}j · {t["difficulty"]} · skor {calc_task_score(t):g})')
            for t in my_tasks
        ]
        other_opts = [
            (t['id'], f'{display_name(t["pic"])} — {t["title"]} ({ui.hours(t["hours"])}j · {t["difficulty"]} · skor {calc_task_score(t):g})')
            for t in other_tasks
        ]
        form_body = ctx['form'](
            base + '/barter/create',
            select('Tugas milikmu yang ditawarkan', 'offered_task_id', my_opts) +
            select('Tugas rekan tim yang diinginkan', 'requested_task_id', other_opts) +
            textarea('Alasan singkat (opsional)', 'reason', '', 'maxlength="240" placeholder="Misal: Aku lebih nyaman pegang desain UI, kamu lebih kuat backend"') +
            '<p class="hint">Hanya tugas aktif (To Do / In Progress) yang dapat dibarter. Jika disetujui penerima, PIC kedua tugas otomatis ditukar.</p>' +
            f'<div class="form-actions">{button("Kirim penawaran barter", "primary", "repeat")}</div>',
        )
    elif len(d['members']) < 2:
        form_body = empty_state('users', 'Belum ada rekan tim',
                                'Undang minimal 1 teman kelompok terlebih dahulu untuk bisa saling bertukar tugas.',
                                open_button('modal-invite', 'Undang anggota', 'secondary', 'link'))
    else:
        reason_text = ('Kamu belum memiliki tugas aktif untuk ditawarkan.' if not my_tasks
                       else 'Belum ada tugas aktif milik anggota lain yang bisa ditukar.')
        form_body = empty_state('repeat', 'Belum bisa mengajukan barter', reason_text,
                                link_button('Lihat tab Tasks', base + '/tasks', 'secondary', 'check-square'))

    offer_card = card('Ajukan barter tugas', form_body,
                      subtitle='Tukar tugas secara sukarela sesuai minat, keahlian, dan kesibukan.',
                      icon_name='repeat')

    if barters:
        items = ''
        for b in barters[:50]:
            st = b.get('status', 'pending')
            st_label, st_tone = BARTER_STATUS_META.get(st, ('Menunggu', 'neutral'))
            off_sc = float(b.get('offered_score', 0))
            req_sc = float(b.get('requested_score', 0))
            diff_sc = round(abs(off_sc - req_sc), 2)
            fair_pill = (badge('Skor setara', 'success') if diff_sc == 0
                         else badge(f'Selisih skor {diff_sc:g}', 'info' if diff_sc <= 3 else 'warning'))
            reason_html = f'<p class="barter-reason">&ldquo;{e(b["reason"])}&rdquo;</p>' if b.get('reason') else ''

            actions = ''
            if st == 'pending':
                btns = ''
                if b.get('receiver') == mine or owner:
                    btns += ctx['form'](
                        base + '/barter/respond',
                        hidden('id', b['id']) + hidden('decision', 'accept') +
                        button('Terima & tukar', 'primary', 'check', 'data-confirm="Terima barter dan tukar PIC kedua tugas ini?"'),
                        cls='inline-form',
                    )
                    btns += ctx['form'](
                        base + '/barter/respond',
                        hidden('id', b['id']) + hidden('decision', 'reject') +
                        button('Tolak', 'danger-ghost', 'x'),
                        cls='inline-form',
                    )
                if b.get('sender') == mine:
                    btns += ctx['form'](
                        base + '/barter/respond',
                        hidden('id', b['id']) + hidden('decision', 'cancel') +
                        button('Batalkan', 'ghost', 'x'),
                        cls='inline-form',
                    )
                if btns:
                    actions = f'<div class="barter-actions">{btns}</div>'

            items += (
                f'<li class="barter-item is-{e(st)}">'
                f'<div class="barter-head">'
                f'<div class="barter-head-left">{badge(st_label, st_tone)}{fair_pill}</div>'
                f'<span class="meta">{e(b.get("created_at", ""))}</span>'
                f'</div>'
                f'<div class="barter-swap">'
                f'<div class="barter-side">'
                f'<span class="person">{avatar(b["sender"], "xs")}<strong>{e(display_name(b["sender"]))}</strong></span>'
                f'<div class="barter-task-title">{e(b.get("offered_title", "-"))}</div>'
                f'<span class="meta">Skor {off_sc:g}</span>'
                f'</div>'
                f'<span class="barter-arrow">{icon("repeat", 18)}</span>'
                f'<div class="barter-side">'
                f'<span class="person">{avatar(b["receiver"], "xs")}<strong>{e(display_name(b["receiver"]))}</strong></span>'
                f'<div class="barter-task-title">{e(b.get("requested_title", "-"))}</div>'
                f'<span class="meta">Skor {req_sc:g}</span>'
                f'</div>'
                f'</div>'
                f'{reason_html}{actions}'
                f'</li>'
            )
        list_body = f'<ul class="barter-list">{items}</ul>'
    else:
        list_body = empty_state('repeat', 'Belum ada penawaran barter',
                                'Semua penawaran tukar tugas antaranggota akan tampil di sini.')

    list_card = card('Daftar penawaran barter', list_body,
                     subtitle='Penerima (atau owner) dapat menyetujui atau menolak penawaran yang masuk.',
                     icon_name='scale')

    return say + f'<div class="barter-grid">{offer_card}{list_card}</div>'


def activity_tab(ctx):
    activities = ctx['d'].get('activity_log', [])
    if not activities:
        body = empty_state('clock', 'Belum ada aktivitas tercatat',
                           'Setiap perubahan tugas, status, jadwal rapat, dan diskusi akan otomatis tercatat di sini.')
        say = ui.cat_say(['Meow~ Belum ada riwayat aktivitas. Yuk mulai tambah tugas atau diskusi!'])
        return say + card('Activity Log', body, subtitle='Riwayat aktivitas pengerjaan project.', icon_name='clock')

    items = ''
    for item in activities[:100]:
        action = item.get('action', 'Aktivitas')
        actor = item.get('actor', 'System')
        desc = item.get('description', '')
        ts = item.get('created_at', '')
        tone = ACTIVITY_TONES.get(action, 'neutral')
        items += (
            f'<li class="activity-item">'
            f'{avatar(actor)}'
            f'<div class="activity-body">'
            f'<div class="activity-head">'
            f'<strong>{e(display_name(actor))}</strong>'
            f'{badge(action, tone)}'
            f'<span class="meta activity-time">{e(ts)}</span>'
            f'</div>'
            f'<p class="activity-desc">{e(desc)}</p>'
            f'</div></li>'
        )
    say = ui.cat_say([f'Tercatat {len(activities)} aktivitas di project ini. Semua jejak perubahan rapi!'], 'ok')
    return say + card('Activity Log', f'<ul class="activity-list">{items}</ul>',
                      subtitle='Riwayat terbaru aktivitas anggota dalam project ini.', icon_name='clock')
