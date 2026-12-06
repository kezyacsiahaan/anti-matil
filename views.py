"""Renderer halaman HTML berbasis template di folder templates/ untuk ANTI MATIL."""

from __future__ import annotations

import html
import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote

from logic import (
    calc_task_score,
    compute_member_workloads,
    compute_peer_review_summary,
    compute_schedule_analysis,
    get_difficulty_weight,
    get_fairness_status,
    is_task_on_time,
    suggest_any_balance_move,
    suggest_redistribution,
)
from storage import DAYS, DIFFICULTY_WEIGHTS, STATUS_OPTIONS, TIMETABLE_HOURS

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
LOGO_EXTENSIONS = {".svg", ".png", ".webp", ".jpg", ".jpeg"}
LOGO_CANDIDATES = ("logo.svg", "logo.png", "logo.webp", "logo.jpg", "logo.jpeg")


def find_custom_logo_url() -> str | None:
    """Mendeteksi otomatis file logo kustom di folder static/ (misal logo.png atau *logo*.png)."""
    for filename in LOGO_CANDIDATES:
        if (STATIC_DIR / filename).is_file():
            return f"/static/{quote(filename)}"
    if STATIC_DIR.is_dir():
        for path in sorted(STATIC_DIR.iterdir()):
            if (
                path.is_file()
                and path.suffix.lower() in LOGO_EXTENSIONS
                and "logo" in path.name.lower()
            ):
                return f"/static/{quote(path.name)}"
    return None


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def fmt_num(value: float | int) -> str:
    val = float(value)
    if val.is_integer():
        return str(int(val))
    return f"{val:.1f}"


def member_initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def render_template(filename: str, **context: Any) -> str:
    """Membaca file HTML di templates/ dan mengganti placeholder {{key}}."""
    raw = (TEMPLATES_DIR / filename).read_text(encoding="utf-8")
    for key, val in context.items():
        raw = raw.replace(f"{{{{{key}}}}}", "" if val is None else str(val))
    return raw


# --- INLINE SVG ICONS (ringan, tanpa library eksternal) ---
ICON_DASH = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="9" rx="2"/><rect x="14" y="3" width="7" height="5" rx="2"/><rect x="14" y="12" width="7" height="9" rx="2"/><rect x="3" y="16" width="7" height="5" rx="2"/></svg>'
ICON_TEAM = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
ICON_TRACKER = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>'
ICON_CAL = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="3"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>'
ICON_STAR = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
ICON_SCALE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v18"/><path d="M5 7h14"/><path d="M3 13l2-6 2 6a2.5 2.5 0 0 1-4 0z"/><path d="M17 13l2-6 2 6a2.5 2.5 0 0 1-4 0z"/><path d="M8 21h8"/></svg>'
ICON_CHECK = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/></svg>'
ICON_CLOCK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>'
ICON_SPARK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2-6.8L3 11l6.8-2.2L12 2z"/></svg>'
ICON_BOLT = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>'
ICON_TRASH = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>'


def build_mascot_context(data: dict[str, Any] | None) -> tuple[str, str, str]:
    """Menyiapkan mood, sapaan, dan daftar tips kontekstual untuk maskot kucing Cungpruy."""
    if not data:
        tips = ["Meow~ Klik Cungpruy buat elus atau cek tips tim!"]
        return "mood-ok", tips[0], json.dumps(tips, ensure_ascii=False)

    analysis = compute_member_workloads(data)
    s = analysis["summary"]
    rec = suggest_redistribution(data)
    sched = compute_schedule_analysis(data)

    tips: list[str] = []
    mood_cls = "mood-ok"

    if not analysis["members"]:
        greeting = "Meow~ Yuk tambah anggota dulu di tab Tim!"
        tips.append(greeting)
    elif rec:
        mood_cls = "mood-warn"
        greeting = f"Meow! Pembagian tugas {rec['from_member']} bisa diperbaiki. Pindahin 1 tugas ke {rec['to_member']} yuk!"
        tips.append(greeting)
    elif s["overload_count"] > 0:
        mood_cls = "mood-warn"
        greeting = f"Ada {s['overload_count']} anggota overload nih, cek Dashboard ya!"
        tips.append(greeting)
    elif s["total_tasks"] > 0 and s["done_count"] == s["total_tasks"]:
        greeting = "Purr~ Semua tugas tim sudah 100% selesai! Keren banget!"
        tips.append(greeting)
    else:
        greeting = f"Purr~ Tidak ada overload terdeteksi! Progres sekarang {s['progress_pct']:.0f}%."
        tips.append(greeting)

    if sched["best_windows"]:
        w = sched["best_windows"][0]
        label = "semua free" if w["is_all_free"] else f"{w['free_count']}/{w['total']} free"
        tips.append(
            f"Rapat yuk hari {w['day']} jam {w['start_hour']:02d}.00–{w['end_hour']:02d}.00 ({label})!"
        )

    if s["total_tasks"] > 0:
        tips.append(
            f"Total ada {s['total_tasks']} tugas ({s['done_count']} Done, {s['in_progress_count']} Jalan)."
        )
    tips.append("Klik aku kapan aja kalau butuh semangat ngerjain proyek!")

    return mood_cls, greeting, json.dumps(tips, ensure_ascii=False)


def render_layout(
    active_tab: str,
    title: str,
    content_html: str,
    flash: tuple[str, str] | None = None,
    data: dict[str, Any] | None = None,
) -> str:
    tabs = [
        ("dashboard", "/", "Dashboard", ICON_DASH),
        ("tim", "/tim", "Tim", ICON_TEAM),
        ("tracker", "/tracker", "Tracker", ICON_TRACKER),
        ("jadwal", "/jadwal", "Jadwal", ICON_CAL),
        ("review", "/review", "Peer Review", ICON_STAR),
        ("activity", "/activity", "Activity Log", ICON_CLOCK),

    ]
    nav_links = "\n".join(
        f'<a href="{href}" class="{"active" if key == active_tab else ""}">{icon}<span>{label}</span></a>'
        for key, href, label, icon in tabs
    )

    flash_html = ""
    if flash and flash[1]:
        kind, message = flash
        cls = f"flash-{kind}" if kind in {"success", "warning", "danger", "info"} else "flash-info"
        flash_html = f'<div class="flash {cls}">{ICON_SPARK}<span>{esc(message)}</span></div>'

    logo_url = find_custom_logo_url()
    if logo_url:
        brand_html = f'<img class="brand-wordmark" src="{esc(logo_url)}" alt="ANTI MATIL">'
        favicon_html = f'<link rel="icon" href="{esc(logo_url)}">'
    else:
        brand_html = """
        <div class="brand-logo">AM</div>
        <div>
          <div class="brand-title">ANTI MATIL</div>
          <div class="brand-sub">Workload &amp; Schedule Balancer</div>
        </div>
        """
        favicon_html = ""

    mascot_mood_cls, mascot_greeting, mascot_tips_json = build_mascot_context(data)

    next_path = "/" if active_tab == "dashboard" else f"/{active_tab}"
    return render_template(
        "layout.html",
        title=esc(title),
        favicon_html=favicon_html,
        brand_html=brand_html,
        nav_links=nav_links,
        next_path=esc(next_path),
        flash_html=flash_html,
        content_html=content_html,
        mascot_mood_cls=mascot_mood_cls,
        mascot_greeting=esc(mascot_greeting),
        mascot_tips_json=esc(mascot_tips_json),
    )


def render_team_page(
    data: dict[str, Any],
    flash: tuple[str, str] | None = None,
) -> str:
    analysis = compute_member_workloads(data)
    member_stats = analysis["members"]
    members = data.get("members", [])
    busy_blocks = data.get("busy_blocks", [])
    stats_by_name = {m["name"]: m for m in member_stats}
    member_color = {m["name"]: f"mc-{idx % 6}" for idx, m in enumerate(members)}

    total_capacity = sum(float(m.get("weekly_capacity", 0)) for m in members)

    cards_html = ""
    for m in members:
        name = m["name"]
        st = stats_by_name.get(
            name,
            {
                "task_count": 0,
                "done_count": 0,
                "active_hours": 0.0,
                "total_hours": 0.0,
                "total_score": 0.0,
                "capacity_pct": 0.0,
                "status": "Seimbang",
                "status_class": "badge-success",
            },
        )
        av_cls = member_color.get(name, "mc-0")
        cap_w = min(100.0, float(st["capacity_pct"]))
        cap_fill = (
            "fill-ink"
            if st["capacity_pct"] > 100.0
            else ("fill-bay" if st["capacity_pct"] >= 80.0 else "fill-sage")
        )
        busy_hours = sum(
            max(0, int(b["end_hour"]) - int(b["start_hour"]))
            for b in busy_blocks
            if b.get("member") == name
        )

        cards_html += f"""
        <article class="profile-card">
          <div class="profile-head">
            <div style="display:flex; align-items:center; gap:12px;">
              <div class="avatar avatar-lg {av_cls}">{esc(member_initials(name))}</div>
              <div>
                <div style="font-size:18px; font-weight:800;">{esc(name)}</div>
                <span class="badge {st['status_class']}" style="margin-top:4px;">{esc(st['status'])}</span>
              </div>
            </div>
            <form method="POST" action="/members/delete" style="margin:0;" onsubmit="return confirm('Hapus anggota {esc(name)} beserta tugas &amp; jadwalnya?')">
              <input type="hidden" name="member_id" value="{esc(m['id'])}">
              <input type="hidden" name="next" value="/tim">
              <button type="submit" class="btn-icon" title="Hapus anggota">{ICON_TRASH}</button>
            </form>
          </div>

          <div style="display:flex; justify-content:space-between; align-items:baseline; font-size:12.5px; font-weight:800;">
            <span style="color:var(--ink-muted);">Jam Aktif Terpakai</span>
            <span>{fmt_num(st['active_hours'])}j / {fmt_num(m['weekly_capacity'])} ({st['capacity_pct']:.0f}%)</span>
          </div>
          <div class="progress-track" style="height:11px;">
            <div class="progress-fill {cap_fill}" style="width:{cap_w:.1f}%"></div>
          </div>

          <div style="display:flex; flex-wrap:wrap; gap:7px;">
            <span class="badge badge-paper">{st['task_count']} tugas ({st['done_count']} Done)</span>
            <span class="badge badge-info">{fmt_num(st['total_hours'])} jam tugas</span>
            <span class="badge badge-paper">{busy_hours} jam sibuk</span>
          </div>

          <form method="POST" action="/members/update" class="team-cap-form">
            <input type="hidden" name="member_id" value="{esc(m['id'])}">
            <input type="hidden" name="next" value="/tim">
            <label for="cap_{esc(m['id'])}" style="margin:0; white-space:nowrap;">Kapasitas</label>
            <input type="number" id="cap_{esc(m['id'])}" name="weekly_capacity" value="{fmt_num(m['weekly_capacity'])}" min="1" max="80" step="0.5" required>
            <span style="font-size:12px; font-weight:700; color:var(--ink-muted);">jam/mg</span>
            <button type="submit" class="btn btn-outline btn-sm">Simpan</button>
          </form>

          <div class="task-foot">
            <a href="/tracker?status=ALL&pic={quote(name)}" class="btn btn-outline btn-xs">{ICON_TRACKER} Tugas {esc(name)}</a>
            <a href="/jadwal?member={quote(name)}" class="btn btn-sky btn-xs">{ICON_CAL} Jadwal {esc(name)}</a>
          </div>
        </article>
        """

    team_cards_html = (
        f'<div class="grid-cards">{cards_html}</div>'
        if members
        else '<div class="card"><div class="empty-state">Belum ada anggota. Tambahkan anggota pertama lewat form di atas atau klik <strong>Demo</strong>.</div></div>'
    )

    content = render_template(
        "tim.html",
        icon_team=ICON_TEAM,
        member_count=len(members),
        total_capacity=fmt_num(total_capacity),
        team_cards_html=team_cards_html,
    )
    return render_layout("tim", "Anggota Tim", content, flash, data=data)


def render_dashboard_page(
    data: dict[str, Any],
    flash: tuple[str, str] | None = None,
) -> str:
    analysis = compute_member_workloads(data)
    members = analysis["members"]
    s = analysis["summary"]
    rec = suggest_redistribution(data)
    sched = compute_schedule_analysis(data)

    member_color = {m["name"]: f"mc-{idx % 6}" for idx, m in enumerate(members)}

    best_wins = sched["best_windows"]
    if best_wins:
        top_w = best_wins[0]
        slot_main = f"{esc(top_w['day'])} &middot; {top_w['start_hour']:02d}.00&ndash;{top_w['end_hour']:02d}.00"
        slot_pill = (
            f'<span class="badge badge-paper">{ICON_SPARK} All Free ({top_w["free_count"]}/{top_w["total"]})</span>'
            if top_w["is_all_free"]
            else f'<span class="badge badge-paper">{top_w["free_count"]}/{top_w["total"]} Free</span>'
        )
        slot_extra = f'<span class="badge badge-paper">{top_w["duration"]} jam</span>'
    else:
        slot_main = "Belum ada slot"
        slot_pill = '<span class="badge badge-paper">Atur di Jadwal</span>'
        slot_extra = ""

    if not members or not s["total_tasks"]:
        banner_html = f"""
        <div class="banner banner-sky">
          <div class="banner-chips">
            <span class="badge badge-paper">{ICON_SPARK} Mulai Cepat</span>
            <strong>Belum ada tugas.</strong>
          </div>
          <a href="/tracker" class="btn btn-sm">+ Tambah Tugas</a>
        </div>
        """
    elif rec:
        banner_html = f"""
        <div class="banner banner-bay">
          <div class="banner-chips">
            <span class="badge badge-danger">{ICON_BOLT} {esc(rec['from_member'])} ({rec['from_cap_before']:.0f}% kapasitas)</span>
            <span>Pindah <strong>&ldquo;{esc(rec['task_title'])}&rdquo;</strong> ({fmt_num(rec['task_score'])} pts) &rarr; <strong>{esc(rec['to_member'])}</strong></span>
            <span class="badge badge-paper">{fmt_num(rec['from_before'])} &rarr; {fmt_num(rec['from_after'])}</span>
          </div>
          <form method="POST" action="/tasks/reassign" style="margin:0">
            <input type="hidden" name="task_id" value="{esc(rec['task_id'])}">
            <input type="hidden" name="new_pic" value="{esc(rec['to_member'])}">
            <input type="hidden" name="next" value="/">
            <button type="submit" class="btn btn-sm">Pindahkan Sekarang</button>
          </form>
        </div>
        """
    elif s["overload_count"] > 0:
        banner_html = f"""
        <div class="banner banner-bay">
          <div class="banner-chips">
            <span class="badge badge-danger">{ICON_BOLT} {s['overload_count']} Overload</span>
            <span>Belum ada pemindahan tugas To Do yang aman dan memperbaiki distribusi.</span>
          </div>
          <a href="/tracker" class="btn btn-outline btn-sm">Lihat Tracker</a>
        </div>
        """
    else:
        banner_html = f"""
        <div class="banner banner-sage">
          <div class="banner-chips">
            <span class="badge badge-paper">{ICON_SPARK} Tim Seimbang</span>
            <strong>Tidak ada overload terdeteksi; cek indeks pemerataan untuk detail.</strong>
          </div>
          <a href="/tracker" class="btn btn-outline btn-sm">Buka Tracker</a>
        </div>
        """

    max_val = s["max_chart_value"]
    wl_cards = ""
    if members:
        for m in members:
            h_w = min(100.0, (m["active_hours"] / max_val) * 100.0) if max_val else 0.0
            sc_w = min(100.0, (m["active_score"] / max_val) * 100.0) if max_val else 0.0
            cap_w = min(100.0, m["capacity_pct"])
            cap_fill = "fill-ink" if m["capacity_pct"] > 100.0 else ("fill-bay" if m["capacity_pct"] >= 80.0 else "fill-sage")
            is_ov = "is-overload" if m["status"] == "Overload" else ""
            av_cls = member_color.get(m["name"], "mc-0")

            wl_cards += f"""
            <div class="wl-item {is_ov}">
              <div class="wl-head">
                <div class="wl-person">
                  <div class="avatar {av_cls}">{esc(member_initials(m['name']))}</div>
                  <div>
                    <div style="font-weight:800; font-size:15px;">{esc(m['name'])}</div>
                    <div style="font-size:11.5px; color:var(--ink-muted); font-weight:700;">
                      {m['task_count']} tugas &middot; Kapasitas {fmt_num(m['weekly_capacity'])}j
                    </div>
                  </div>
                </div>
                <span class="badge {m['status_class']}">{esc(m['status'])}</span>
              </div>

              <div class="bar-row">
                <span style="color:var(--ink-muted);">Jam</span>
                <div class="progress-track"><div class="progress-fill fill-sky" style="width:{h_w:.1f}%"></div></div>
                <div class="bar-num">{fmt_num(m['active_hours'])} jam</div>
              </div>
              <div class="bar-row">
                <span style="color:var(--ink-muted);">Skor</span>
                <div class="progress-track"><div class="progress-fill fill-ink" style="width:{sc_w:.1f}%"></div></div>
                <div class="bar-num">{fmt_num(m['active_score'])} pts</div>
              </div>
              <div class="bar-row">
                <span style="color:var(--ink-muted);">Kapasitas</span>
                <div class="progress-track"><div class="progress-fill {cap_fill}" style="width:{cap_w:.1f}%"></div></div>
                <div class="bar-num">{m['capacity_pct']:.0f}%</div>
              </div>
            </div>
            """
        wl_html = f'<div class="wl-grid">{wl_cards}</div>'
    else:
        wl_html = '<div class="empty-state">Belum ada anggota.</div>'

    done_w = (s["done_count"] / s["total_tasks"] * 100.0) if s["total_tasks"] else 0.0
    prog_w = (s["in_progress_count"] / s["total_tasks"] * 100.0) if s["total_tasks"] else 0.0
    todo_w = (s["todo_count"] / s["total_tasks"] * 100.0) if s["total_tasks"] else 0.0

    fairness = s["fairness_index"]
    fairness_label = get_fairness_status(fairness)
    preview = "Tidak ada rekomendasi pemindahan aman saat ini."
    if rec:
        preview = (f"Simulasi 1 pemindahan: {rec['fairness_before']:.2f} → "
                   f"{rec['fairness_after']:.2f} / 100. "
                   f"Kapasitas penerima: {rec['to_cap_before']:.0f}% → {rec['to_cap_after']:.0f}%.")
    content = render_template(
        "dashboard.html",
        fairness_score=f"{fairness:.2f}" if fairness is not None else "—",
        fairness_label=esc(fairness_label),
        fairness_width=fairness or 0,
        fairness_preview=esc(preview),
        icon_spark=ICON_SPARK,
        icon_tracker=ICON_TRACKER,
        icon_cal=ICON_CAL,
        icon_check=ICON_CHECK,
        icon_scale=ICON_SCALE,
        progress_pct=f"{s['progress_pct']:.0f}",
        done_w=f"{done_w:.1f}",
        prog_w=f"{prog_w:.1f}",
        todo_w=f"{todo_w:.1f}",
        done_count=s["done_count"],
        total_tasks=s["total_tasks"],
        in_progress_count=s["in_progress_count"],
        bal_card_cls="is-bay" if s["overload_count"] else "",
        bal_big=f"{s['overload_count']} Overload" if s["overload_count"] else "Seimbang",
        total_hours=fmt_num(s["active_hours"]),
        total_score=fmt_num(s["active_score"]),
        bal_pill=f'<span class="badge badge-paper">Beban aktif</span>' if members else "",
        slot_main=slot_main,
        slot_pill=slot_pill,
        slot_extra=slot_extra,
        banner_html=banner_html,
        wl_html=wl_html,
    )
    return render_layout("dashboard", "Dashboard", content, flash, data=data)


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
    member_color = {m["name"]: f"mc-{idx % 6}" for idx, m in enumerate(members)}
    stats_by_name = {m["name"]: m for m in member_stats}

    if len(member_stats) >= 2 and suggestion:
        ab_html = f"""
        <div class="banner banner-sky">
          <div class="banner-chips">
            <span class="badge badge-paper">{ICON_BOLT} Auto-Balance</span>
            <span><strong>&ldquo;{esc(suggestion['task_title'])}&rdquo;</strong> ({fmt_num(suggestion['task_score'])} pts)</span>
            <span class="badge badge-warning">{esc(suggestion['from_member'])} &rarr; {esc(suggestion['to_member'])}</span>
          </div>
          <div style="display:flex; gap:8px; flex-wrap:wrap;">
            <form method="POST" action="/tasks/autobalance" style="margin:0">
              <input type="hidden" name="mode" value="single">
              <button type="submit" class="btn btn-sm">Pindah 1 Tugas</button>
            </form>
            <form method="POST" action="/tasks/autobalance" style="margin:0">
              <input type="hidden" name="mode" value="full">
              <button type="submit" class="btn btn-sage btn-sm">Optimalkan (maks. 5)</button>
            </form>
          </div>
        </div>
        """
    elif len(member_stats) >= 2 and tasks:
        ab_html = f"""
        <div class="banner banner-sage">
          <div class="banner-chips">
            <span class="badge badge-paper">{ICON_SPARK} Cek Distribusi</span>
            <strong>Tidak ada pemindahan tugas To Do yang memenuhi batas kapasitas dan memperbaiki distribusi.</strong>
          </div>
        </div>
        """
    else:
        ab_html = ""

    default_deadline = date.today().isoformat()
    if members:
        pic_opts = "".join(f'<option value="{esc(m["name"])}">{esc(m["name"])}</option>' for m in members)
        diff_opts = "".join(
            f'<option value="{esc(k)}">{esc(k)} ({v:.1f}x)</option>'
            for k, v in DIFFICULTY_WEIGHTS.items()
        )
        add_task_html = f"""
        <form method="POST" action="/tasks/add">
          <div class="form-row">
            <div style="grid-column: span 2;">
              <label for="title">Nama Tugas</label>
              <input type="text" id="title" name="title" placeholder="Contoh: Desain halaman dashboard" required>
            </div>
            <div>
              <label for="pic">PIC</label>
              <select id="pic" name="pic" required>{pic_opts}</select>
            </div>
            <div>
              <label for="hours">Durasi (Jam)</label>
              <input type="number" id="hours" name="hours" min="0.5" max="100" step="0.5" value="2" required>
            </div>
            <div>
              <label for="difficulty">Kesulitan</label>
              <select id="difficulty" name="difficulty" required>{diff_opts}</select>
            </div>
            <div>
              <label for="deadline">Deadline</label>
              <input type="date" id="deadline" name="deadline" value="{default_deadline}" required>
            </div>
            <div>
              <button type="submit" class="btn" style="width:100%;">+ Tambah</button>
            </div>
          </div>
        </form>
        """
    else:
        add_task_html = '<div class="empty-state">Belum ada anggota tim. Tambahkan dulu di halaman <a href="/tim"><strong>Tim</strong></a>.</div>'

    filtered_tasks = tasks
    if status_filter in STATUS_OPTIONS:
        filtered_tasks = [t for t in filtered_tasks if t.get("status") == status_filter]
    if pic_filter != "ALL":
        filtered_tasks = [t for t in filtered_tasks if t.get("pic") == pic_filter]

    def f_url(st_val: str, p_val: str) -> str:
        return f"/tracker?status={quote(st_val)}&pic={quote(p_val)}"

    status_pills = "".join(
        f'<a class="pill {"active" if status_filter == val else ""}" href="{f_url(val, pic_filter)}">{label}</a>'
        for val, label in [
            ("ALL", f"Semua ({len(tasks)})"),
            ("To Do", f"To Do ({sum(1 for t in tasks if t.get('status') == 'To Do')})"),
            ("In Progress", f"In Progress ({sum(1 for t in tasks if t.get('status') == 'In Progress')})"),
            ("Done", f"Done ({sum(1 for t in tasks if t.get('status') == 'Done')})"),
        ]
    )
    pic_pills = f'<a class="pill {"active" if pic_filter == "ALL" else ""}" href="{f_url(status_filter, "ALL")}">Semua PIC</a>'
    for m in members:
        nm = m["name"]
        pic_pills += f'<a class="pill {"active" if pic_filter == nm else ""}" href="{f_url(status_filter, nm)}">{esc(nm)}</a>'

    cards_html = ""
    current_next = f_url(status_filter, pic_filter)
    for t in filtered_tasks:
        score = calc_task_score(t)
        diff = t.get("difficulty", "Easy")
        weight = get_difficulty_weight(diff)
        st_val = t.get("status", "To Do")
        card_st_cls = "st-done" if st_val == "Done" else ("st-progress" if st_val == "In Progress" else "st-todo")
        diff_badge = "badge-success" if diff == "Easy" else ("badge-info" if diff == "Medium" else "badge-danger")
        score_box_cls = "is-hard" if diff == "Hard" else ""

        ontime = is_task_on_time(t)
        if st_val == "Done":
            dl_pill = (
                f'<span class="badge badge-success">{ICON_CLOCK} Tepat Waktu</span>'
                if ontime
                else f'<span class="badge badge-danger">{ICON_CLOCK} Terlambat</span>'
            )
        elif ontime is False:
            dl_pill = f'<span class="badge badge-danger">{ICON_CLOCK} Lewat {esc(t.get("deadline", ""))}</span>'
        else:
            dl_pill = f'<span class="badge badge-paper">{ICON_CLOCK} {esc(t.get("deadline", "-"))}</span>'

        pic_name = t.get("pic", "-")
        av_cls = member_color.get(pic_name, "mc-0")
        pic_select = "".join(
            f'<option value="{esc(m["name"])}" {"selected" if m["name"] == pic_name else ""}>{esc(m["name"])}</option>'
            for m in members
        )

        status_btns = ""
        for opt, short_lbl, act_cls in [
            ("To Do", "To Do", "active-todo"),
            ("In Progress", "Jalan", "active-progress"),
            ("Done", "Done", "active-done"),
        ]:
            active_c = act_cls if st_val == opt else ""
            status_btns += f"""
            <form method="POST" action="/tasks/status">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="status" value="{esc(opt)}">
              <input type="hidden" name="next" value="{esc(current_next)}">
              <button type="submit" class="status-opt {active_c}">{short_lbl}</button>
            </form>
            """

        cards_html += f"""
        <article class="task-card {card_st_cls}">
          <div class="task-top">
            <h3 class="task-title">{esc(t.get('title'))}</h3>
            <div class="task-score-box {score_box_cls}">
              <div class="task-score-num">{fmt_num(score)}</div>
              <div class="task-score-unit">pts</div>
            </div>
          </div>

          <div class="task-meta">
            <span class="badge {diff_badge}">{esc(diff)} {weight:.1f}&times;</span>
            <span class="badge badge-paper">{fmt_num(t.get('hours', 0))} jam</span>
            {dl_pill}
          </div>

          <div class="status-switch">{status_btns}</div>

          <div class="task-foot">
            <form method="POST" action="/tasks/reassign" style="display:flex; align-items:center; gap:7px; margin:0;">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="next" value="{esc(current_next)}">
              <div class="avatar {av_cls}" style="width:28px; height:28px; font-size:11px;">{esc(member_initials(pic_name))}</div>
              <select name="new_pic" onchange="this.form.submit()" style="width:auto; padding:4px 10px; font-size:12px; border-radius:999px;">
                {pic_select}
              </select>
            </form>
            <form method="POST" action="/tasks/delete" style="margin:0;" onsubmit="return confirm('Hapus tugas ini?')">
              <input type="hidden" name="task_id" value="{esc(t['id'])}">
              <input type="hidden" name="next" value="{esc(current_next)}">
              <button type="submit" class="btn-icon" title="Hapus tugas">{ICON_TRASH}</button>
            </form>
          </div>
        </article>
        """

    grid_tasks_html = (
        f'<div class="grid-cards">{cards_html}</div>'
        if filtered_tasks
        else '<div class="card"><div class="empty-state">Tidak ada tugas pada filter ini.</div></div>'
    )

    content = render_template(
        "tracker.html",
        task_count=len(tasks),
        member_count=len(members),
        ab_html=ab_html,
        icon_team=ICON_TEAM,
        icon_tracker=ICON_TRACKER,
        add_task_html=add_task_html,
        status_pills=status_pills,
        pic_pills=pic_pills,
        grid_tasks_html=grid_tasks_html,
    )
    return render_layout("tracker", "Tracker", content, flash, data=data)


def render_schedule_page(
    data: dict[str, Any],
    selected_member: str | None = None,
    flash: tuple[str, str] | None = None,
) -> str:
    members = [m["name"] for m in data.get("members", [])]
    sched = compute_schedule_analysis(data)

    if not members:
        content = """
        <div class="page-head"><h1>Banding Jadwal</h1></div>
        <div class="card"><div class="empty-state">Tambahkan anggota di <a href="/tim"><strong>Tim</strong></a> terlebih dahulu.</div></div>
        """
        return render_layout("jadwal", "Banding Jadwal", content, flash, data=data)

    view_mode = selected_member if selected_member in members else "ALL"
    member_color_cls = {name: f"mc-{idx % 6}" for idx, name in enumerate(members)}
    total_m = sched["total_members"]
    best_windows = sched["best_windows"]

    if best_windows:
        is_all = sched["has_all_free"]
        tag = f"All Free ({sched['max_free']}/{total_m})" if is_all else f"Terbaik ({sched['max_free']}/{total_m} Free)"
        chips = "".join(
            f'<span class="badge badge-paper">{esc(w["day"])} &middot; {w["start_hour"]:02d}.00&ndash;{w["end_hour"]:02d}.00 ({w["duration"]}j)</span>'
            for w in best_windows[:6]
        )
        best_html = f"""
        <div class="banner banner-bay">
          <div class="banner-chips">
            <span class="badge badge-dark">{ICON_SPARK} {tag}</span>
            {chips}
          </div>
        </div>
        """
    else:
        best_html = f"""
        <div class="banner banner-bay">
          <div class="banner-chips">
            <span class="badge badge-danger">{ICON_CAL} Penuh</span>
            <strong>Belum ada slot kosong di 07.00–18.00.</strong>
          </div>
        </div>
        """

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
      <div class="form-row">
        <div>
          <label for="sched_member">Anggota</label>
          <select id="sched_member" name="member" required>{member_opts}</select>
        </div>
        <div>
          <label for="sched_day">Hari</label>
          <select id="sched_day" name="day" required>{day_opts}</select>
        </div>
        <div>
          <label for="start_hour">Mulai</label>
          <select id="start_hour" name="start_hour" required>{start_opts}</select>
        </div>
        <div>
          <label for="end_hour">Selesai</label>
          <select id="end_hour" name="end_hour" required>{end_opts}</select>
        </div>
        <div style="grid-column: span 2;">
          <label for="sched_title">Kegiatan / Kuliah</label>
          <input type="text" id="sched_title" name="title" placeholder="Kuliah DDP / Praktikum / Rapat" required>
        </div>
        <div>
          <button type="submit" class="btn" style="width:100%;">+ Sibuk</button>
        </div>
      </div>
    </form>
    """

    mode_pills = f'<a class="pill {"active" if view_mode == "ALL" else ""}" href="/jadwal">Semua Anggota</a>'
    for m in members:
        count_m = sum(1 for b in sched["blocks"] if b["member"] == m)
        mode_pills += f'<a class="pill {"active" if view_mode == m else ""}" href="/jadwal?member={quote(m)}">{esc(m)} ({count_m})</a>'

    member_legend = "".join(
        f'<span class="badge {member_color_cls[m]}">{esc(m)}</span>'
        for m in members
    )

    day_headers = "".join(f"<th>{esc(d)}</th>" for d in DAYS)
    tt_rows = ""
    for hour in TIMETABLE_HOURS:
        time_label = f"{hour:02d}.00–{hour + 1:02d}.00"
        row_cells = ""
        for day in DAYS:
            cell = sched["grid"][day][hour]
            if view_mode == "ALL":
                if cell["is_all_free"]:
                    row_cells += f"""
                    <td class="tt-cell tt-cell-allfree">
                      <div class="tt-allfree-box">
                        <span class="tt-free-badge">{ICON_SPARK} All Free</span>
                      </div>
                    </td>
                    """
                else:
                    ccls = "tt-cell-best" if cell["is_best"] else ("tt-cell-fullbusy" if cell["free_count"] == 0 else "tt-cell-partial")
                    events = "".join(
                        f"""
                        <div class="tt-event {member_color_cls.get(b['member'], 'mc-0')}">
                          <div class="tt-event-head">
                            <span>{esc(b['member'])}</span>
                            <span>{int(b['start_hour']):02d}&ndash;{int(b['end_hour']):02d}</span>
                          </div>
                          <div class="tt-event-title">{esc(b['title'])}</div>
                        </div>
                        """
                        for b in cell["blocks"]
                    )
                    free_tip = ", ".join(cell["free_members"]) or "Penuh"
                    foot_tag = (
                        f'<span class="tt-free-badge">{cell["free_count"]}/{total_m} Free</span>'
                        if cell["is_best"]
                        else f'<span>{cell["free_count"]}/{total_m} free</span>'
                    )
                    row_cells += f"""
                    <td class="tt-cell {ccls}" title="Free: {esc(free_tip)}">
                      <div class="tt-events">{events}</div>
                      <div class="tt-status-row">{foot_tag}</div>
                    </td>
                    """
            else:
                m_blocks = [b for b in cell["blocks"] if b["member"] == view_mode]
                if m_blocks:
                    events = "".join(
                        f"""
                        <div class="tt-event {member_color_cls.get(view_mode, 'mc-0')}">
                          <div class="tt-event-head"><span>{esc(view_mode)}</span><span>{int(b['start_hour']):02d}&ndash;{int(b['end_hour']):02d}</span></div>
                          <div class="tt-event-title">{esc(b['title'])}</div>
                        </div>
                        """
                        for b in m_blocks
                    )
                    row_cells += f"""
                    <td class="tt-cell tt-cell-partial">
                      <div class="tt-events">{events}</div>
                      <form method="POST" action="/jadwal/toggle" style="margin:0;">
                        <input type="hidden" name="member" value="{esc(view_mode)}">
                        <input type="hidden" name="day" value="{esc(day)}">
                        <input type="hidden" name="hour" value="{hour}">
                        <button type="submit" class="tt-toggle-btn is-busy">Kosongkan</button>
                      </form>
                    </td>
                    """
                else:
                    ccls = "tt-cell-allfree" if cell["is_all_free"] else "tt-cell-personal-free"
                    hint = '<span class="tt-free-badge">Tim All Free</span>' if cell["is_all_free"] else '<span style="font-size:10.5px; font-weight:700;">Free</span>'
                    row_cells += f"""
                    <td class="tt-cell {ccls}">
                      <div class="tt-allfree-box" style="min-height:24px;">{hint}</div>
                      <form method="POST" action="/jadwal/toggle" style="margin:0;">
                        <input type="hidden" name="member" value="{esc(view_mode)}">
                        <input type="hidden" name="day" value="{esc(day)}">
                        <input type="hidden" name="hour" value="{hour}">
                        <button type="submit" class="tt-toggle-btn">+ Sibuk</button>
                      </form>
                    </td>
                    """
        tt_rows += f'<tr><td class="time-col">{time_label}</td>{row_cells}</tr>'

    win_items = "".join(
        f"""
        <div class="compact-row">
          <div><strong>{esc(w['day'])}</strong> &middot; {w['start_hour']:02d}.00&ndash;{w['end_hour']:02d}.00</div>
          <div style="display:flex; gap:6px; align-items:center;">
            <span class="badge {'badge-warning' if w['is_all_free'] else 'badge-info'}">{'All Free' if w['is_all_free'] else f'{w["free_count"]}/{total_m} Free'}</span>
            <span class="badge badge-paper">{w['duration']}j</span>
          </div>
        </div>
        """
        for w in sched["windows"][:6]
    ) or '<div class="empty-state">Belum ada slot kosong.</div>'

    shown_blocks = [b for b in sched["blocks"] if b["member"] == view_mode] if view_mode != "ALL" else sched["blocks"]
    block_items = "".join(
        f"""
        <div class="compact-row">
          <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
            <span class="badge {member_color_cls.get(b['member'], 'mc-0')}">{esc(b['member'])}</span>
            <strong>{esc(b['day'])}</strong>
            <span>{int(b['start_hour']):02d}.00&ndash;{int(b['end_hour']):02d}.00</span>
            <span style="color:var(--ink-muted);">{esc(b['title'])}</span>
          </div>
          <form method="POST" action="/jadwal/delete" style="margin:0;">
            <input type="hidden" name="block_id" value="{esc(b['id'])}">
            <input type="hidden" name="view" value="{esc(view_mode)}">
            <button type="submit" class="btn-icon" title="Hapus">{ICON_TRASH}</button>
          </form>
        </div>
        """
        for b in shown_blocks[:10]
    ) or '<div class="empty-state">Belum ada blok sibuk.</div>'

    more_note = (
        f'<div style="text-align:center; font-size:11.5px; color:var(--ink-muted); margin-top:8px;">+{len(shown_blocks) - 10} blok lainnya tampil di timetable.</div>'
        if len(shown_blocks) > 10
        else ""
    )

    content = render_template(
        "jadwal.html",
        best_html=best_html,
        icon_cal=ICON_CAL,
        icon_spark=ICON_SPARK,
        add_block_form=add_block_form,
        member_legend=member_legend,
        mode_pills=mode_pills,
        day_headers=day_headers,
        tt_rows=tt_rows,
        win_items=win_items,
        shown_blocks_count=len(shown_blocks),
        block_items=block_items,
        more_note=more_note,
    )
    return render_layout("jadwal", "Banding Jadwal", content, flash, data=data)


def render_review_page(
    data: dict[str, Any],
    flash: tuple[str, str] | None = None,
) -> str:
    members = [m["name"] for m in data.get("members", [])]
    reviews = data.get("reviews", [])
    recap = compute_peer_review_summary(data)
    member_color = {name: f"mc-{idx % 6}" for idx, name in enumerate(members)}

    profile_cards = ""
    for r in recap:
        av_cls = member_color.get(r["name"], "mc-0")
        final_val = r["final_score"]
        score_display = f"{final_val:.0f}" if final_val is not None else "—"
        bar_w = min(100.0, final_val) if final_val is not None else 0.0
        bar_fill = (
            "fill-sage"
            if (final_val or 0) >= 85
            else ("fill-sky" if (final_val or 0) >= 70 else "fill-bay")
        )
        ontime_pill = (
            f"{r['ontime_score_100']:.0f}% ({r['on_time_done']}/{r['evaluated_tasks']})"
            if r["ontime_score_100"] is not None
            else "—"
        )
        peer_pill = f"{r['peer_score_100']:.0f}" if r["peer_score_100"] is not None else "—"

        def star_val(v: float | None) -> str:
            return f"★ {v:.1f}" if v is not None else "—"

        profile_cards += f"""
        <article class="profile-card">
          <div class="profile-head">
            <div style="display:flex; align-items:center; gap:12px;">
              <div class="avatar avatar-lg {av_cls}">{esc(member_initials(r['name']))}</div>
              <div>
                <div style="font-size:17px; font-weight:800;">{esc(r['name'])}</div>
                <span class="badge {r['grade_class']}" style="margin-top:4px;">{esc(r['grade'])}</span>
              </div>
            </div>
            <div style="text-align:right;">
              <div class="profile-score-big">{score_display}</div>
              <div style="font-size:10.5px; font-weight:800; color:var(--ink-muted); text-transform:uppercase;">Skor / 100</div>
            </div>
          </div>

          <div class="progress-track" style="height:11px;">
            <div class="progress-fill {bar_fill}" style="width:{bar_w:.1f}%"></div>
          </div>

          <div style="display:flex; flex-wrap:wrap; gap:7px;">
            <span class="badge badge-success">{ICON_CLOCK} Tepat Waktu: {ontime_pill}</span>
            <span class="badge badge-info">{ICON_STAR} Peer: {peer_pill}</span>
          </div>

          <div class="aspect-pills">
            <div class="aspect-box">
              <div class="aspect-label">Kontribusi</div>
              <div class="aspect-val">{star_val(r['avg_contribution'])}</div>
            </div>
            <div class="aspect-box">
              <div class="aspect-label">Komunikasi</div>
              <div class="aspect-val">{star_val(r['avg_communication'])}</div>
            </div>
            <div class="aspect-box">
              <div class="aspect-label">Ketepatan</div>
              <div class="aspect-val">{star_val(r['avg_punctuality'])}</div>
            </div>
          </div>
        </article>
        """

    profiles_html = (
        f'<div class="grid-cards" style="margin-bottom:26px;">{profile_cards}</div>'
        if recap
        else '<div class="card"><div class="empty-state">Tambahkan anggota di <a href="/tim"><strong>Tim</strong></a> terlebih dahulu.</div></div>'
    )

    def star_widget(field_name: str, label: str, default_val: int = 4) -> str:
        inputs = ""
        for val in (5, 4, 3, 2, 1):
            checked = "checked" if val == default_val else ""
            fid = f"{field_name}_{val}"
            inputs += f'<input type="radio" id="{fid}" name="{field_name}" value="{val}" {checked}><label for="{fid}" title="{val} bintang">&#9733;</label>'
        return f"""
        <div class="star-field">
          <span class="star-field-label">{esc(label)}</span>
          <div class="star-group">{inputs}</div>
        </div>
        """

    if len(members) >= 2:
        m_opts = "".join(f'<option value="{esc(m)}">{esc(m)}</option>' for m in members)
        r_opts = "".join(
            f'<option value="{esc(m)}" {"selected" if idx == 1 else ""}>{esc(m)}</option>'
            for idx, m in enumerate(members)
        )
        review_form_html = f"""
        <form method="POST" action="/review/add" style="display:flex; flex-direction:column; gap:12px;">
          <div class="form-row">
            <div>
              <label for="reviewer">Penilai</label>
              <select id="reviewer" name="reviewer" required>{m_opts}</select>
            </div>
            <div>
              <label for="reviewee">Dinilai</label>
              <select id="reviewee" name="reviewee" required>{r_opts}</select>
            </div>
          </div>
          {star_widget("contribution", "Kontribusi", 4)}
          {star_widget("communication", "Komunikasi", 4)}
          {star_widget("punctuality", "Ketepatan Waktu", 4)}
          <div>
            <label for="note">Catatan Singkat</label>
            <input type="text" id="note" name="note" placeholder="Opsional — misal: responsif &amp; tepat waktu">
          </div>
          <button type="submit" class="btn">Kirim Penilaian</button>
        </form>
        """
    else:
        review_form_html = '<div class="empty-state">Butuh minimal 2 anggota untuk Peer Review.</div>'

    feed_html = ""
    for r in reversed(reviews):
        avg_r = (
            float(r.get("contribution", 0))
            + float(r.get("communication", 0))
            + float(r.get("punctuality", 0))
        ) / 3.0
        feed_html += f"""
        <div class="review-item">
          <div>
            <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap; margin-bottom:5px;">
              <strong>{esc(r.get('reviewer'))}</strong>
              <span>&rarr;</span>
              <span class="badge {member_color.get(r.get('reviewee', ''), 'mc-0')}">{esc(r.get('reviewee'))}</span>
              <span class="badge badge-warning">&#9733; {avg_r:.1f}/5</span>
            </div>
            <div style="font-size:13px; color:var(--ink-muted); font-weight:600;">{esc(r.get('note') or '—')}</div>
          </div>
          <form method="POST" action="/review/delete" style="margin:0;">
            <input type="hidden" name="review_id" value="{esc(r['id'])}">
            <button type="submit" class="btn-icon" title="Hapus review">{ICON_TRASH}</button>
          </form>
        </div>
        """

    content = render_template(
        "review.html",
        profiles_html=profiles_html,
        icon_star=ICON_STAR,
        review_form_html=review_form_html,
        review_count=len(reviews),
        feed_box=feed_html or '<div class="empty-state">Belum ada review masuk.</div>',
    )
    return render_layout("review", "Peer Review", content, flash, data=data)

def render_activity_log_page(data, flash=None):
    activities = data.get("activity_log", [])
    
    rows = ""
    for item in activities:
        rows += f"""
        <div class="card" style="margin-bottom:12px;">
            <div style="display:flex;justify-content:space-between;gap:12px;">
                <strong>{esc(item.get("action", "Activity"))}</strong>
                <small>{esc(item.get("created_at", ""))}</small>
            </div>
            <p>{esc(item.get("description", ""))}</p>
            <small>Oleh: {esc(item.get("actor", "System"))}</small>
        </div>
        """
    if not rows:
        rows = '<div class="card">Belum ada aktivitas tercatat.</div>'
    return render_layout(
        "activity",
        "Activity Log",
        f"""
        <section class="hero">
            <div>
                <h1>Activity Log</h1>
                <p>Riwayat aktivitas pengerjaan project.</p>
            </div>
        </section>
        {rows}
        """,
        flash,
        data=data,
    )