"""Penyimpanan data persisten berbasis file JSON untuk aplikasi ANTI MATIL."""

from __future__ import annotations

import json
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data.json"

DIFFICULTY_WEIGHTS: dict[str, float] = {
    "Easy": 1.0,
    "Medium": 1.5,
    "Hard": 2.0,
}

STATUS_OPTIONS: list[str] = ["To Do", "In Progress", "Done"]

DAYS: list[str] = [
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
]

# Sumbu waktu per jam: 07.00–18.00 (11 slot: 07.00-08.00 s.d. 17.00-18.00)
TIMETABLE_HOURS: list[int] = list(range(7, 18))

TIME_SLOTS: list[str] = [
    f"{h:02d}.00–{h + 1:02d}.00" for h in TIMETABLE_HOURS
]


def new_id(prefix: str = "id") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def make_slot_key(day: str, slot: str) -> str:
    return f"{day}|{slot}"


def build_demo_busy_blocks() -> list[dict[str, Any]]:
    """Contoh jadwal kuliah / kegiatan sibuk mingguan tiap anggota."""
    return [
        # Senin
        {"id": "b_1", "member": "Andi", "day": "Senin", "start_hour": 8, "end_hour": 10, "title": "Kuliah DDP"},
        {"id": "b_2", "member": "Budi", "day": "Senin", "start_hour": 8, "end_hour": 10, "title": "Kuliah DDP"},
        {"id": "b_3", "member": "Citra", "day": "Senin", "start_hour": 9, "end_hour": 11, "title": "Kalkulus 1"},
        {"id": "b_4", "member": "Dina", "day": "Senin", "start_hour": 10, "end_hour": 12, "title": "Pengantar TI"},
        {"id": "b_5", "member": "Andi", "day": "Senin", "start_hour": 13, "end_hour": 15, "title": "Lab Pemrograman"},
        {"id": "b_6", "member": "Citra", "day": "Senin", "start_hour": 14, "end_hour": 16, "title": "Rapat UKM"},
        # Selasa
        {"id": "b_7", "member": "Budi", "day": "Selasa", "start_hour": 8, "end_hour": 10, "title": "Matematika Diskrit"},
        {"id": "b_8", "member": "Dina", "day": "Selasa", "start_hour": 8, "end_hour": 10, "title": "Matematika Diskrit"},
        {"id": "b_9", "member": "Andi", "day": "Selasa", "start_hour": 10, "end_hour": 12, "title": "PSD"},
        {"id": "b_10", "member": "Citra", "day": "Selasa", "start_hour": 10, "end_hour": 12, "title": "PSD"},
        {"id": "b_11", "member": "Budi", "day": "Selasa", "start_hour": 13, "end_hour": 15, "title": "Asistensi"},
        # Rabu (jam 13.00-16.00 kosong semua!)
        {"id": "b_12", "member": "Andi", "day": "Rabu", "start_hour": 8, "end_hour": 10, "title": "Kalkulus 1"},
        {"id": "b_13", "member": "Citra", "day": "Rabu", "start_hour": 8, "end_hour": 10, "title": "Bahasa Inggris"},
        {"id": "b_14", "member": "Budi", "day": "Rabu", "start_hour": 10, "end_hour": 12, "title": "Kuliah DDP"},
        {"id": "b_15", "member": "Dina", "day": "Rabu", "start_hour": 10, "end_hour": 12, "title": "Kuliah DDP"},
        {"id": "b_16", "member": "Dina", "day": "Rabu", "start_hour": 16, "end_hour": 18, "title": "Latihan Padus"},
        # Kamis
        {"id": "b_17", "member": "Andi", "day": "Kamis", "start_hour": 9, "end_hour": 11, "title": "Matematika Diskrit"},
        {"id": "b_18", "member": "Budi", "day": "Kamis", "start_hour": 10, "end_hour": 12, "title": "Pengantar TI"},
        {"id": "b_19", "member": "Citra", "day": "Kamis", "start_hour": 13, "end_hour": 15, "title": "Lab Desain UI"},
        {"id": "b_20", "member": "Dina", "day": "Kamis", "start_hour": 13, "end_hour": 15, "title": "Lab Pemrograman"},
        # Jumat (jam 14.00-16.00 kosong semua!)
        {"id": "b_21", "member": "Andi", "day": "Jumat", "start_hour": 8, "end_hour": 10, "title": "MPKT"},
        {"id": "b_22", "member": "Budi", "day": "Jumat", "start_hour": 8, "end_hour": 10, "title": "MPKT"},
        {"id": "b_23", "member": "Citra", "day": "Jumat", "start_hour": 9, "end_hour": 11, "title": "MPKT"},
        {"id": "b_24", "member": "Dina", "day": "Jumat", "start_hour": 10, "end_hour": 12, "title": "MPKT"},
        {"id": "b_25", "member": "Andi", "day": "Jumat", "start_hour": 16, "end_hour": 18, "title": "Organisasi"},
        # Sabtu (pagi 09.00-12.00 kosong semua!)
        {"id": "b_26", "member": "Budi", "day": "Sabtu", "start_hour": 13, "end_hour": 15, "title": "Les Bahasa"},
        {"id": "b_27", "member": "Citra", "day": "Sabtu", "start_hour": 15, "end_hour": 17, "title": "Acara Keluarga"},
    ]


def build_demo_data() -> dict[str, Any]:
    """Membuat data contoh yang realistis untuk demo awal."""
    today = date.today()
    d = lambda offset: (today + timedelta(days=offset)).isoformat()

    return {
        "members": [
            {"id": "m_andi", "name": "Andi", "weekly_capacity": 12.0},
            {"id": "m_budi", "name": "Budi", "weekly_capacity": 12.0},
            {"id": "m_citra", "name": "Citra", "weekly_capacity": 10.0},
            {"id": "m_dina", "name": "Dina", "weekly_capacity": 10.0},
        ],
        "tasks": [
            {
                "id": "t_1",
                "title": "Riset Kebutuhan & Arsitektur Sistem",
                "pic": "Andi",
                "hours": 3.0,
                "difficulty": "Medium",
                "deadline": d(-2),
                "status": "Done",
                "completed_at": d(-3),
            },
            {
                "id": "t_2",
                "title": "Implementasi Backend & API Utama",
                "pic": "Andi",
                "hours": 5.0,
                "difficulty": "Hard",
                "deadline": d(3),
                "status": "In Progress",
                "completed_at": None,
            },
            {
                "id": "t_3",
                "title": "Integrasi Database & Testing Modul",
                "pic": "Andi",
                "hours": 3.0,
                "difficulty": "Medium",
                "deadline": d(4),
                "status": "To Do",
                "completed_at": None,
            },
            {
                "id": "t_4",
                "title": "Menyusun Laporan Bab 1-2",
                "pic": "Budi",
                "hours": 3.0,
                "difficulty": "Easy",
                "deadline": d(-1),
                "status": "Done",
                "completed_at": d(0),  # Selesai terlambat 1 hari
            },
            {
                "id": "t_5",
                "title": "Desain Wireframe & Mockup UI",
                "pic": "Citra",
                "hours": 4.0,
                "difficulty": "Medium",
                "deadline": d(-1),
                "status": "Done",
                "completed_at": d(-2),
            },
            {
                "id": "t_6",
                "title": "Membuat Slide Presentasi Kelompok",
                "pic": "Citra",
                "hours": 2.5,
                "difficulty": "Easy",
                "deadline": d(5),
                "status": "In Progress",
                "completed_at": None,
            },
            {
                "id": "t_7",
                "title": "Rekam & Edit Video Demo Aplikasi",
                "pic": "Dina",
                "hours": 2.5,
                "difficulty": "Medium",
                "deadline": d(6),
                "status": "To Do",
                "completed_at": None,
            },
        ],
        "busy_blocks": build_demo_busy_blocks(),
        "reviews": [
            {
                "id": "r_1",
                "reviewer": "Budi",
                "reviewee": "Andi",
                "contribution": 5,
                "communication": 4,
                "punctuality": 5,
                "note": "Sangat inisiatif dan selalu membantu debug fitur.",
                "created_at": d(-1),
            },
            {
                "id": "r_2",
                "reviewer": "Citra",
                "reviewee": "Budi",
                "contribution": 3,
                "communication": 3,
                "punctuality": 3,
                "note": "Perlu lebih cepat memberi kabar progres di grup.",
                "created_at": d(-1),
            },
            {
                "id": "r_3",
                "reviewer": "Andi",
                "reviewee": "Citra",
                "contribution": 4,
                "communication": 5,
                "punctuality": 5,
                "note": "Mockup rapi dan selalu selesai sebelum deadline.",
                "created_at": d(-1),
            },
            {
                "id": "r_4",
                "reviewer": "Citra",
                "reviewee": "Dina",
                "contribution": 4,
                "communication": 4,
                "punctuality": 4,
                "note": "Responsif saat diskusi jadwal dan pembagian tugas.",
                "created_at": d(0),
            },
        ],
    }


def build_empty_data() -> dict[str, Any]:
    return {
        "members": [],
        "tasks": [],
        "busy_blocks": [],
        "reviews": [],
    }


def load_data(path: Path = DATA_FILE) -> dict[str, Any]:
    """Membaca data dari file JSON. Jika belum ada, buat dengan data demo."""
    if not path.exists():
        data = build_demo_data()
        save_data(data, path)
        return data

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        data = build_demo_data()
        save_data(data, path)
        return data

    # Pastikan struktur kunci dasar selalu lengkap
    members = raw.get("members", [])
    busy_blocks = raw.get("busy_blocks")
    if busy_blocks is None:
        # Migrasi mulus dari format data.json lama
        member_names = {m.get("name") for m in members}
        if {"Andi", "Budi", "Citra", "Dina"}.issubset(member_names):
            busy_blocks = build_demo_busy_blocks()
        else:
            busy_blocks = []

    data = {
        "members": members,
        "tasks": raw.get("tasks", []),
        "busy_blocks": busy_blocks,
        "reviews": raw.get("reviews", []),
        "activity_log": raw.get("activity_log", []),
    }
    return data


def save_data(data: dict[str, Any], path: Path = DATA_FILE) -> None:
    """Menyimpan data ke file JSON secara atomik."""
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    tmp_path.replace(path)

from datetime import datetime

def add_activity(data, action, description, actor="System"):
    """Menyimpan satu aktivitas ke riwayat project."""
    data.setdefault("activity_log", [])
    
    data["activity_log"].insert(0, {
        "id": new_id("activity"),
        "actor": actor,
        "action": action,
        "description": description,
        "created_at": datetime.now().strftime("%d-%m-%Y %H:%M")

    })

    # Batasi agar data tidak terus membesar
    data["activity_log"] = data["activity_log"][:200]