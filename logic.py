"""Logika perhitungan beban kerja, redistribusi, jadwal, dan peer review ANTI MATIL."""

from __future__ import annotations

from datetime import date
from typing import Any

from storage import DAYS, DIFFICULTY_WEIGHTS, TIMETABLE_HOURS, new_id


def get_difficulty_weight(difficulty: str) -> float:
    return DIFFICULTY_WEIGHTS.get(difficulty, 1.0)


def calc_task_score(task: dict[str, Any]) -> float:
    hours = float(task.get("hours", 0.0))
    weight = get_difficulty_weight(str(task.get("difficulty", "Easy")))
    return round(hours * weight, 2)


def is_task_on_time(task: dict[str, Any]) -> bool | None:
    """
    Mengembalikan:
    - True jika tugas berstatus Done dan selesai pada/sebelum deadline.
    - False jika tugas Done terlambat, atau belum Done tetapi sudah melewati deadline.
    - None jika tugas belum Done dan deadline belum lewat (masih berjalan).
    """
    deadline_str = task.get("deadline") or ""
    status = task.get("status", "To Do")
    completed_str = task.get("completed_at")

    if not deadline_str:
        return True if status == "Done" else None

    try:
        deadline_date = date.fromisoformat(deadline_str)
    except ValueError:
        return True if status == "Done" else None

    if status == "Done":
        if completed_str:
            try:
                completed_date = date.fromisoformat(completed_str)
                return completed_date <= deadline_date
            except ValueError:
                return True
        return True

    # Belum Done: cek apakah sudah lewat deadline
    if date.today() > deadline_date:
        return False
    return None


def compute_member_workloads(data: dict[str, Any]) -> dict[str, Any]:
    """Menghitung metrik beban kerja, kapasitas, dan status setiap anggota."""
    members = data.get("members", [])
    tasks = data.get("tasks", [])

    member_stats: list[dict[str, Any]] = []
    for member in members:
        name = member["name"]
        capacity = max(float(member.get("weekly_capacity", 10.0)), 0.5)
        m_tasks = [t for t in tasks if t.get("pic") == name]

        active = [t for t in m_tasks if t.get("status") != "Done"]
        completed = [t for t in m_tasks if t.get("status") == "Done"]
        active_hours = round(sum(float(t.get("hours", 0)) for t in active), 2)
        active_score = round(sum(calc_task_score(t) for t in active), 2)
        completed_hours = round(sum(float(t.get("hours", 0)) for t in completed), 2)
        completed_score = round(sum(calc_task_score(t) for t in completed), 2)
        total_hours = round(sum(float(t.get("hours", 0.0)) for t in m_tasks), 2)
        total_score = round(sum(calc_task_score(t) for t in m_tasks), 2)
        done_count = sum(1 for t in m_tasks if t.get("status") == "Done")
        active_count = len(m_tasks) - done_count

        capacity_pct = round(active_hours / capacity * 100, 1)
        hours_capacity_pct = capacity_pct

        member_stats.append(
            {
                "id": member["id"],
                "name": name,
                "weekly_capacity": capacity,
                "task_count": len(m_tasks),
                "done_count": done_count,
                "active_count": active_count,
                "total_hours": total_hours,
                "total_score": total_score,
                "active_hours": active_hours,
                "active_score": active_score,
                "completed_hours": completed_hours,
                "completed_score": completed_score,
                "workload_ratio": active_score / capacity,
                "remaining_capacity": round(max(0, capacity - active_hours), 2),
                "excess_hours": round(max(0, active_hours - capacity), 2),
                "capacity_pct": capacity_pct,
                "hours_capacity_pct": hours_capacity_pct,
            }
        )

    avg_score = (
        round(sum(m["total_score"] for m in member_stats) / len(member_stats), 2)
        if member_stats
        else 0.0
    )
    avg_hours = (
        round(sum(m["total_hours"] for m in member_stats) / len(member_stats), 2)
        if member_stats
        else 0.0
    )

    avg_ratio = sum(m["workload_ratio"] for m in member_stats) / len(member_stats) if member_stats else 0
    for m in member_stats:
        is_over_capacity = m["active_hours"] > m["weekly_capacity"]
        is_over_avg = avg_ratio > 0 and m["workload_ratio"] > avg_ratio * 1.25
        is_under_avg = avg_ratio > 0 and m["workload_ratio"] < avg_ratio * 0.75
        m["is_over_capacity"] = is_over_capacity
        m["is_over_relative_workload"] = is_over_avg
        if is_over_capacity or is_over_avg:
            m["status"] = "Overload"
            m["status_class"] = "badge-danger"
            reasons = []
            if is_over_capacity:
                reasons.append(f"kapasitas waktu {m['capacity_pct']:.0f}% (>100%)")
            if is_over_avg:
                reasons.append("beban relatif >125% rata-rata tim")
            m["status_reason"] = " & ".join(reasons)
        elif is_under_avg:
            m["status"] = "Underload"
            m["status_class"] = "badge-warning"
            m["status_reason"] = "beban relatif di bawah 75% rata-rata tim"
        else:
            m["status"] = "Seimbang"
            m["status_class"] = "badge-success"
            m["status_reason"] = "beban aktif dalam ambang batas normal"

    total_tasks = len(tasks)
    todo_count = sum(1 for t in tasks if t.get("status") == "To Do")
    in_progress_count = sum(1 for t in tasks if t.get("status") == "In Progress")
    done_count = sum(1 for t in tasks if t.get("status") == "Done")
    progress_pct = round((done_count / total_tasks) * 100.0, 1) if total_tasks else 0.0
    total_hours_all = round(sum(float(t.get("hours", 0.0)) for t in tasks), 2)
    total_score_all = round(sum(calc_task_score(t) for t in tasks), 2)
    overload_count = sum(1 for m in member_stats if m["status"] == "Overload")

    max_chart_value = max(
        [m["active_score"] for m in member_stats]
        + [m["active_hours"] for m in member_stats]
        + [m["weekly_capacity"] for m in member_stats]
        + [1.0]
    )

    return {
        "members": member_stats,
        "summary": {
            "total_tasks": total_tasks,
            "todo_count": todo_count,
            "in_progress_count": in_progress_count,
            "done_count": done_count,
            "progress_pct": progress_pct,
            "total_hours": total_hours_all,
            "total_score": total_score_all,
            "active_hours": round(sum(m["active_hours"] for m in member_stats), 2),
            "active_score": round(sum(m["active_score"] for m in member_stats), 2),
            "fairness_index": calculate_fairness_index(data),
            "avg_score": avg_score,
            "avg_hours": avg_hours,
            "overload_count": overload_count,
            "max_chart_value": max_chart_value,
        },
    }


def suggest_redistribution(data: dict[str, Any]) -> dict[str, Any] | None:
    """Evaluasi semua pasangan tugas/penerima; pilih peningkatan yang aman.

    Prioritas: kurangi jam melebihi kapasitas, lalu maksimalkan fairness.
    Hanya tugas To Do dipindah otomatis agar pekerjaan berjalan tidak terganggu.
    """
    members = compute_member_workloads(data)["members"]
    if len(members) < 2:
        return None
    by_name = {m["name"]: m for m in members}
    ratios = {m["name"]: m["workload_ratio"] for m in members}
    before = _jain_index(list(ratios.values()))
    if before is None:
        return None
    best = None
    best_key = (0.0, 0.0)
    for task in data.get("tasks", []):
        donor = by_name.get(task.get("pic"))
        if not donor or task.get("status") != "To Do":
            continue
        hours = float(task.get("hours", 0))
        score = calc_task_score(task)
        if hours <= 0 or score <= 0:
            continue
        for recipient in members:
            if recipient["name"] == donor["name"]:
                continue
            new_to_hours = recipient["active_hours"] + hours
            if new_to_hours > recipient["weekly_capacity"] + 1e-9:
                continue
            new_from_hours = donor["active_hours"] - hours
            relief = donor["excess_hours"] - max(0, new_from_hours - donor["weekly_capacity"])
            trial = ratios.copy()
            trial[donor["name"]] = (donor["active_score"] - score) / donor["weekly_capacity"]
            trial[recipient["name"]] = (recipient["active_score"] + score) / recipient["weekly_capacity"]
            after = _jain_index(list(trial.values()))
            if after is None:
                continue
            gain = after - before
            # Jangan menurunkan fairness; izinkan fairness tetap jika overload turun.
            if gain < -1e-9:
                continue
            key = (round(relief, 8), round(gain, 8))
            if key <= best_key:
                continue
            best_key = key
            best = {
                "task_id": task["id"], "task_title": task["title"],
                "task_score": score, "task_hours": hours,
                "task_difficulty": task.get("difficulty", "Easy"),
                "from_member": donor["name"], "to_member": recipient["name"],
                "from_before": donor["active_score"],
                "from_after": round(donor["active_score"] - score, 2),
                "to_before": recipient["active_score"],
                "to_after": round(recipient["active_score"] + score, 2),
                "from_cap_before": donor["capacity_pct"],
                "from_cap_after": round(new_from_hours / donor["weekly_capacity"] * 100, 1),
                "to_cap_before": recipient["capacity_pct"],
                "to_cap_after": round(new_to_hours / recipient["weekly_capacity"] * 100, 1),
                "fairness_before": round(before, 2), "fairness_after": round(after, 2),
                "reason": "Redistribusi aman: kapasitas penerima cukup dan fairness tidak turun.",
            }
    return best


def suggest_any_balance_move(data: dict[str, Any]) -> dict[str, Any] | None:
    """Gunakan optimasi yang sama pada Dashboard dan Tracker."""
    return suggest_redistribution(data)


def choose_best_pic(data: dict[str, Any], hours: float, difficulty: str = "Medium") -> str | None:
    """
    Memilih PIC otomatis terbaik untuk tugas baru (durasi `hours`, kesulitan `difficulty`):
    1. Prioritaskan anggota yang masih muat kapasitasnya (`active_hours + hours <= weekly_capacity`).
    2. Maksimalkan Jain's Fairness Index setelah penambahan tugas.
    3. Tie-break: rasio beban terkecil, persentase kapasitas terkecil, skor aktif terkecil.
    """
    members = compute_member_workloads(data)["members"]
    if not members:
        return None
    if len(members) == 1:
        return members[0]["name"]

    score = round(float(hours) * get_difficulty_weight(difficulty), 2)
    ratios = {m["name"]: m["workload_ratio"] for m in members}

    best_name = members[0]["name"]
    best_key = None
    for m in members:
        new_hours = m["active_hours"] + float(hours)
        fits_capacity = 1 if new_hours <= m["weekly_capacity"] + 1e-9 else 0
        excess = max(0.0, new_hours - m["weekly_capacity"])
        new_ratio = (m["active_score"] + score) / m["weekly_capacity"]
        trial = ratios.copy()
        trial[m["name"]] = new_ratio
        fairness = _jain_index(list(trial.values())) or 0.0
        new_cap_pct = new_hours / m["weekly_capacity"]

        # Tuple lebih besar = lebih baik
        key = (
            fits_capacity,
            round(-excess, 6),
            round(fairness, 6),
            round(-new_ratio, 6),
            round(-new_cap_pct, 6),
            round(-m["active_score"], 6),
        )
        if best_key is None or key > best_key:
            best_key = key
            best_name = m["name"]
    return best_name


def execute_auto_balance(data: dict[str, Any], max_moves: int = 1) -> list[dict[str, Any]]:
    """Memindahkan hingga `max_moves` tugas aktif untuk menyeimbangkan beban tim."""
    moves: list[dict[str, Any]] = []
    for _ in range(max_moves):
        suggestion = suggest_any_balance_move(data)
        if not suggestion:
            break
        for task in data["tasks"]:
            if task["id"] == suggestion["task_id"]:
                task["pic"] = suggestion["to_member"]
                moves.append(suggestion)
                break
    return moves


def compute_schedule_analysis(data: dict[str, Any]) -> dict[str, Any]:
    """
    Menganalisis timetable mingguan (Senin–Sabtu, 07.00–18.00 per jam) berdasarkan
    blok jadwal sibuk setiap anggota, lalu menyorot slot kosong bersama (All Free)
    atau slot dengan jumlah anggota free terbanyak.
    """
    members = [m["name"] for m in data.get("members", [])]
    member_set = set(members)
    blocks = [
        b
        for b in data.get("busy_blocks", [])
        if b.get("member") in member_set and b.get("day") in DAYS
    ]
    total_members = len(members)

    grid: dict[str, dict[int, dict[str, Any]]] = {}
    max_free = 0

    for day in DAYS:
        grid[day] = {}
        day_blocks = [b for b in blocks if b["day"] == day]
        for hour in TIMETABLE_HOURS:
            active_blocks = [
                b
                for b in day_blocks
                if int(b["start_hour"]) <= hour < int(b["end_hour"])
            ]
            # Urutkan blok agar tampilan konsisten mengikuti urutan anggota
            active_blocks.sort(
                key=lambda b: (
                    members.index(b["member"]) if b["member"] in members else 999,
                    b.get("title", ""),
                )
            )
            busy_set = {b["member"] for b in active_blocks}
            free_members = [m for m in members if m not in busy_set]
            free_count = len(free_members)
            if free_count > max_free:
                max_free = free_count

            grid[day][hour] = {
                "day": day,
                "hour": hour,
                "blocks": active_blocks,
                "busy_members": [m for m in members if m in busy_set],
                "free_members": free_members,
                "free_count": free_count,
                "busy_count": len(busy_set),
                "total": total_members,
                "is_all_free": total_members > 0 and free_count == total_members,
                "is_best": False,  # diisi setelah max_free diketahui
            }

    # Tandai slot terbaik (All Free jika ada, atau slot dengan free_count tertinggi)
    for day in DAYS:
        for hour in TIMETABLE_HOURS:
            cell = grid[day][hour]
            cell["is_best"] = total_members > 0 and max_free > 0 and cell["free_count"] == max_free

    # Kelompokkan jam berurutan dengan himpunan anggota free yang sama menjadi jendela rapat
    windows: list[dict[str, Any]] = []
    if total_members > 0:
        for day in DAYS:
            current: dict[str, Any] | None = None
            for hour in TIMETABLE_HOURS:
                cell = grid[day][hour]
                free_tuple = tuple(cell["free_members"])
                if not free_tuple:
                    if current:
                        windows.append(current)
                        current = None
                    continue

                if (
                    current
                    and current["end_hour"] == hour
                    and current["free_tuple"] == free_tuple
                ):
                    current["end_hour"] = hour + 1
                    current["duration"] += 1
                else:
                    if current:
                        windows.append(current)
                    current = {
                        "day": day,
                        "start_hour": hour,
                        "end_hour": hour + 1,
                        "duration": 1,
                        "free_members": list(free_tuple),
                        "free_tuple": free_tuple,
                        "free_count": len(free_tuple),
                        "total": total_members,
                        "pct": round((len(free_tuple) / total_members) * 100.0, 1),
                        "is_all_free": len(free_tuple) == total_members,
                    }
            if current:
                windows.append(current)

    windows.sort(
        key=lambda w: (
            -w["free_count"],
            -w["duration"],
            DAYS.index(w["day"]),
            w["start_hour"],
        )
    )

    best_windows = [w for w in windows if w["free_count"] == max_free and max_free > 0]

    # Urutkan semua busy blocks untuk tabel daftar jadwal sibuk
    sorted_blocks = sorted(
        blocks,
        key=lambda b: (
            DAYS.index(b["day"]),
            int(b["start_hour"]),
            int(b["end_hour"]),
            members.index(b["member"]) if b["member"] in members else 999,
        ),
    )

    return {
        "days": DAYS,
        "hours": TIMETABLE_HOURS,
        "members": members,
        "total_members": total_members,
        "grid": grid,
        "max_free": max_free,
        "has_all_free": total_members > 0 and max_free == total_members,
        "best_windows": best_windows,
        "windows": windows,
        "blocks": sorted_blocks,
    }


def toggle_member_hour(
    data: dict[str, Any],
    member: str,
    day: str,
    hour: int,
    title: str = "Jadwal Sibuk",
) -> str:
    """
    Toggle cepat 1 slot jam (hour .. hour+1) milik anggota:
    - Jika sedang sibuk di jam tersebut -> hapus/pecah blok sehingga jam itu menjadi Kosong (Free).
    - Jika sedang kosong -> tambahkan blok 1 jam sibuk.
    Mengembalikan 'free' atau 'busy'.
    """
    blocks = data.setdefault("busy_blocks", [])
    overlapping = [
        b
        for b in blocks
        if b.get("member") == member
        and b.get("day") == day
        and int(b["start_hour"]) <= hour < int(b["end_hour"])
    ]

    if overlapping:
        new_blocks: list[dict[str, Any]] = []
        for b in blocks:
            if b in overlapping:
                start_h = int(b["start_hour"])
                end_h = int(b["end_hour"])
                if start_h < hour:
                    new_blocks.append(
                        {
                            "id": new_id("b"),
                            "member": member,
                            "day": day,
                            "start_hour": start_h,
                            "end_hour": hour,
                            "title": b.get("title", "Sibuk"),
                        }
                    )
                if hour + 1 < end_h:
                    new_blocks.append(
                        {
                            "id": new_id("b"),
                            "member": member,
                            "day": day,
                            "start_hour": hour + 1,
                            "end_hour": end_h,
                            "title": b.get("title", "Sibuk"),
                        }
                    )
            else:
                new_blocks.append(b)
        data["busy_blocks"] = new_blocks
        return "free"

    blocks.append(
        {
            "id": new_id("b"),
            "member": member,
            "day": day,
            "start_hour": hour,
            "end_hour": hour + 1,
            "title": title.strip() or "Jadwal Sibuk",
        }
    )
    return "busy"


def compute_peer_review_summary(data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Menggabungkan skor Peer Review (kontribusi, komunikasi, ketepatan waktu)
    dengan skor penyelesaian tugas tepat waktu menjadi Rekap Kontribusi Akhir.

    Formula:
    - Skor Peer Review (0-100) = (rata-rata 3 aspek / 5) * 100
    - Skor Ketepatan Tugas (0-100) = (jumlah tugas Done tepat waktu / jumlah tugas yang dievaluasi) * 100
      (tugas yang dievaluasi = tugas Done + tugas belum Done yang sudah lewat deadline)
    - Skor Kontribusi Akhir (0-100):
      * Jika keduanya ada: 60% Peer Review + 40% Ketepatan Tugas
      * Jika hanya salah satu tersedia: 100% dari komponen yang tersedia
      * Jika belum ada keduanya: None
    """
    members = data.get("members", [])
    tasks = data.get("tasks", [])
    reviews = data.get("reviews", [])

    recap: list[dict[str, Any]] = []
    for member in members:
        name = member["name"]
        m_reviews = [r for r in reviews if r.get("reviewee") == name]
        review_count = len(m_reviews)

        if review_count > 0:
            avg_contrib = round(
                sum(float(r.get("contribution", 0)) for r in m_reviews) / review_count, 2
            )
            avg_comm = round(
                sum(float(r.get("communication", 0)) for r in m_reviews) / review_count, 2
            )
            avg_punct = round(
                sum(float(r.get("punctuality", 0)) for r in m_reviews) / review_count, 2
            )
            avg_peer_5 = round((avg_contrib + avg_comm + avg_punct) / 3.0, 2)
            peer_score_100 = round((avg_peer_5 / 5.0) * 100.0, 1)
        else:
            avg_contrib = avg_comm = avg_punct = avg_peer_5 = None
            peer_score_100 = None

        m_tasks = [t for t in tasks if t.get("pic") == name]
        
        
        on_time_done = 0
        late_or_overdue = 0
        done_total = 0

        for t in m_tasks:
            if t.get("status") == "Done":
                done_total += 1
            check = is_task_on_time(t)
            if check is True:
                on_time_done += 1
            elif check is False:
                late_or_overdue += 1

        evaluated_tasks = on_time_done + late_or_overdue
        if evaluated_tasks > 0:
            ontime_score_100 = round((on_time_done / evaluated_tasks) * 100.0, 1)
        else:
            ontime_score_100 = None

        if peer_score_100 is not None and ontime_score_100 is not None:
            final_score = round(peer_score_100 * 0.6 + ontime_score_100 * 0.4, 1)
        elif peer_score_100 is not None:
            final_score = peer_score_100
        elif ontime_score_100 is not None:
            final_score = ontime_score_100
        else:
            final_score = None

        if final_score is None:
            grade = "Belum Dinilai"
            grade_class = "badge-neutral"
        elif final_score >= 85:
            grade = "Sangat Baik"
            grade_class = "badge-success"
        elif final_score >= 70:
            grade = "Baik"
            grade_class = "badge-info"
        elif final_score >= 55:
            grade = "Cukup"
            grade_class = "badge-warning"
        else:
            grade = "Perlu Perhatian"
            grade_class = "badge-danger"

        recap.append(
            {
                "name": name,
                "review_count": review_count,
                "avg_contribution": avg_contrib,
                "avg_communication": avg_comm,
                "avg_punctuality": avg_punct,
                "avg_peer_5": avg_peer_5,
                "peer_score_100": peer_score_100,
                "total_tasks": len(m_tasks),
                "done_total": done_total,
                "on_time_done": on_time_done,
                "evaluated_tasks": evaluated_tasks,
                "ontime_score_100": ontime_score_100,
                "final_score": final_score,
                "grade": grade,
                "grade_class": grade_class,
            }
        )

    recap.sort(key=lambda r: (r["final_score"] is not None, r["final_score"] or 0.0), reverse=True)
    return recap

# ==========================================================
# TEAM FAIRNESS INDEX
# ==========================================================

def calculate_fairness_index(data: dict[str, Any]) -> float | None:
    """
    Mengukur pemerataan beban kerja aktif anggota kelompok
    menggunakan Jain's Fairness Index.
    """
    members = data.get("members", [])
    tasks = data.get("tasks", [])

    if not members:
        return None

    workload_ratios = []

    for member in members:
        capacity = max(
            float(member.get("weekly_capacity", 10.0)), 0.5
        )

        active_tasks = [
            task for task in tasks
            if task.get("pic") == member["name"]
            and task.get("status") != "Done"
        ]

        workload = sum(
            calc_task_score(task)
            for task in active_tasks
        )

        ratio = workload / capacity
        workload_ratios.append(ratio)

    result = _jain_index(workload_ratios)
    return round(result, 2) if result is not None else None


def _jain_index(ratios: list[float]) -> float | None:
    """Nilai tanpa pembulatan agar pemilihan kandidat tidak bias."""
    squared_sum = sum(ratio ** 2 for ratio in ratios)
    if not ratios or squared_sum == 0:
        return None
    return min(100.0, sum(ratios) ** 2 / (len(ratios) * squared_sum) * 100)


def get_fairness_status(score: float | None) -> str:
    """Mengategorikan hasil Team Fairness Index."""

    if score is None:
        return "No Active Workload"
    elif score >= 90:
        return "Well Balanced"
    elif score >= 70:
        return "Needs Improvement"
    else:
        return "High Imbalance"
