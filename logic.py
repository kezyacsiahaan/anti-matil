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

        total_hours = round(sum(float(t.get("hours", 0.0)) for t in m_tasks), 2)
        total_score = round(sum(calc_task_score(t) for t in m_tasks), 2)
        done_count = sum(1 for t in m_tasks if t.get("status") == "Done")
        active_count = len(m_tasks) - done_count

        capacity_pct = round((total_score / capacity) * 100.0, 1)
        hours_capacity_pct = round((total_hours / capacity) * 100.0, 1)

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

    for m in member_stats:
        is_over_capacity = m["capacity_pct"] > 100.0
        is_over_avg = avg_score > 0 and m["total_score"] > avg_score * 1.25
        is_under_avg = avg_score > 0 and m["total_score"] < avg_score * 0.75

        if is_over_capacity or is_over_avg:
            m["status"] = "Overload"
            m["status_class"] = "badge-danger"
            reasons = []
            if is_over_capacity:
                reasons.append(f"kapasitas {m['capacity_pct']:.0f}% (>100%)")
            if is_over_avg:
                reasons.append("skor >125% rata-rata tim")
            m["status_reason"] = " & ".join(reasons)
        elif is_under_avg or (m["total_score"] == 0 and len(tasks) > 0):
            m["status"] = "Underload"
            m["status_class"] = "badge-warning"
            m["status_reason"] = "skor di bawah 75% rata-rata tim"
        else:
            m["status"] = "Seimbang"
            m["status_class"] = "badge-success"
            m["status_reason"] = "dalam ambang batas normal"

    total_tasks = len(tasks)
    todo_count = sum(1 for t in tasks if t.get("status") == "To Do")
    in_progress_count = sum(1 for t in tasks if t.get("status") == "In Progress")
    done_count = sum(1 for t in tasks if t.get("status") == "Done")
    progress_pct = round((done_count / total_tasks) * 100.0, 1) if total_tasks else 0.0
    total_hours_all = round(sum(float(t.get("hours", 0.0)) for t in tasks), 2)
    total_score_all = round(sum(calc_task_score(t) for t in tasks), 2)
    overload_count = sum(1 for m in member_stats if m["status"] == "Overload")

    max_chart_value = max(
        [m["total_score"] for m in member_stats]
        + [m["total_hours"] for m in member_stats]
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
            "avg_score": avg_score,
            "avg_hours": avg_hours,
            "overload_count": overload_count,
            "max_chart_value": max_chart_value,
        },
    }


def suggest_redistribution(data: dict[str, Any]) -> dict[str, Any] | None:
    """
    Menghasilkan rekomendasi pemindahan 1 tugas aktif (To Do / In Progress)
    dari anggota yang overload / beban tertinggi ke anggota dengan skor terendah.
    """
    analysis = compute_member_workloads(data)
    members = analysis["members"]
    tasks = data.get("tasks", [])

    if len(members) < 2 or not tasks:
        return None

    overloaded = [m for m in members if m["status"] == "Overload"]
    if not overloaded:
        return None

    # Urutkan anggota overload berdasarkan persentase kapasitas lalu total skor tertinggi
    overloaded.sort(key=lambda m: (m["capacity_pct"], m["total_score"]), reverse=True)
    # Penerima terbaik: skor terendah (tie-break persentase kapasitas terendah)
    candidates_to = sorted(members, key=lambda m: (m["total_score"], m["capacity_pct"]))

    for donor in overloaded:
        recipient = next((m for m in candidates_to if m["name"] != donor["name"]), None)
        if not recipient:
            continue

        movable_tasks = [
            t
            for t in tasks
            if t.get("pic") == donor["name"] and t.get("status") != "Done"
        ]
        if not movable_tasks:
            continue

        # Pilih tugas yang paling efektif menurunkan ketimpangan tanpa membuat penerima terlalu melonjak
        target_gap = (donor["total_score"] - recipient["total_score"]) / 2.0
        best_task = min(
            movable_tasks,
            key=lambda t: (
                abs(calc_task_score(t) - target_gap),
                calc_task_score(t),
            ),
        )
        score = calc_task_score(best_task)
        new_donor_score = round(donor["total_score"] - score, 2)
        new_recipient_score = round(recipient["total_score"] + score, 2)

        # Pastikan pemindahan benar-benar mengurangi selisih beban
        old_gap = abs(donor["total_score"] - recipient["total_score"])
        new_gap = abs(new_donor_score - new_recipient_score)
        if new_gap >= old_gap and donor["capacity_pct"] <= 100.0:
            continue

        return {
            "task_id": best_task["id"],
            "task_title": best_task["title"],
            "task_score": score,
            "task_hours": float(best_task["hours"]),
            "task_difficulty": best_task["difficulty"],
            "from_member": donor["name"],
            "to_member": recipient["name"],
            "from_before": donor["total_score"],
            "from_after": new_donor_score,
            "from_cap_before": donor["capacity_pct"],
            "from_cap_after": round((new_donor_score / donor["weekly_capacity"]) * 100.0, 1),
            "to_before": recipient["total_score"],
            "to_after": new_recipient_score,
            "to_cap_before": recipient["capacity_pct"],
            "to_cap_after": round((new_recipient_score / recipient["weekly_capacity"]) * 100.0, 1),
            "reason": donor["status_reason"],
        }

    return None


def suggest_any_balance_move(data: dict[str, Any]) -> dict[str, Any] | None:
    """
    Digunakan oleh aksi Auto-Balance di Tracker:
    Pertama pakai rekomendasi overload; jika tidak ada overload ekstrem,
    tetap cek apakah memindahkan tugas aktif dari skor tertinggi ke terendah
    membuat distribusi lebih merata.
    """
    rec = suggest_redistribution(data)
    if rec:
        return rec

    analysis = compute_member_workloads(data)
    members = analysis["members"]
    tasks = data.get("tasks", [])
    if len(members) < 2 or not tasks:
        return None

    sorted_members = sorted(members, key=lambda m: (m["total_score"], m["capacity_pct"]))
    recipient = sorted_members[0]
    donor = sorted_members[-1]

    if donor["name"] == recipient["name"]:
        return None

    old_gap = donor["total_score"] - recipient["total_score"]
    if old_gap <= 1.0:
        return None

    movable_tasks = [
        t for t in tasks if t.get("pic") == donor["name"] and t.get("status") != "Done"
    ]
    if not movable_tasks:
        return None

    best_task = None
    best_new_gap = old_gap
    for t in movable_tasks:
        score = calc_task_score(t)
        new_gap = abs((donor["total_score"] - score) - (recipient["total_score"] + score))
        if new_gap < best_new_gap:
            best_new_gap = new_gap
            best_task = t

    if not best_task:
        return None

    score = calc_task_score(best_task)
    new_donor_score = round(donor["total_score"] - score, 2)
    new_recipient_score = round(recipient["total_score"] + score, 2)

    return {
        "task_id": best_task["id"],
        "task_title": best_task["title"],
        "task_score": score,
        "task_hours": float(best_task["hours"]),
        "task_difficulty": best_task["difficulty"],
        "from_member": donor["name"],
        "to_member": recipient["name"],
        "from_before": donor["total_score"],
        "from_after": new_donor_score,
        "from_cap_before": donor["capacity_pct"],
        "from_cap_after": round((new_donor_score / donor["weekly_capacity"]) * 100.0, 1),
        "to_before": recipient["total_score"],
        "to_after": new_recipient_score,
        "to_cap_before": recipient["capacity_pct"],
        "to_cap_after": round((new_recipient_score / recipient["weekly_capacity"]) * 100.0, 1),
        "reason": "menurunkan selisih skor beban antara anggota tertinggi dan terendah",
    }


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

    total_ratio = sum(workload_ratios)
    squared_sum = sum(
        ratio ** 2 for ratio in workload_ratios
    )

    if squared_sum == 0:
        return None

    fairness_index = (
        total_ratio ** 2
        / (len(workload_ratios) * squared_sum)
    ) * 100

    return round(fairness_index, 2)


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
