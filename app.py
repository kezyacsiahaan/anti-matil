"""Server web ringan ANTI MATIL menggunakan Python standard library (http.server)."""

from __future__ import annotations

import json
import mimetypes
import os
import threading
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlencode, urlsplit, urlunsplit
from views import render_activity_log_page

from logic import calc_task_score, execute_auto_balance, toggle_member_hour
from storage import (
    DAYS,
    DIFFICULTY_WEIGHTS,
    STATUS_OPTIONS,
    TIMETABLE_HOURS,
    build_demo_data,
    build_empty_data,
    load_data,
    new_id,
    save_data,
    add_activity, 
)
from views import (
    render_dashboard_page,
    render_review_page,
    render_schedule_page,
    render_team_page,
    render_tracker_page,
)

DATA_LOCK = threading.Lock()
MIN_HOUR = TIMETABLE_HOURS[0]
MAX_END_HOUR = TIMETABLE_HOURS[-1] + 1
STATIC_DIR = Path(__file__).resolve().parent / "static"


def safe_redirect_target(raw_next: str | None, fallback: str = "/") -> str:
    if not raw_next:
        return fallback
    cleaned = raw_next.strip()
    if cleaned.startswith("/") and not cleaned.startswith("//"):
        return cleaned
    return fallback


def append_flash(url: str, message: str, kind: str = "success") -> str:
    parts = urlsplit(url)
    query = parse_qs(parts.query, keep_blank_values=False)
    query["msg"] = [message]
    query["kind"] = [kind]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment))


def parse_float(value: str | None, default: float, min_val: float, max_val: float) -> float:
    try:
        num = float((value or "").replace(",", "."))
    except ValueError:
        return default
    return max(min_val, min(max_val, round(num, 2)))


def parse_int(value: str | None, default: int, min_val: int, max_val: int) -> int:
    try:
        num = int(value or "")
    except ValueError:
        return default
    return max(min_val, min(max_val, num))


class AntiMatilHandler(BaseHTTPRequestHandler):
    server_version = "AntiMatilHTTP/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[ANTI MATIL] {self.address_string()} - {format % args}")

    def _send_html(self, html_body: str, status: int = HTTPStatus.OK) -> None:
        encoded = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _redirect(self, location: str, message: str | None = None, kind: str = "success") -> None:
        target = append_flash(location, message, kind) if message else location
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", target)
        self.end_headers()

    def _read_form(self) -> dict[str, list[str]]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(length, 1_000_000)).decode("utf-8", errors="replace")
        return parse_qs(raw, keep_blank_values=True)

    @staticmethod
    def _first(form: dict[str, list[str]], key: str, default: str = "") -> str:
        values = form.get(key)
        return values[0].strip() if values else default

    def _send_static(self, rel_path: str) -> None:
        decoded_rel = unquote(rel_path)
        candidate = (STATIC_DIR / decoded_rel).resolve()
        try:
            candidate.relative_to(STATIC_DIR.resolve())
        except ValueError:
            self._send_html("<h1>403 - Forbidden</h1>", status=HTTPStatus.FORBIDDEN)
            return

        if not candidate.is_file():
            self._send_html("<h1>404 - Asset tidak ditemukan</h1>", status=HTTPStatus.NOT_FOUND)
            return

        content_type, _ = mimetypes.guess_type(str(candidate))
        if not content_type:
            content_type = "application/octet-stream"
        if content_type.startswith("text/"):
            content_type += "; charset=utf-8"

        raw = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        msg = query.get("msg", [""])[0]
        kind = query.get("kind", ["info"])[0]
        flash = (kind, msg) if msg else None

        if path.startswith("/static/"):
            self._send_static(path[len("/static/"):])
            return
        elif path == "/activity":
            self._send_html(render_activity_log_page(data, flash=flash))

        with DATA_LOCK:
            data = load_data()

        if path == "/":
            self._send_html(render_dashboard_page(data, flash=flash))
        elif path == "/tim":
            self._send_html(render_team_page(data, flash=flash))
        elif path == "/tracker":
            status_filter = query.get("status", ["ALL"])[0]
            pic_filter = query.get("pic", ["ALL"])[0]
            self._send_html(
                render_tracker_page(
                    data,
                    status_filter=status_filter,
                    pic_filter=pic_filter,
                    flash=flash,
                )
            )
        elif path == "/jadwal":
            member = query.get("member", [None])[0]
            self._send_html(render_schedule_page(data, selected_member=member, flash=flash))
        elif path == "/review":
            self._send_html(render_review_page(data, flash=flash))
        elif path == "/api/data":
            self._send_json(data)
        else:
            self._send_html(
                "<h1>404 - Halaman tidak ditemukan</h1><p><a href='/'>Kembali ke Dashboard</a></p>",
                status=HTTPStatus.NOT_FOUND,
            )

    def do_POST(self) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        form = self._read_form()

        with DATA_LOCK:
            data = load_data()

            # --- MANAJEMEN ANGGOTA ---
            if path == "/members/add":
                name = self._first(form, "name")
                capacity = parse_float(self._first(form, "weekly_capacity"), 10.0, 1.0, 80.0)
                next_url = safe_redirect_target(self._first(form, "next"), "/tim")
                if not name:
                    self._redirect(next_url, "Nama anggota tidak boleh kosong.", "danger")
                    return
                if any(m["name"].lower() == name.lower() for m in data["members"]):
                    self._redirect(next_url, f"Anggota '{name}' sudah terdaftar.", "warning")
                    return
                data["members"].append(
                    {"id": new_id("m"), "name": name, "weekly_capacity": capacity}
                )
                save_data(data)
                self._redirect(next_url, f"Anggota '{name}' (kapasitas {capacity} jam/mg) ditambahkan.")
                return

            if path == "/members/update":
                member_id = self._first(form, "member_id")
                capacity = parse_float(self._first(form, "weekly_capacity"), 10.0, 1.0, 80.0)
                next_url = safe_redirect_target(self._first(form, "next"), "/tim")
                updated_name = None
                for m in data["members"]:
                    if m["id"] == member_id:
                        m["weekly_capacity"] = capacity
                        updated_name = m["name"]
                        break
                if updated_name:
                    save_data(data)
                    self._redirect(next_url, f"Kapasitas {updated_name} diperbarui menjadi {capacity} jam/mg.")
                else:
                    self._redirect(next_url, "Anggota tidak ditemukan.", "danger")
                return

            if path == "/members/delete":
                member_id = self._first(form, "member_id")
                next_url = safe_redirect_target(self._first(form, "next"), "/tim")
                target = next((m for m in data["members"] if m["id"] == member_id), None)
                if not target:
                    self._redirect(next_url, "Anggota tidak ditemukan.", "danger")
                    return
                name = target["name"]
                data["members"] = [m for m in data["members"] if m["id"] != member_id]
                data["tasks"] = [t for t in data["tasks"] if t.get("pic") != name]
                data["busy_blocks"] = [
                    b for b in data.get("busy_blocks", []) if b.get("member") != name
                ]
                data["reviews"] = [
                    r for r in data["reviews"]
                    if r.get("reviewer") != name and r.get("reviewee") != name
                ]
                save_data(data)
                self._redirect(next_url, f"Anggota '{name}' dan data terkait berhasil dihapus.", "warning")
                return

            # --- TRACKER TUGAS ---
            if path == "/tasks/add":
                title = self._first(form, "title")
                pic = self._first(form, "pic")
                hours = parse_float(self._first(form, "hours"), 2.0, 0.5, 100.0)
                difficulty = self._first(form, "difficulty", "Easy")
                deadline = self._first(form, "deadline", date.today().isoformat())

                member_names = {m["name"] for m in data["members"]}
                if not title:
                    self._redirect("/tracker", "Nama tugas tidak boleh kosong.", "danger")
                    return
                if pic not in member_names:
                    self._redirect("/tracker", "Pilih PIC anggota yang valid.", "danger")
                    return
                if difficulty not in DIFFICULTY_WEIGHTS:
                    difficulty = "Easy"

                task = {
                    "id": new_id("t"),
                    "title": title,
                    "pic": pic,
                    "hours": hours,
                    "difficulty": difficulty,
                    "deadline": deadline,
                    "status": "To Do",
                    "completed_at": None,
                }
                data["tasks"].append(task)
                add_activity(
                    data,
                    "Task Added",
                    f"Tugas '{title}' diberikan kepada {pic}."
                    )
                save_data(data)
                score = calc_task_score(task)
                self._redirect(
                    "/tracker",
                    f"Tugas '{title}' ditambahkan ke {pic} (Skor Beban: {score}).",
                )
                return

            if path == "/tasks/status":
                task_id = self._first(form, "task_id")
                new_status = self._first(form, "status")
                next_url = safe_redirect_target(self._first(form, "next"), "/tracker")
                if new_status not in STATUS_OPTIONS:
                    self._redirect(next_url, "Status tugas tidak valid.", "danger")
                    return
                for t in data["tasks"]:
                    if t["id"] == task_id:
                        t["status"] = new_status
                        t["completed_at"] = date.today().isoformat() if new_status == "Done" else None
                        add_activity(
                            data,
                            "Status Updated",
                            f"Status tugas '{t['title']}' diubah menjadi {new_status}."
                        )
                        save_data(data)
                        self._redirect(next_url, f"Status '{t['title']}' diubah menjadi {new_status}.")
                        return
                self._redirect(next_url, "Tugas tidak ditemukan.", "danger")
                return

            if path == "/tasks/reassign":
                task_id = self._first(form, "task_id")
                new_pic = self._first(form, "new_pic")
                next_url = safe_redirect_target(self._first(form, "next"), "/tracker")
                member_names = {m["name"] for m in data["members"]}
                if new_pic not in member_names:
                    self._redirect(next_url, "PIC tujuan tidak valid.", "danger")
                    return
                for t in data["tasks"]:
                    if t["id"] == task_id:
                        old_pic = t["pic"]
                        t["pic"] = new_pic
                        add_activity(
                            data,
                            "Task Reassigned",
                            f"Tugas '{t['title']}' dipindahkan dari {old_pic} ke {new_pic}."
                        )
                        save_data(data)
                        self._redirect(
                            next_url,
                            f"Tugas '{t['title']}' dipindahkan dari {old_pic} ke {new_pic}.",
                        )
                        return
                self._redirect(next_url, "Tugas tidak ditemukan.", "danger")
                return

            if path == "/tasks/autobalance":
                mode = self._first(form, "mode", "single")
                max_moves = 5 if mode == "full" else 1
                moves = execute_auto_balance(data, max_moves=max_moves)
                if moves:
                    save_data(data)
                    summary_moves = "; ".join(
                        f"'{m['task_title']}' ({m['from_member']} → {m['to_member']})"
                        for m in moves
                    )
                    self._redirect(
                        "/tracker",
                        f"Auto-Balance memindahkan {len(moves)} tugas: {summary_moves}.",
                    )
                else:
                    self._redirect(
                        "/tracker",
                        "Tidak ada pemindahan tugas yang dapat memperkecil selisih beban saat ini.",
                        "info",
                    )
                return

            if path == "/tasks/delete":
                task_id = self._first(form, "task_id")
                next_url = safe_redirect_target(self._first(form, "next"), "/tracker")
                before = len(data["tasks"])
                data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
                if len(data["tasks"]) < before:
                    save_data(data)
                    self._redirect(next_url, "Tugas berhasil dihapus.", "warning")
                else:
                    self._redirect(next_url, "Tugas tidak ditemukan.", "danger")
                return

            # --- BANDING JADWAL (TIMETABLE PER JAM) ---
            if path == "/jadwal/add":
                member = self._first(form, "member")
                day = self._first(form, "day")
                title = self._first(form, "title")
                view = self._first(form, "view", "ALL")
                start_hour = parse_int(self._first(form, "start_hour"), 8, MIN_HOUR, MAX_END_HOUR - 1)
                end_hour = parse_int(self._first(form, "end_hour"), 10, MIN_HOUR + 1, MAX_END_HOUR)

                target = f"/jadwal?{urlencode({'member': view})}" if view != "ALL" else "/jadwal"
                member_names = {m["name"] for m in data["members"]}
                if member not in member_names:
                    self._redirect(target, "Anggota tidak ditemukan.", "danger")
                    return
                if day not in DAYS:
                    self._redirect(target, "Hari tidak valid.", "danger")
                    return
                if not title:
                    self._redirect(target, "Nama kegiatan tidak boleh kosong.", "danger")
                    return
                if end_hour <= start_hour:
                    self._redirect(
                        target,
                        "Jam selesai harus lebih besar dari jam mulai.",
                        "warning",
                    )
                    return

                data.setdefault("busy_blocks", []).append(
                    {
                        "id": new_id("b"),
                        "member": member,
                        "day": day,
                        "start_hour": start_hour,
                        "end_hour": end_hour,
                        "title": title,
                    }
                )
                save_data(data)
                self._redirect(
                    target,
                    f"Jadwal sibuk {member} ({day} {start_hour:02d}.00–{end_hour:02d}.00: {title}) ditambahkan.",
                )
                return

            if path == "/jadwal/toggle":
                member = self._first(form, "member")
                day = self._first(form, "day")
                hour = parse_int(self._first(form, "hour"), 8, MIN_HOUR, MAX_END_HOUR - 1)
                member_names = {m["name"] for m in data["members"]}
                if member not in member_names or day not in DAYS:
                    self._redirect("/jadwal", "Data jadwal tidak valid.", "danger")
                    return
                result = toggle_member_hour(data, member, day, hour)
                save_data(data)
                target = f"/jadwal?{urlencode({'member': member})}"
                if result == "free":
                    self._redirect(
                        target,
                        f"Slot {day} {hour:02d}.00–{hour + 1:02d}.00 milik {member} ditandai Kosong (Free).",
                    )
                else:
                    self._redirect(
                        target,
                        f"Slot {day} {hour:02d}.00–{hour + 1:02d}.00 milik {member} ditandai Sibuk.",
                        "info",
                    )
                return

            if path == "/jadwal/delete":
                block_id = self._first(form, "block_id")
                view = self._first(form, "view", "ALL")
                target = f"/jadwal?{urlencode({'member': view})}" if view != "ALL" else "/jadwal"
                before = len(data.get("busy_blocks", []))
                data["busy_blocks"] = [
                    b for b in data.get("busy_blocks", []) if b.get("id") != block_id
                ]
                if len(data["busy_blocks"]) < before:
                    save_data(data)
                    self._redirect(target, "Blok jadwal sibuk berhasil dihapus.", "warning")
                else:
                    self._redirect(target, "Blok jadwal tidak ditemukan.", "danger")
                return

            # --- PEER REVIEW ---
            if path == "/review/add":
                reviewer = self._first(form, "reviewer")
                reviewee = self._first(form, "reviewee")
                contribution = parse_int(self._first(form, "contribution"), 4, 1, 5)
                communication = parse_int(self._first(form, "communication"), 4, 1, 5)
                punctuality = parse_int(self._first(form, "punctuality"), 4, 1, 5)
                note = self._first(form, "note")

                member_names = {m["name"] for m in data["members"]}
                if reviewer not in member_names or reviewee not in member_names:
                    self._redirect("/review", "Pilih penilai dan anggota yang dinilai secara valid.", "danger")
                    return
                if reviewer == reviewee:
                    self._redirect("/review", "Penilai tidak boleh menilai dirinya sendiri.", "warning")
                    return

                data["reviews"].append(
                    {
                        "id": new_id("r"),
                        "reviewer": reviewer,
                        "reviewee": reviewee,
                        "contribution": contribution,
                        "communication": communication,
                        "punctuality": punctuality,
                        "note": note or "-",
                        "created_at": date.today().isoformat(),
                    }
                )
                save_data(data)
                self._redirect("/review", f"Peer review dari {reviewer} untuk {reviewee} tersimpan.")
                return

            if path == "/review/delete":
                review_id = self._first(form, "review_id")
                before = len(data["reviews"])
                data["reviews"] = [r for r in data["reviews"] if r["id"] != review_id]
                if len(data["reviews"]) < before:
                    save_data(data)
                    self._redirect("/review", "Review berhasil dihapus.", "warning")
                else:
                    self._redirect("/review", "Review tidak ditemukan.", "danger")
                return

            # --- DEMO & RESET ---
            if path == "/demo/load":
                next_url = safe_redirect_target(self._first(form, "next"), "/")
                save_data(build_demo_data())
                self._redirect(next_url, "Data contoh (demo) berhasil dimuat ulang.")
                return

            if path == "/demo/reset":
                next_url = safe_redirect_target(self._first(form, "next"), "/")
                save_data(build_empty_data())
                self._redirect(next_url, "Seluruh data proyek telah direset.", "warning")
                return

        self._send_html("<h1>404 - Endpoint tidak ditemukan</h1>", status=HTTPStatus.NOT_FOUND)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    load_data()  # Pastikan data.json tersedia saat startup
    httpd = None
    chosen_port = port
    for candidate in range(port, port + 20):
        try:
            httpd = ReusableThreadingHTTPServer((host, candidate), AntiMatilHandler)
            chosen_port = candidate
            break
        except OSError as exc:
            if exc.errno != 48:
                raise

    if httpd is None:
        raise OSError(f"Semua port {port}-{port + 19} sedang dipakai.")

    if chosen_port != port:
        print(f"[INFO] Port {port} sedang dipakai proses lain, otomatis pindah ke port {chosen_port}.")
    print(f"ANTI MATIL berjalan di http://{host}:{chosen_port}")
    print("Tekan Ctrl+C untuk menghentikan server.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    run_server(host=host, port=port)

