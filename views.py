"""Template HTML & internal CSS untuk semua halaman aplikasi ANTI MATIL."""

from __future__ import annotations

import html
from datetime import date
from typing import Any
from urllib.parse import quote

from logic import (
    calc_task_score,
    compute_member_workloads,
    compute_peer_review_summary,
    compute_schedule_analysis,
    get_difficulty_weight,
    is_task_on_time,
    suggest_any_balance_move,
    suggest_redistribution,
)
from storage import DAYS, DIFFICULTY_WEIGHTS, STATUS_OPTIONS, TIMETABLE_HOURS


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def fmt_num(value: float | int) -> str:
    val = float(value)
    if val.is_integer():
        return str(int(val))
    return f"{val:.1f}"


BASE_CSS = """
:root {
  --canvas: #F4F1E2;          /* Lucky Dice — warm cream main background */
  --ink: #513229;             /* Mother Earth — deep espresso text, headings & crisp borders */
  --ink-muted: rgba(81, 50, 41, 0.72);
  --ink-soft: rgba(81, 50, 41, 0.22);
  --ink-border: rgba(81, 50, 41, 0.55);
  --sage: #D7D4B1;            /* Walking Vinnie — cards, panels, positive & free status */
  --sage-soft: rgba(215, 212, 177, 0.42);
  --sky: #D8EBF9;             /* Something Blue — secondary info, tags & in-progress */
  --bay: #FCE6B7;             /* The Bay — highlight, overload & best schedule slots */
  --paper: #FAF8EE;           /* Subtle warm paper lift over #F4F1E2 canvas */
  --radius: 10px;
  --radius-sm: 7px;
  --shadow: 0 2px 0 rgba(81, 50, 41, 0.14);
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  background: var(--canvas);
  color: var(--ink);
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
a { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }
a:hover { opacity: 0.78; }
code {
  background: var(--sage-soft);
  border: 1px solid var(--ink-soft);
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 0.92em;
}

.topbar {
  background: var(--canvas);
  border-bottom: 1.5px solid var(--ink);
  position: sticky;
  top: 0;
  z-index: 10;
}
.topbar-inner {
  max-width: 1180px;
  margin: 0 auto;
  padding: 13px 22px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 11px;
}
.brand-logo {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-sm);
  background: var(--ink);
  color: var(--canvas);
  font-family: Georgia, "Iowan Old Style", "Times New Roman", serif;
  font-weight: 700;
  font-size: 16px;
  letter-spacing: 0.5px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1.5px solid var(--ink);
}
.brand-title {
  font-family: Georgia, "Iowan Old Style", "Times New Roman", serif;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 0.6px;
  color: var(--ink);
  line-height: 1.15;
}
.brand-sub { font-size: 11.5px; color: var(--ink-muted); letter-spacing: 0.2px; }

.nav {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.nav a {
  padding: 7px 14px;
  border-radius: var(--radius-sm);
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
  text-decoration: none;
  border: 1px solid transparent;
  transition: background 0.15s, border-color 0.15s;
}
.nav a:hover {
  background: var(--sage-soft);
  border-color: var(--ink-soft);
  opacity: 1;
}
.nav a.active {
  background: var(--sky);
  color: var(--ink);
  border: 1.5px solid var(--ink);
  box-shadow: 0 1px 0 rgba(81, 50, 41, 0.16);
}

.top-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.container {
  max-width: 1180px;
  margin: 26px auto 52px;
  padding: 0 22px;
}

.flash {
  padding: 12px 16px;
  border-radius: var(--radius);
  margin-bottom: 20px;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--ink);
  border: 1.5px solid var(--ink);
  box-shadow: var(--shadow);
}
.flash-success { background: var(--sage); }
.flash-warning { background: var(--bay); }
.flash-danger { background: var(--bay); border-width: 2px; }
.flash-info { background: var(--sky); }

.page-header {
  margin-bottom: 22px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--ink-soft);
}
.page-header h1 {
  margin: 0 0 5px;
  font-family: Georgia, "Iowan Old Style", "Times New Roman", serif;
  font-size: 27px;
  font-weight: 700;
  letter-spacing: -0.2px;
  color: var(--ink);
}
.page-header p {
  margin: 0;
  color: var(--ink-muted);
  font-size: 14px;
}

.grid-4 {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 20px;
}
.grid-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-bottom: 20px;
}
.grid-2-uneven {
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  gap: 18px;
  margin-bottom: 20px;
}
@media (max-width: 920px) {
  .grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid-2, .grid-2-uneven { grid-template-columns: 1fr; }
}
@media (max-width: 560px) {
  .grid-4 { grid-template-columns: 1fr; }
}

.card {
  background: var(--paper);
  border: 1.25px solid var(--ink-border);
  border-radius: var(--radius);
  padding: 20px 22px;
  box-shadow: var(--shadow);
  margin-bottom: 20px;
}
.card-title {
  margin: 0 0 4px;
  font-family: Georgia, "Iowan Old Style", "Times New Roman", serif;
  font-size: 17.5px;
  font-weight: 700;
  color: var(--ink);
}
.card-sub {
  margin: 0 0 16px;
  font-size: 13px;
  color: var(--ink-muted);
}

.kpi-card {
  background: var(--sage);
  border: 1.5px solid var(--ink);
  border-radius: var(--radius);
  padding: 16px 18px;
  box-shadow: var(--shadow);
}
.kpi-card.kpi-highlight {
  background: var(--bay);
}
.kpi-label {
  font-size: 11px;
  font-weight: 700;
  color: var(--ink-muted);
  text-transform: uppercase;
  letter-spacing: 0.7px;
}
.kpi-value {
  font-family: Georgia, "Iowan Old Style", "Times New Roman", serif;
  font-size: 27px;
  font-weight: 700;
  color: var(--ink);
  margin: 5px 0 3px;
  line-height: 1.15;
}
.kpi-meta { font-size: 12px; color: var(--ink-muted); }

.badge {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.2px;
  white-space: nowrap;
  color: var(--ink);
  border: 1px solid var(--ink);
}
.badge-success { background: var(--sage); }
.badge-info { background: var(--sky); }
.badge-purple { background: var(--sky); }
.badge-warning { background: var(--bay); }
.badge-danger {
  background: var(--bay);
  border: 1.5px solid var(--ink);
  box-shadow: inset 3px 0 0 var(--ink);
  padding-left: 11px;
}
.badge-neutral { background: var(--canvas); border-color: var(--ink-border); color: var(--ink-muted); }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 15px;
  border-radius: var(--radius-sm);
  border: 1.5px solid var(--ink);
  font-size: 13px;
  font-weight: 700;
  cursor: pointer;
  background: var(--ink);
  color: var(--canvas);
  text-decoration: none;
  transition: transform 0.08s ease, background 0.15s ease;
}
.btn:hover { background: #3d251e; color: var(--canvas); text-decoration: none; opacity: 1; }
.btn:active { transform: translateY(1px); }
.btn-sm { padding: 5px 11px; font-size: 12px; border-radius: 6px; }
.btn-outline { background: var(--canvas); color: var(--ink); border: 1.25px solid var(--ink); }
.btn-outline:hover { background: var(--sage); color: var(--ink); }
.btn-success { background: var(--sage); color: var(--ink); border: 1.5px solid var(--ink); }
.btn-success:hover { background: #cac69f; color: var(--ink); }
.btn-warning { background: var(--ink); color: var(--bay); border: 1.5px solid var(--ink); }
.btn-warning:hover { background: #3d251e; color: var(--bay); }
.btn-danger-outline { background: var(--canvas); color: var(--ink); border: 1.25px dashed var(--ink); }
.btn-danger-outline:hover { background: var(--bay); color: var(--ink); border-style: solid; }

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.form-grid .full { grid-column: 1 / -1; }
@media (max-width: 600px) { .form-grid { grid-template-columns: 1fr; } }

label {
  display: block;
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.45px;
  color: var(--ink);
  margin-bottom: 5px;
}
input[type="text"],
input[type="number"],
input[type="date"],
select,
textarea {
  width: 100%;
  padding: 8px 11px;
  border: 1.25px solid var(--ink-border);
  border-radius: var(--radius-sm);
  font-size: 13.5px;
  font-family: inherit;
  background: var(--canvas);
  color: var(--ink);
}
input:focus, select:focus, textarea:focus {
  outline: none;
  border-color: var(--ink);
  background: #FFFDF5;
  box-shadow: 0 0 0 3px var(--sky);
}

.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}
th, td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--ink-soft);
  text-align: left;
  vertical-align: middle;
}
th {
  background: var(--sage);
  font-size: 11px;
  font-weight: 700;
  color: var(--ink);
  text-transform: uppercase;
  letter-spacing: 0.55px;
  border-top: 1.25px solid var(--ink);
  border-bottom: 1.25px solid var(--ink);
}
tbody tr:hover td { background: rgba(215, 212, 177, 0.22); }
tr:last-child td { border-bottom: none; }

.progress-track {
  width: 100%;
  height: 11px;
  background: var(--canvas);
  border: 1px solid var(--ink-border);
  border-radius: 999px;
  overflow: hidden;
  display: flex;
}
.progress-fill { height: 100%; }
.fill-blue { background: var(--sky); box-shadow: inset -1px 0 0 var(--ink-soft); }
.fill-purple { background: var(--ink); }
.fill-green { background: var(--sage); box-shadow: inset -1px 0 0 var(--ink-soft); }
.fill-amber { background: var(--bay); box-shadow: inset -1px 0 0 var(--ink-soft); }
.fill-red { background: var(--ink); }
.fill-slate { background: rgba(81, 50, 41, 0.16); }

.bar-row {
  margin-bottom: 14px;
  padding-bottom: 13px;
  border-bottom: 1px dashed var(--ink-soft);
}
.bar-row:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
.bar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 7px;
  font-size: 14px;
}
.bar-line {
  display: grid;
  grid-template-columns: 110px 1fr 80px;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
  font-size: 12px;
}
.bar-line:last-child { margin-bottom: 0; }
.bar-track {
  height: 13px;
  background: var(--canvas);
  border: 1px solid var(--ink-border);
  border-radius: 6px;
  overflow: hidden;
}
.bar-val { text-align: right; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--ink); }

.alert-box {
  border-radius: var(--radius);
  padding: 16px 20px;
  margin-bottom: 20px;
  border: 1.5px solid var(--ink);
  box-shadow: var(--shadow);
  color: var(--ink);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.alert-warn { background: var(--bay); }
.alert-ok { background: var(--sage); }
.alert-info { background: var(--sky); }

.pill-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  align-items: center;
  margin-bottom: 14px;
}
.pill {
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  background: var(--canvas);
  border: 1px solid var(--ink-border);
  color: var(--ink);
  text-decoration: none;
}
.pill:hover { background: var(--sage-soft); text-decoration: none; opacity: 1; }
.pill.active { background: var(--ink); border-color: var(--ink); color: var(--canvas); }

.inline-form { display: inline-flex; gap: 6px; align-items: center; }

/* Timetable Mingguan (ala Jadwal Kuliah 07.00-18.00) */
.timetable {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  min-width: 780px;
}
.timetable th, .timetable td {
  border: 1px solid var(--ink-border);
  padding: 6px;
  vertical-align: top;
}
.timetable thead th {
  background: var(--sage);
  border-color: var(--ink);
  text-align: center;
  padding: 9px 6px;
  font-size: 11.5px;
}
.timetable th.time-col, .timetable td.time-col {
  width: 96px;
  text-align: center;
  vertical-align: middle;
  font-weight: 700;
  font-size: 11.5px;
  font-variant-numeric: tabular-nums;
  background: var(--sage-soft);
  color: var(--ink);
  white-space: nowrap;
}
.tt-cell {
  min-height: 54px;
  background: var(--canvas);
  transition: background 0.12s ease;
}
.tt-cell-allfree {
  background: var(--bay);
  box-shadow: inset 0 0 0 1.5px var(--ink);
}
.tt-cell-best {
  background: var(--bay);
}
.tt-cell-personal-free {
  background: rgba(215, 212, 177, 0.45);
}
.tt-cell-partial {
  background: var(--paper);
}
.tt-cell-fullbusy {
  background: rgba(81, 50, 41, 0.08);
}

.tt-events {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.tt-event {
  border-radius: 5px;
  padding: 4px 6px;
  font-size: 11px;
  line-height: 1.25;
  color: var(--ink);
  border: 1px solid var(--ink);
  border-left: 3.5px solid var(--ink);
  text-align: left;
  word-break: break-word;
}
.tt-event-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 4px;
  font-weight: 800;
  font-size: 10.5px;
  letter-spacing: 0.2px;
}
.tt-event-title {
  font-weight: 600;
  margin-top: 1px;
}

/* Warna blok kegiatan per anggota (harmonis dengan palet editorial) */
.mc-0 { background: #D8EBF9; }  /* Something Blue */
.mc-1 { background: #D7D4B1; }  /* Walking Vinnie */
.mc-2 { background: #EDD5C5; }  /* Warm Terracotta Cream */
.mc-3 { background: #D5E4D6; }  /* Soft Eucalyptus */
.mc-4 { background: #E7D8E6; }  /* Muted Plum Cream */
.mc-5 { background: #E9DEC5; }  /* Warm Sand */

.tt-status-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 4px;
  margin-top: 5px;
  font-size: 10.5px;
  color: var(--ink-muted);
}
.tt-free-badge {
  display: inline-block;
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 800;
  background: var(--canvas);
  color: var(--ink);
  border: 1px solid var(--ink);
}
.tt-allfree-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  min-height: 44px;
  gap: 2px;
}
.tt-toggle-btn {
  width: 100%;
  margin-top: 4px;
  padding: 3px 6px;
  border-radius: 5px;
  border: 1px dashed var(--ink);
  background: var(--canvas);
  color: var(--ink);
  font-size: 10.5px;
  font-weight: 700;
  cursor: pointer;
}
.tt-toggle-btn:hover {
  background: var(--ink);
  color: var(--canvas);
  border-style: solid;
}
.tt-toggle-btn.is-busy {
  border-style: solid;
  background: var(--bay);
}
.tt-toggle-btn.is-busy:hover {
  background: var(--ink);
  color: var(--bay);
}
.member-chip-legend {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: 999px;
  border: 1px solid var(--ink);
  font-size: 12px;
  font-weight: 700;
  color: var(--ink);
}

.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12px;
  color: var(--ink-muted);
  margin-bottom: 12px;
}
.legend-dot {
  display: inline-block;
  width: 11px;
  height: 11px;
  border-radius: 3px;
  border: 1px solid var(--ink);
  margin-right: 6px;
  vertical-align: -1px;
}

.empty-state {
  text-align: center;
  padding: 28px 16px;
  color: var(--ink-muted);
  font-size: 14px;
}
.footer {
  text-align: center;
  color: var(--ink-muted);
  font-size: 12px;
  margin-top: 28px;
  padding-top: 14px;
  border-top: 1px solid var(--ink-soft);
}
"""


def render_layout(
    active_tab: str,
    title: str,
    content_html: str,
    flash: tuple[str, str] | None = None,
) -> str:
    tabs = [
        ("dashboard", "/", "Dashboard"),
        ("tracker", "/tracker", "Tracker Tugas"),
        ("jadwal", "/jadwal", "Banding Jadwal"),
        ("review", "/review", "Peer Review"),
    ]
    nav_links = "\n".join(
        f'<a href="{href}" class="{"active" if key == active_tab else ""}">{label}</a>'
        for key, href, label in tabs
    )

    flash_html = ""
    if flash and flash[1]:
        kind, message = flash
        cls = f"flash-{kind}" if kind in {"success", "warning", "danger", "info"} else "flash-info"
        flash_html = f'<div class="flash {cls}">{esc(message)}</div>'

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)} — ANTI MATIL</title>
  <style>{BASE_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <div class="brand-logo">AM</div>
        <div>
          <div class="brand-title">ANTI MATIL</div>
          <div class="brand-sub">Group Project Workload &amp; Schedule Balancer</div>
        </div>
      </div>
      <nav class="nav">
        {nav_links}
      </nav>
      <div class="top-actions">
        <form method="POST" action="/demo/load" style="margin:0">
          <input type="hidden" name="next" value="{esc('/' if active_tab == 'dashboard' else '/' + active_tab)}">
          <button type="submit" class="btn btn-outline btn-sm" title="Isi ulang data contoh">Muat Demo</button>
        </form>
        <form method="POST" action="/demo/reset" style="margin:0" onsubmit="return confirm('Reset semua data proyek?')">
          <input type="hidden" name="next" value="{esc('/' if active_tab == 'dashboard' else '/' + active_tab)}">
          <button type="submit" class="btn btn-danger-outline btn-sm">Reset</button>
        </form>
      </div>
    </div>
  </header>

  <main class="container">
    {flash_html}
    {content_html}
    <div class="footer">
      ANTI MATIL — Penyimpanan persisten lokal (<code>data.json</code>) &middot; Bobot Kesulitan: Easy 1.0&times;, Medium 1.5&times;, Hard 2.0&times;
    </div>
  </main>
</body>
</html>"""


def render_dashboard_page(
    data: dict[str, Any],
    flash: tuple[str, str] | None = None,
) -> str:
    analysis = compute_member_workloads(data)
    members = analysis["members"]
    s = analysis["summary"]
    rec = suggest_redistribution(data)

    total = s["total_tasks"]
    done_w = (s["done_count"] / total * 100.0) if total else 0.0
    prog_w = (s["in_progress_count"] / total * 100.0) if total else 0.0
    todo_w = (s["todo_count"] / total * 100.0) if total else 0.0

    # Rekomendasi redistribusi otomatis
    if not members or not total:
        rec_html = """
        <div class="alert-box alert-info">
          <div>
            <strong>Belum ada data proyek.</strong> Tambahkan anggota dan tugas di halaman
            <a href="/tracker"><strong>Tracker Tugas</strong></a> atau klik <strong>Muat Demo</strong> di kanan atas.
          </div>
          <a href="/tracker" class="btn btn-sm">Buka Tracker</a>
        </div>
        """
    elif rec:
        rec_html = f"""
        <div class="alert-box alert-warn">
          <div style="flex:1; min-width:260px;">
            <div style="font-weight:800; font-size:15px; margin-bottom:4px;">
              Rekomendasi Redistribusi Otomatis Terdeteksi
            </div>
            <div style="font-size:13.5px;">
              <strong>{esc(rec['from_member'])}</strong> sedang <strong>Overload</strong> ({esc(rec['reason'])}).
              Disarankan memindahkan tugas <strong>&ldquo;{esc(rec['task_title'])}&rdquo;</strong>
              ({fmt_num(rec['task_hours'])} jam &middot; {esc(rec['task_difficulty'])} &middot; Skor {fmt_num(rec['task_score'])})
              ke <strong>{esc(rec['to_member'])}</strong>.
            </div>
            <div style="font-size:12.5px; margin-top:6px; opacity:0.9;">
              Dampak: {esc(rec['from_member'])} {fmt_num(rec['from_before'])} &rarr; <strong>{fmt_num(rec['from_after'])}</strong>
              ({rec['from_cap_before']}% &rarr; {rec['from_cap_after']}%) &nbsp;|&nbsp;
              {esc(rec['to_member'])} {fmt_num(rec['to_before'])} &rarr; <strong>{fmt_num(rec['to_after'])}</strong>
              ({rec['to_cap_before']}% &rarr; {rec['to_cap_after']}%)
            </div>
          </div>
          <form method="POST" action="/tasks/reassign" style="margin:0">
            <input type="hidden" name="task_id" value="{esc(rec['task_id'])}">
            <input type="hidden" name="new_pic" value="{esc(rec['to_member'])}">
            <input type="hidden" name="next" value="/">
            <button type="submit" class="btn btn-warning">Terapkan Redistribusi</button>
          </form>
        </div>
        """
    elif s["overload_count"] > 0:
        rec_html = """
        <div class="alert-box alert-warn">
          <div>
            <strong>Ada anggota Overload</strong>, tetapi tidak ada tugas aktif (To Do / In Progress) yang bisa dipindahkan
            karena seluruh tugas anggota tersebut sudah selesai (Done).
          </div>
        </div>
        """
    else:
        rec_html = """
        <div class="alert-box alert-ok">
          <div>
            <strong>Beban Kerja Tim Seimbang!</strong> Tidak ada anggota yang melebihi kapasitas mingguan maupun ambang beban rata-rata tim (&gt;125%).
          </div>
          <a href="/tracker" class="btn btn-outline btn-sm">Kelola Tugas</a>
        </div>
        """

    # Grafik batang HTML/CSS: Estimasi Jam vs Skor Beban
    max_val = s["max_chart_value"]
    bars_html = ""
    if members:
        for m in members:
            h_pct = min(100.0, (m["total_hours"] / max_val) * 100.0) if max_val else 0.0
            sc_pct = min(100.0, (m["total_score"] / max_val) * 100.0) if max_val else 0.0
            bars_html += f"""
            <div class="bar-row">
              <div class="bar-header">
                <div>
                  <strong>{esc(m['name'])}</strong>
                  <span style="color:var(--ink-muted); font-size:12px;">
                    &middot; {m['task_count']} tugas ({m['done_count']} selesai) &middot; Kapasitas {fmt_num(m['weekly_capacity'])} jam/mg
                  </span>
                </div>
                <span class="badge {m['status_class']}">{esc(m['status'])}</span>
              </div>
              <div class="bar-line">
                <span style="color:var(--ink-muted);">Estimasi Jam</span>
                <div class="bar-track"><div class="progress-fill fill-blue" style="width:{h_pct:.1f}%"></div></div>
                <div class="bar-val">{fmt_num(m['total_hours'])} jam</div>
              </div>
              <div class="bar-line">
                <span style="color:var(--ink-muted);">Skor Beban</span>
                <div class="bar-track"><div class="progress-fill fill-purple" style="width:{sc_pct:.1f}%"></div></div>
                <div class="bar-val">{fmt_num(m['total_score'])} poin</div>
              </div>
            </div>
            """
    else:
        bars_html = '<div class="empty-state">Belum ada anggota untuk dibandingkan.</div>'

    # Tabel & progress bar persentase kapasitas terpakai
    cap_rows = ""
    if members:
        for m in members:
            cap_pct = m["capacity_pct"]
            bar_width = min(100.0, cap_pct)
            if cap_pct > 100.0:
                fill_cls = "fill-red"
            elif cap_pct >= 80.0:
                fill_cls = "fill-amber"
            else:
                fill_cls = "fill-green"
            cap_rows += f"""
            <tr>
              <td>
                <strong>{esc(m['name'])}</strong>
                <div style="font-size:11.5px; color:var(--ink-muted);">{esc(m['status_reason'])}</div>
              </td>
              <td>{m['task_count']}</td>
              <td>{fmt_num(m['total_hours'])} jam</td>
              <td><strong>{fmt_num(m['total_score'])}</strong> / {fmt_num(m['weekly_capacity'])}</td>
              <td style="min-width:170px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">
                  <strong>{cap_pct:.1f}%</strong>
                  <span style="color:var(--ink-muted);">({m['hours_capacity_pct']:.0f}% jam aktual)</span>
                </div>
                <div class="progress-track">
                  <div class="progress-fill {fill_cls}" style="width:{bar_width:.1f}%"></div>
                </div>
              </td>
              <td><span class="badge {m['status_class']}">{esc(m['status'])}</span></td>
            </tr>
            """
        cap_table_html = f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Anggota</th>
                <th>Tugas</th>
                <th>Estimasi Jam</th>
                <th>Skor / Kapasitas</th>
                <th>Kapasitas Terpakai</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>{cap_rows}</tbody>
          </table>
        </div>
        """
    else:
        cap_table_html = '<div class="empty-state">Tambahkan anggota di menu Tracker untuk melihat penggunaan kapasitas.</div>'

    content = f"""
    <div class="page-header">
      <h1>Dashboard Beban Kerja Tim</h1>
      <p>Ringkasan progres proyek, perbandingan estimasi jam vs skor beban berbobot, dan deteksi otomatis ketimpangan tugas.</p>
    </div>

    <div class="grid-4">
      <div class="kpi-card">
        <div class="kpi-label">Progres Tugas</div>
        <div class="kpi-value">{s['progress_pct']:.0f}%</div>
        <div class="kpi-meta">{s['done_count']} dari {total} tugas selesai</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Estimasi Jam</div>
        <div class="kpi-value">{fmt_num(s['total_hours'])} <span style="font-size:14px; font-weight:600; color:var(--ink-muted);">jam</span></div>
        <div class="kpi-meta">Rata-rata {fmt_num(s['avg_hours'])} jam / anggota</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total Skor Beban</div>
        <div class="kpi-value">{fmt_num(s['total_score'])}</div>
        <div class="kpi-meta">Rata-rata {fmt_num(s['avg_score'])} poin / anggota</div>
      </div>
      <div class="kpi-card {'kpi-highlight' if s['overload_count'] else ''}">
        <div class="kpi-label">Status Keseimbangan</div>
        <div class="kpi-value">
          {s['overload_count']} Overload
        </div>
        <div class="kpi-meta">Dari {len(members)} anggota tim</div>
      </div>
    </div>

    <div class="card">
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; margin-bottom:10px;">
        <div>
          <h2 class="card-title">Ringkasan Status Tugas</h2>
          <div style="font-size:13px; color:var(--ink-muted);">
            Done: <strong>{s['done_count']}</strong> &middot;
            In Progress: <strong>{s['in_progress_count']}</strong> &middot;
            To Do: <strong>{s['todo_count']}</strong>
          </div>
        </div>
        <a href="/tracker" class="btn btn-outline btn-sm">Tambah / Ubah Tugas</a>
      </div>
      <div class="progress-track" style="height:14px;">
        <div class="progress-fill fill-green" style="width:{done_w:.1f}%" title="Done: {s['done_count']}"></div>
        <div class="progress-fill fill-blue" style="width:{prog_w:.1f}%" title="In Progress: {s['in_progress_count']}"></div>
        <div class="progress-fill fill-slate" style="width:{todo_w:.1f}%" title="To Do: {s['todo_count']}"></div>
      </div>
      <div class="legend" style="margin-top:10px; margin-bottom:0;">
        <span><span class="legend-dot fill-green"></span>Done ({s['done_count']})</span>
        <span><span class="legend-dot fill-blue"></span>In Progress ({s['in_progress_count']})</span>
        <span><span class="legend-dot fill-slate"></span>To Do ({s['todo_count']})</span>
      </div>
    </div>

    {rec_html}

    <div class="card">
      <h2 class="card-title">Perbandingan Estimasi Jam vs Skor Beban Kerja</h2>
      <p class="card-sub">
        Skor Beban = Estimasi Jam &times; Bobot Kesulitan (Easy 1.0&times;, Medium 1.5&times;, Hard 2.0&times;).
        Tugas dengan jam sama bisa memiliki beban efektif 2&times; lebih berat jika tingkat kesulitannya Hard.
      </p>
      <div class="legend">
        <span><span class="legend-dot fill-blue"></span>Estimasi Jam</span>
        <span><span class="legend-dot fill-purple"></span>Skor Beban Berbobot</span>
      </div>
      {bars_html}
    </div>

    <div class="card">
      <h2 class="card-title">Persentase Kapasitas Mingguan Terpakai</h2>
      <p class="card-sub">
        Membandingkan total skor beban kerja tiap anggota dengan kapasitas jam luang mingguannya.
        Anggota ditandai <strong>Overload</strong> jika kapasitas terpakai &gt;100% atau skor beban &gt;125% rata-rata tim.
      </p>
      {cap_table_html}
    </div>
    """
    return render_layout("dashboard", "Dashboard", content, flash)


def render_tracker_page(
    data: dict[str, Any],
    status_filter: str = "ALL",
    pic_filter: str = "ALL",
    flash: tuple[str, str] | None = None,
) -> str:
    analysis = compute_member_workloads(data)
    member_stats = analysis["members"]
    members = data.get("members", [])
    tasks = data.get("tasks", [])
    suggestion = suggest_any_balance_move(data)

    # Panel Auto-Balance
    if len(member_stats) >= 2 and suggestion:
        auto_balance_html = f"""
        <div class="alert-box alert-info">
          <div style="flex:1; min-width:250px;">
            <div style="font-weight:800; font-size:15px; margin-bottom:3px;">Auto-Balance Beban Kerja</div>
            <div style="font-size:13.5px;">
              Saran pemindahan: <strong>&ldquo;{esc(suggestion['task_title'])}&rdquo;</strong>
              (Skor {fmt_num(suggestion['task_score'])}) dari <strong>{esc(suggestion['from_member'])}</strong>
              ({fmt_num(suggestion['from_before'])} &rarr; {fmt_num(suggestion['from_after'])})
              ke <strong>{esc(suggestion['to_member'])}</strong>
              ({fmt_num(suggestion['to_before'])} &rarr; {fmt_num(suggestion['to_after'])}).
            </div>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <form method="POST" action="/tasks/autobalance" style="margin:0">
              <input type="hidden" name="mode" value="single">
              <button type="submit" class="btn btn-sm">Pindahkan 1 Tugas</button>
            </form>
            <form method="POST" action="/tasks/autobalance" style="margin:0">
              <input type="hidden" name="mode" value="full">
              <button type="submit" class="btn btn-success btn-sm">Auto-Balance Penuh</button>
            </form>
          </div>
        </div>
        """
    elif len(member_stats) >= 2 and tasks:
        auto_balance_html = """
        <div class="alert-box alert-ok">
          <div>
            <strong>Auto-Balance:</strong> Distribusi tugas aktif saat ini sudah optimal (tidak ada pemindahan yang dapat mengurangi selisih skor lebih jauh).
          </div>
        </div>
        """
    else:
        auto_balance_html = ""

    # Form tambah tugas
    default_deadline = date.today().isoformat()
    if members:
        pic_options = "".join(
            f'<option value="{esc(m["name"])}">{esc(m["name"])} (Kapasitas {fmt_num(m["weekly_capacity"])} jam)</option>'
            for m in members
        )
        diff_options = "".join(
            f'<option value="{esc(k)}">{esc(k)} ({v:.1f}x)</option>'
            for k, v in DIFFICULTY_WEIGHTS.items()
        )
        add_task_form = f"""
        <form method="POST" action="/tasks/add">
          <div class="form-grid">
            <div class="full">
              <label for="title">Nama Tugas</label>
              <input type="text" id="title" name="title" placeholder="Contoh: Membuat halaman login &amp; validasi" required>
            </div>
            <div>
              <label for="pic">PIC Anggota</label>
              <select id="pic" name="pic" required>{pic_options}</select>
            </div>
            <div>
              <label for="difficulty">Tingkat Kesulitan</label>
              <select id="difficulty" name="difficulty" required>{diff_options}</select>
            </div>
            <div>
              <label for="hours">Estimasi Durasi (Jam)</label>
              <input type="number" id="hours" name="hours" min="0.5" max="100" step="0.5" value="2" required>
            </div>
            <div>
              <label for="deadline">Deadline</label>
              <input type="date" id="deadline" name="deadline" value="{default_deadline}" required>
            </div>
            <div class="full">
              <button type="submit" class="btn">+ Tambah Tugas</button>
            </div>
          </div>
        </form>
        """
    else:
        add_task_form = '<div class="empty-state">Tambahkan minimal 1 anggota di panel sebelah kanan terlebih dahulu.</div>'

    # Panel manajemen anggota
    member_rows = ""
    stats_by_name = {m["name"]: m for m in member_stats}
    for m in members:
        st = stats_by_name.get(m["name"], {"total_score": 0, "capacity_pct": 0, "status": "Seimbang", "status_class": "badge-neutral"})
        member_rows += f"""
        <tr>
          <td>
            <strong>{esc(m['name'])}</strong>
            <div style="font-size:11.5px; color:var(--ink-muted);">Skor: {fmt_num(st['total_score'])} ({st['capacity_pct']:.0f}%)</div>
          </td>
          <td>
            <form method="POST" action="/members/update" class="inline-form">
              <input type="hidden" name="member_id" value="{esc(m['id'])}">
              <input type="number" name="weekly_capacity" value="{fmt_num(m['weekly_capacity'])}" min="1" max="80" step="0.5" style="width:72px; padding:5px 7px; font-size:13px;" required>
              <span style="font-size:12px; color:var(--ink-muted);">jam</span>
              <button type="submit" class="btn btn-outline btn-sm">Simpan</button>
            </form>
          </td>
          <td style="text-align:right;">
            <form method="POST" action="/members/delete" style="margin:0" onsubmit="return confirm('Hapus anggota {esc(m['name'])}?')">
              <input type="hidden" name="member_id" value="{esc(m['id'])}">
              <button type="submit" class="btn btn-danger-outline btn-sm">Hapus</button>
            </form>
          </td>
        </tr>
        """

    members_list_html = (
        f'<div class="table-wrap" style="margin-top:12px;"><table><tbody>{member_rows}</tbody></table></div>'
        if members
        else '<div class="empty-state" style="padding:14px;">Belum ada anggota.</div>'
    )

    # Filter tugas
    filtered_tasks = tasks
    if status_filter in STATUS_OPTIONS:
        filtered_tasks = [t for t in filtered_tasks if t.get("status") == status_filter]
    if pic_filter != "ALL":
        filtered_tasks = [t for t in filtered_tasks if t.get("pic") == pic_filter]

    def filter_url(st_val: str, p_val: str) -> str:
        return f"/tracker?status={quote(st_val)}&pic={quote(p_val)}"

    status_pills = "".join(
        f'<a class="pill {"active" if status_filter == val else ""}" href="{filter_url(val, pic_filter)}">{label}</a>'
        for val, label in [
            ("ALL", f"Semua ({len(tasks)})"),
            ("To Do", f"To Do ({sum(1 for t in tasks if t.get('status') == 'To Do')})"),
            ("In Progress", f"In Progress ({sum(1 for t in tasks if t.get('status') == 'In Progress')})"),
            ("Done", f"Done ({sum(1 for t in tasks if t.get('status') == 'Done')})"),
        ]
    )

    pic_pills = f'<a class="pill {"active" if pic_filter == "ALL" else ""}" href="{filter_url(status_filter, "ALL")}">Semua PIC</a>'
    for m in members:
        nm = m["name"]
        pic_pills += f'<a class="pill {"active" if pic_filter == nm else ""}" href="{filter_url(status_filter, nm)}">{esc(nm)}</a>'

    # Tabel tugas
    task_rows = ""
    for t in filtered_tasks:
        score = calc_task_score(t)
        diff = t.get("difficulty", "Easy")
        weight = get_difficulty_weight(diff)
        diff_badge = (
            "badge-success" if diff == "Easy" else ("badge-warning" if diff == "Medium" else "badge-danger")
        )
        ontime = is_task_on_time(t)
        if t.get("status") == "Done":
            dl_note = (
                '<span class="badge badge-success">Selesai Tepat Waktu</span>'
                if ontime
                else '<span class="badge badge-danger">Selesai Terlambat</span>'
            )
        elif ontime is False:
            dl_note = '<span class="badge badge-danger">Lewat Deadline</span>'
        else:
            dl_note = ""

        # Dropdown ubah PIC cepat
        pic_select = "".join(
            f'<option value="{esc(m["name"])}" {"selected" if m["name"] == t.get("pic") else ""}>{esc(m["name"])}</option>'
            for m in members
        )

        # Dropdown ubah status
        status_select = "".join(
            f'<option value="{esc(st)}" {"selected" if st == t.get("status") else ""}>{esc(st)}</option>'
            for st in STATUS_OPTIONS
        )

        task_rows += f"""
        <tr>
          <td>
            <strong>{esc(t.get('title'))}</strong>
            <div style="margin-top:4px;">{dl_note}</div>
          </td>
          <td>
            <form method="POST" action="/tasks/reassign" class="inline-form">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="next" value="{esc(filter_url(status_filter, pic_filter))}">
              <select name="new_pic" style="width:auto; padding:5px 8px; font-size:13px;" onchange="this.form.submit()">
                {pic_select}
              </select>
              <noscript><button type="submit" class="btn btn-outline btn-sm">Pindah</button></noscript>
            </form>
          </td>
          <td>{fmt_num(t.get('hours', 0))} jam</td>
          <td><span class="badge {diff_badge}">{esc(diff)} ({weight:.1f}&times;)</span></td>
          <td><strong>{fmt_num(score)}</strong></td>
          <td style="white-space:nowrap;">{esc(t.get('deadline', '-'))}</td>
          <td>
            <form method="POST" action="/tasks/status" class="inline-form">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="next" value="{esc(filter_url(status_filter, pic_filter))}">
              <select name="status" style="width:auto; padding:5px 8px; font-size:13px;" onchange="this.form.submit()">
                {status_select}
              </select>
              <button type="submit" class="btn btn-outline btn-sm">Ubah</button>
            </form>
          </td>
          <td style="text-align:right;">
            <form method="POST" action="/tasks/delete" style="margin:0" onsubmit="return confirm('Hapus tugas ini?')">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="next" value="{esc(filter_url(status_filter, pic_filter))}">
              <button type="submit" class="btn btn-danger-outline btn-sm">Hapus</button>
            </form>
          </td>
        </tr>
        """

    tasks_table_html = (
        f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Tugas</th>
                <th>PIC</th>
                <th>Estimasi</th>
                <th>Kesulitan</th>
                <th>Skor</th>
                <th>Deadline</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>{task_rows}</tbody>
          </table>
        </div>
        """
        if filtered_tasks
        else '<div class="empty-state">Tidak ada tugas yang cocok dengan filter ini.</div>'
    )

    content = f"""
    <div class="page-header">
      <h1>Tracker Tugas &amp; Auto-Balance</h1>
      <p>Tambahkan tugas, kelola kapasitas jam luang mingguan anggota, ubah status progres, dan seimbangkan beban secara otomatis.</p>
    </div>

    {auto_balance_html}

    <div class="grid-2-uneven">
      <div class="card">
        <h2 class="card-title">Tambah Tugas Baru</h2>
        <p class="card-sub">Skor beban dihitung otomatis dari Estimasi Jam &times; Bobot Kesulitan.</p>
        {add_task_form}
      </div>

      <div class="card">
        <h2 class="card-title">Anggota &amp; Kapasitas Mingguan</h2>
        <p class="card-sub">Atur jam luang mingguan tiap anggota sebagai acuan kapasitas beban.</p>
        <form method="POST" action="/members/add">
          <div class="form-grid">
            <div>
              <label for="member_name">Nama Anggota</label>
              <input type="text" id="member_name" name="name" placeholder="Contoh: Eko" required>
            </div>
            <div>
              <label for="weekly_capacity">Kapasitas (Jam/Mg)</label>
              <input type="number" id="weekly_capacity" name="weekly_capacity" min="1" max="80" step="0.5" value="10" required>
            </div>
            <div class="full">
              <button type="submit" class="btn btn-outline btn-sm">+ Tambah Anggota</button>
            </div>
          </div>
        </form>
        {members_list_html}
      </div>
    </div>

    <div class="card">
      <h2 class="card-title">Daftar Tugas Proyek</h2>
      <p class="card-sub">Filter berdasarkan status atau PIC, lalu ubah status langsung dari tabel.</p>
      <div class="pill-bar">{status_pills}</div>
      <div class="pill-bar">{pic_pills}</div>
      {tasks_table_html}
    </div>
    """
    return render_layout("tracker", "Tracker Tugas", content, flash)


def render_schedule_page(
    data: dict[str, Any],
    selected_member: str | None = None,
    flash: tuple[str, str] | None = None,
) -> str:
    members = [m["name"] for m in data.get("members", [])]
    sched = compute_schedule_analysis(data)

    if not members:
        content = """
        <div class="page-header">
          <h1>Banding Jadwal Tim (Timetable Mingguan)</h1>
          <p>Petakan jadwal kuliah atau kegiatan sibuk anggota per jam (07.00–18.00) untuk menemukan waktu kosong bersama secara otomatis.</p>
        </div>
        <div class="card"><div class="empty-state">Belum ada anggota. Tambahkan anggota di <a href="/tracker">Tracker Tugas</a> terlebih dahulu.</div></div>
        """
        return render_layout("jadwal", "Banding Jadwal", content, flash)

    # Mode tampilan: "ALL" (gabungan semua anggota) atau nama anggota spesifik (mode tandai cepat)
    view_mode = selected_member if selected_member in members else "ALL"
    member_color_cls = {name: f"mc-{idx % 6}" for idx, name in enumerate(members)}

    total_m = sched["total_members"]
    best_windows = sched["best_windows"]

    # 1. Banner highlight otomatis waktu rapat terbaik (The Bay #FCE6B7)
    if best_windows:
        is_all = sched["has_all_free"]
        heading = (
            f"Highlight Slot Kosong Bersama — All Free ({sched['max_free']}/{total_m} Anggota)"
            if is_all
            else f"Slot Rapat Terbaik ({sched['max_free']}/{total_m} Anggota Free)"
        )
        chips = "".join(
            f'<span class="badge {"badge-success" if is_all else "badge-info"}" style="margin:5px 6px 0 0; font-size:12.5px;">'
            f'{esc(w["day"])} &middot; {w["start_hour"]:02d}.00&ndash;{w["end_hour"]:02d}.00 '
            f'({w["duration"]} jam)</span>'
            for w in best_windows[:8]
        )
        best_html = f"""
        <div class="alert-box alert-warn">
          <div>
            <div style="font-weight:800; font-size:15px;">{heading}</div>
            <div style="font-size:13px; margin-top:2px;">
              Slot jam dengan ketersediaan tertinggi disorot otomatis berwarna kuning hangat pada timetable di bawah.
            </div>
            <div style="margin-top:6px;">{chips}</div>
          </div>
        </div>
        """
    else:
        best_html = """
        <div class="alert-box alert-warn">
          <div>Seluruh jam (07.00–18.00) saat ini penuh oleh kegiatan anggota. Hapus atau ubah salah satu blok jadwal sibuk untuk menemukan waktu rapat.</div>
        </div>
        """

    # 2. Form tambah blok jadwal sibuk (kuliah / kegiatan)
    default_form_member = view_mode if view_mode != "ALL" else members[0]
    member_opts = "".join(
        f'<option value="{esc(m)}" {"selected" if m == default_form_member else ""}>{esc(m)}</option>'
        for m in members
    )
    day_opts = "".join(f'<option value="{esc(d)}">{esc(d)}</option>' for d in DAYS)
    start_opts = "".join(
        f'<option value="{h}" {"selected" if h == 8 else ""}>{h:02d}.00</option>'
        for h in TIMETABLE_HOURS
    )
    end_opts = "".join(
        f'<option value="{h}" {"selected" if h == 10 else ""}>{h:02d}.00</option>'
        for h in range(TIMETABLE_HOURS[0] + 1, TIMETABLE_HOURS[-1] + 2)
    )

    add_block_form = f"""
    <form method="POST" action="/jadwal/add">
      <input type="hidden" name="view" value="{esc(view_mode)}">
      <div class="form-grid" style="grid-template-columns: repeat(5, minmax(0, 1fr)); align-items:end;">
        <div>
          <label for="sched_member">Anggota</label>
          <select id="sched_member" name="member" required>{member_opts}</select>
        </div>
        <div>
          <label for="sched_day">Hari</label>
          <select id="sched_day" name="day" required>{day_opts}</select>
        </div>
        <div>
          <label for="start_hour">Jam Mulai</label>
          <select id="start_hour" name="start_hour" required>{start_opts}</select>
        </div>
        <div>
          <label for="end_hour">Jam Selesai</label>
          <select id="end_hour" name="end_hour" required>{end_opts}</select>
        </div>
        <div>
          <label for="sched_title">Kegiatan / Kuliah</label>
          <input type="text" id="sched_title" name="title" placeholder="Contoh: Kuliah DDP" required>
        </div>
        <div class="full" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <span style="font-size:12px; color:var(--ink-muted);">
            Tips: Pilih nama anggota di tab timetable di bawah jika ingin klik langsung per jam untuk menandai Sibuk/Kosong.
          </span>
          <button type="submit" class="btn btn-sm">+ Tambah Jadwal Sibuk</button>
        </div>
      </div>
    </form>
    """

    # 3. Filter mode timetable (Gabungan Tim vs per Anggota)
    mode_pills = (
        f'<a class="pill {"active" if view_mode == "ALL" else ""}" href="/jadwal">Gabungan Tim (Semua Anggota)</a>'
    )
    for m in members:
        count_m = sum(1 for b in sched["blocks"] if b["member"] == m)
        mode_pills += (
            f'<a class="pill {"active" if view_mode == m else ""}" '
            f'href="/jadwal?member={quote(m)}">{esc(m)} ({count_m} blok)</a>'
        )

    # Legenda warna anggota + status slot
    member_legend_chips = "".join(
        f'<span class="member-chip-legend {member_color_cls[m]}">{esc(m)}</span>'
        for m in members
    )

    # 4. Bangun tabel Timetable Mingguan (Senin-Sabtu, 07.00-18.00 per jam)
    day_headers = "".join(f"<th>{esc(d)}</th>" for d in DAYS)
    tt_rows = ""
    for hour in TIMETABLE_HOURS:
        time_label = f"{hour:02d}.00–{hour + 1:02d}.00"
        row_cells = ""
        for day in DAYS:
            cell = sched["grid"][day][hour]

            if view_mode == "ALL":
                blocks = cell["blocks"]
                if cell["is_all_free"]:
                    cell_cls = "tt-cell tt-cell-allfree"
                    inner = f"""
                    <div class="tt-allfree-box">
                      <span class="tt-free-badge">All Free</span>
                      <span style="font-size:11px; font-weight:700;">{total_m}/{total_m} kosong</span>
                    </div>
                    """
                else:
                    if cell["is_best"]:
                        cell_cls = "tt-cell tt-cell-best"
                    elif cell["free_count"] == 0:
                        cell_cls = "tt-cell tt-cell-fullbusy"
                    else:
                        cell_cls = "tt-cell tt-cell-partial"

                    event_cards = "".join(
                        f"""
                        <div class="tt-event {member_color_cls.get(b['member'], 'mc-0')}">
                          <div class="tt-event-head">
                            <span>{esc(b['member'])}</span>
                            <span style="font-weight:600; opacity:0.8;">{int(b['start_hour']):02d}&ndash;{int(b['end_hour']):02d}</span>
                          </div>
                          <div class="tt-event-title">{esc(b['title'])}</div>
                        </div>
                        """
                        for b in blocks
                    )
                    free_list = ", ".join(cell["free_members"]) if cell["free_members"] else "Tidak ada"
                    badge_best = (
                        f'<span class="tt-free-badge">Terbaik {cell["free_count"]}/{total_m}</span>'
                        if cell["is_best"]
                        else f'<span>{cell["free_count"]}/{total_m} free</span>'
                    )
                    inner = f"""
                    <div class="tt-events">{event_cards}</div>
                    <div class="tt-status-row" title="Free: {esc(free_list)}">
                      {badge_best}
                    </div>
                    """
                row_cells += f'<td class="{cell_cls}">{inner}</td>'
            else:
                # Mode personal anggota: tampilkan blok anggota tsb + tombol toggle 1-klik Sibuk/Kosong
                m_blocks = [b for b in cell["blocks"] if b["member"] == view_mode]
                if m_blocks:
                    cell_cls = "tt-cell tt-cell-partial"
                    event_cards = "".join(
                        f"""
                        <div class="tt-event {member_color_cls.get(view_mode, 'mc-0')}">
                          <div class="tt-event-head">
                            <span>{esc(view_mode)}</span>
                            <span style="font-weight:600; opacity:0.8;">{int(b['start_hour']):02d}&ndash;{int(b['end_hour']):02d}</span>
                          </div>
                          <div class="tt-event-title">{esc(b['title'])}</div>
                        </div>
                        """
                        for b in m_blocks
                    )
                    inner = f"""
                    <div class="tt-events">{event_cards}</div>
                    <form method="POST" action="/jadwal/toggle" style="margin:0;">
                      <input type="hidden" name="member" value="{esc(view_mode)}">
                      <input type="hidden" name="day" value="{esc(day)}">
                      <input type="hidden" name="hour" value="{hour}">
                      <button type="submit" class="tt-toggle-btn is-busy">Tandai Kosong</button>
                    </form>
                    """
                else:
                    cell_cls = "tt-cell tt-cell-allfree" if cell["is_all_free"] else "tt-cell tt-cell-personal-free"
                    team_hint = (
                        '<span class="tt-free-badge">Tim All Free</span>'
                        if cell["is_all_free"]
                        else f'<span style="font-size:10.5px; color:var(--ink-muted);">Kosong ({cell["free_count"]}/{total_m} tim)</span>'
                    )
                    inner = f"""
                    <div class="tt-allfree-box" style="min-height:28px;">
                      {team_hint}
                    </div>
                    <form method="POST" action="/jadwal/toggle" style="margin:0;">
                      <input type="hidden" name="member" value="{esc(view_mode)}">
                      <input type="hidden" name="day" value="{esc(day)}">
                      <input type="hidden" name="hour" value="{hour}">
                      <button type="submit" class="tt-toggle-btn">+ Tandai Sibuk</button>
                    </form>
                    """
                row_cells += f'<td class="{cell_cls}">{inner}</td>'

        tt_rows += f'<tr><td class="time-col">{time_label}</td>{row_cells}</tr>'

    # 5. Tabel Rekomendasi Rentang Jam Rapat Teratas
    win_rows = ""
    for w in sched["windows"][:8]:
        bcls = "badge-warning" if w["is_all_free"] else ("badge-success" if w["free_count"] == sched["max_free"] else "badge-info")
        label_status = "All Free" if w["is_all_free"] else f"{w['free_count']}/{total_m} Free"
        win_rows += f"""
        <tr>
          <td><strong>{esc(w['day'])}</strong></td>
          <td style="white-space:nowrap;">{w['start_hour']:02d}.00 &ndash; {w['end_hour']:02d}.00 ({w['duration']} jam)</td>
          <td><span class="badge {bcls}">{label_status} ({w['pct']:.0f}%)</span></td>
          <td>{esc(', '.join(w['free_members']))}</td>
        </tr>
        """
    windows_table = (
        f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Hari</th><th>Rentang Jam</th><th>Ketersediaan</th><th>Anggota yang Free</th></tr>
            </thead>
            <tbody>{win_rows}</tbody>
          </table>
        </div>
        """
        if win_rows
        else '<div class="empty-state">Belum ada rentang jam kosong.</div>'
    )

    # 6. Daftar Jadwal Sibuk Tersimpan (dengan tombol Hapus)
    shown_blocks = (
        [b for b in sched["blocks"] if b["member"] == view_mode]
        if view_mode != "ALL"
        else sched["blocks"]
    )
    block_rows = ""
    for b in shown_blocks:
        block_rows += f"""
        <tr>
          <td><span class="member-chip-legend {member_color_cls.get(b['member'], 'mc-0')}" style="padding:2px 8px; font-size:11.5px;">{esc(b['member'])}</span></td>
          <td><strong>{esc(b['day'])}</strong></td>
          <td style="white-space:nowrap;">{int(b['start_hour']):02d}.00 &ndash; {int(b['end_hour']):02d}.00</td>
          <td>{esc(b['title'])}</td>
          <td style="text-align:right;">
            <form method="POST" action="/jadwal/delete" style="margin:0;">
              <input type="hidden" name="block_id" value="{esc(b['id'])}">
              <input type="hidden" name="view" value="{esc(view_mode)}">
              <button type="submit" class="btn btn-danger-outline btn-sm">Hapus</button>
            </form>
          </td>
        </tr>
        """
    blocks_table = (
        f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Anggota</th><th>Hari</th><th>Jam</th><th>Kegiatan</th><th></th></tr>
            </thead>
            <tbody>{block_rows}</tbody>
          </table>
        </div>
        """
        if shown_blocks
        else '<div class="empty-state">Belum ada blok jadwal sibuk untuk tampilan ini.</div>'
    )

    timetable_sub = (
        "Menampilkan seluruh blok jadwal sibuk anggota per jam (07.00–18.00). Sel berwarna kuning hangat menandai slot kosong bersama (All Free) atau terbanyak free."
        if view_mode == "ALL"
        else f"Mode tandai cepat untuk {esc(view_mode)}: klik '+ Tandai Sibuk' atau 'Tandai Kosong' langsung pada jam yang diinginkan."
    )

    content = f"""
    <div class="page-header">
      <h1>Banding Jadwal Tim (Timetable Mingguan)</h1>
      <p>Tampilan jadwal kuliah mingguan (Senin&ndash;Sabtu, 07.00&ndash;18.00) dengan blok warna per anggota dan sorotan otomatis jam rapat kosong bersama.</p>
    </div>

    {best_html}

    <div class="card">
      <h2 class="card-title">Tambah Blok Jadwal Sibuk / Kuliah</h2>
      <p class="card-sub">Masukkan jadwal kelas, praktikum, atau kegiatan rutin anggota agar sistem menghitung irisan waktu kosong otomatis.</p>
      {add_block_form}
    </div>

    <div class="card">
      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:10px;">
        <div>
          <h2 class="card-title">Timetable Mingguan (07.00&ndash;18.00)</h2>
          <p class="card-sub" style="margin-bottom:0;">{timetable_sub}</p>
        </div>
      </div>

      <div class="pill-bar" style="margin-top:12px;">{mode_pills}</div>

      <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; margin-bottom:14px;">
        <div style="display:flex; flex-wrap:wrap; gap:6px; align-items:center;">
          <span style="font-size:12px; font-weight:700; color:var(--ink-muted); margin-right:2px;">Warna Anggota:</span>
          {member_legend_chips}
        </div>
        <div class="legend" style="margin-bottom:0;">
          <span><span class="legend-dot" style="background:var(--bay);"></span>All Free / Slot Terbaik</span>
          <span><span class="legend-dot" style="background:var(--sage);"></span>Kosong (Mode Personal)</span>
          <span><span class="legend-dot" style="background:rgba(81,50,41,0.12);"></span>Semua Sibuk</span>
        </div>
      </div>

      <div class="table-wrap">
        <table class="timetable">
          <thead>
            <tr>
              <th class="time-col">Jam</th>
              {day_headers}
            </tr>
          </thead>
          <tbody>{tt_rows}</tbody>
        </table>
      </div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2 class="card-title">Rekomendasi Rentang Waktu Rapat</h2>
        <p class="card-sub">Jam kosong beruntun diurutkan dari jumlah anggota free terbanyak dan durasi terpanjang.</p>
        {windows_table}
      </div>

      <div class="card">
        <h2 class="card-title">Daftar Blok Jadwal Sibuk ({len(shown_blocks)})</h2>
        <p class="card-sub">Kelola atau hapus kegiatan yang sudah tercatat di timetable.</p>
        {blocks_table}
      </div>
    </div>
    """
    return render_layout("jadwal", "Banding Jadwal", content, flash)


def render_review_page(
    data: dict[str, Any],
    flash: tuple[str, str] | None = None,
) -> str:
    members = [m["name"] for m in data.get("members", [])]
    reviews = data.get("reviews", [])
    recap = compute_peer_review_summary(data)

    # Rekap Kontribusi Akhir
    recap_rows = ""
    for r in recap:
        peer_text = f"{r['peer_score_100']:.1f}" if r["peer_score_100"] is not None else "-"
        ontime_text = (
            f"{r['ontime_score_100']:.1f} ({r['on_time_done']}/{r['evaluated_tasks']})"
            if r["ontime_score_100"] is not None
            else "Belum ada"
        )
        final_val = r["final_score"]
        final_bar = ""
        if final_val is not None:
            fill_cls = (
                "fill-green"
                if final_val >= 85
                else ("fill-blue" if final_val >= 70 else ("fill-amber" if final_val >= 55 else "fill-red"))
            )
            final_bar = f"""
            <div style="display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:4px;">
              <strong>{final_val:.1f} / 100</strong>
            </div>
            <div class="progress-track">
              <div class="progress-fill {fill_cls}" style="width:{min(100.0, final_val):.1f}%"></div>
            </div>
            """
        else:
            final_bar = '<span style="color:var(--ink-muted);">-</span>'

        def fmt_aspect(v: float | None) -> str:
            return f"{v:.1f}" if v is not None else "-"

        recap_rows += f"""
        <tr>
          <td>
            <strong>{esc(r['name'])}</strong>
            <div style="font-size:11.5px; color:var(--ink-muted);">{r['review_count']} review &middot; {r['done_total']}/{r['total_tasks']} tugas Done</div>
          </td>
          <td>{fmt_aspect(r['avg_contribution'])}</td>
          <td>{fmt_aspect(r['avg_communication'])}</td>
          <td>{fmt_aspect(r['avg_punctuality'])}</td>
          <td><strong>{peer_text}</strong></td>
          <td>{ontime_text}</td>
          <td style="min-width:140px;">{final_bar}</td>
          <td><span class="badge {r['grade_class']}">{esc(r['grade'])}</span></td>
        </tr>
        """

    recap_html = (
        f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Anggota</th>
                <th>Kontribusi</th>
                <th>Komunikasi</th>
                <th>Tepat Waktu</th>
                <th>Skor Peer (0-100)</th>
                <th>Tugas Tepat Waktu</th>
                <th>Skor Kontribusi Akhir</th>
                <th>Predikat</th>
              </tr>
            </thead>
            <tbody>{recap_rows}</tbody>
          </table>
        </div>
        """
        if recap
        else '<div class="empty-state">Tambahkan anggota di Tracker terlebih dahulu.</div>'
    )

    # Form Peer Review
    if len(members) >= 2:
        member_opts = "".join(f'<option value="{esc(m)}">{esc(m)}</option>' for m in members)
        reviewee_opts = "".join(
            f'<option value="{esc(m)}" {"selected" if idx == 1 else ""}>{esc(m)}</option>'
            for idx, m in enumerate(members)
        )
        score_opts = """
          <option value="5">5 — Sangat Baik</option>
          <option value="4" selected>4 — Baik</option>
          <option value="3">3 — Cukup</option>
          <option value="2">2 — Kurang</option>
          <option value="1">1 — Sangat Kurang</option>
        """
        form_html = f"""
        <form method="POST" action="/review/add">
          <div class="form-grid">
            <div>
              <label for="reviewer">Nama Penilai</label>
              <select id="reviewer" name="reviewer" required>{member_opts}</select>
            </div>
            <div>
              <label for="reviewee">Anggota yang Dinilai</label>
              <select id="reviewee" name="reviewee" required>{reviewee_opts}</select>
            </div>
            <div>
              <label for="contribution">Aspek Kontribusi (1–5)</label>
              <select id="contribution" name="contribution" required>{score_opts}</select>
            </div>
            <div>
              <label for="communication">Aspek Komunikasi (1–5)</label>
              <select id="communication" name="communication" required>{score_opts}</select>
            </div>
            <div class="full">
              <label for="punctuality">Aspek Ketepatan Waktu (1–5)</label>
              <select id="punctuality" name="punctuality" required>{score_opts}</select>
            </div>
            <div class="full">
              <label for="note">Catatan / Masukan Singkat</label>
              <textarea id="note" name="note" rows="2" placeholder="Contoh: Selalu hadir rapat tepat waktu dan responsif di grup..."></textarea>
            </div>
            <div class="full">
              <button type="submit" class="btn">Kirim Peer Review</button>
            </div>
          </div>
        </form>
        """
    else:
        form_html = '<div class="empty-state">Butuh minimal 2 anggota tim untuk mengisi Peer Review.</div>'

    # Daftar review masuk
    rev_rows = ""
    for r in reversed(reviews):
        avg_r = (
            float(r.get("contribution", 0))
            + float(r.get("communication", 0))
            + float(r.get("punctuality", 0))
        ) / 3.0
        rev_rows += f"""
        <tr>
          <td><strong>{esc(r.get('reviewer'))}</strong> &rarr; <strong>{esc(r.get('reviewee'))}</strong></td>
          <td>Kontribusi: <strong>{r.get('contribution')}</strong> &middot; Komunikasi: <strong>{r.get('communication')}</strong> &middot; Tepat Waktu: <strong>{r.get('punctuality')}</strong></td>
          <td><span class="badge badge-purple">{avg_r:.1f}/5</span></td>
          <td>{esc(r.get('note') or '-')}</td>
          <td style="white-space:nowrap; color:var(--ink-muted); font-size:12px;">{esc(r.get('created_at', '-'))}</td>
          <td style="text-align:right;">
            <form method="POST" action="/review/delete" style="margin:0" onsubmit="return confirm('Hapus review ini?')">
              <input type="hidden" name="review_id" value="{esc(r['id'])}">
              <button type="submit" class="btn btn-danger-outline btn-sm">Hapus</button>
            </form>
          </td>
        </tr>
        """

    reviews_list_html = (
        f"""
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Penilai &rarr; Dinilai</th>
                <th>Rincian Skor (1–5)</th>
                <th>Rata-rata</th>
                <th>Catatan</th>
                <th>Tanggal</th>
                <th></th>
              </tr>
            </thead>
            <tbody>{rev_rows}</tbody>
          </table>
        </div>
        """
        if reviews
        else '<div class="empty-state">Belum ada Peer Review yang dikirim.</div>'
    )

    content = f"""
    <div class="page-header">
      <h1>Peer Review &amp; Rekap Kontribusi Akhir</h1>
      <p>Penilaian objektif yang menggabungkan evaluasi antaranggota dan ketepatan penyelesaian tugas terhadap deadline.</p>
    </div>

    <div class="card">
      <h2 class="card-title">Rekap Kontribusi Akhir per Anggota</h2>
      <p class="card-sub">
        <strong>Rumus:</strong> Skor Kontribusi Akhir = <strong>60%</strong> Skor Peer Review (rata-rata Kontribusi, Komunikasi, Ketepatan Waktu)
        + <strong>40%</strong> Skor Ketepatan Tugas (persentase tugas selesai pada/sebelum deadline).
      </p>
      {recap_html}
    </div>

    <div class="grid-2-uneven">
      <div class="card">
        <h2 class="card-title">Riwayat Peer Review ({len(reviews)})</h2>
        <p class="card-sub">Semua evaluasi antaranggota yang tersimpan di proyek ini.</p>
        {reviews_list_html}
      </div>

      <div class="card">
        <h2 class="card-title">Form Penilaian Antaranggota</h2>
        <p class="card-sub">Penilai tidak boleh menilai dirinya sendiri.</p>
        {form_html}
      </div>
    </div>
    """
    return render_layout("review", "Peer Review", content, flash)
