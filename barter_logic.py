import json
import os
import uuid
from datetime import datetime

DATA_FILE = "data.json"

def _load_data():
    # Coba gunakan storage.py bawaan jika tersedia agar sinkron 100%
    try:
        import storage
        if hasattr(storage, "load_data"):
            return storage.load_data()
        if hasattr(storage, "read_data"):
            return storage.read_data()
    except Exception:
        pass

    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_data(data):
    try:
        import storage
        if hasattr(storage, "save_data"):
            storage.save_data(data)
            return
        if hasattr(storage, "write_data"):
            storage.write_data(data)
            return
    except Exception:
        pass

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def _detect_tasks_list(data):
    for key in ["tasks", "tugas", "task_list", "items"]:
        if isinstance(data.get(key), list):
            return key, data[key]
    data["tasks"] = []
    return "tasks", data["tasks"]

def _detect_members_list(data):
    for key in ["members", "anggota", "tim", "team", "users"]:
        if isinstance(data.get(key), list):
            return data[key]
    return []

def get_normalized_tasks():
    data = _load_data()
    _, raw_tasks = _detect_tasks_list(data)
    normalized = []
    for idx, t in enumerate(raw_tasks):
        if not isinstance(t, dict):
            continue
        t_id = str(t.get("id", t.get("task_id", idx)))
        title = t.get("title") or t.get("nama") or t.get("name") or t.get("deskripsi") or f"Tugas #{idx+1}"
        owner = (
            t.get("assignee")
            or t.get("owner")
            or t.get("pic")
            or t.get("pj")
            or t.get("member")
            or t.get("anggota")
            or "Belum ditentukan"
        )
        weight = t.get("weight") or t.get("bobot") or t.get("points") or 1
        status = t.get("status", "todo")
        normalized.append({
            "id": t_id,
            "title": title,
            "owner": owner,
            "weight": weight,
            "status": status
        })
    return normalized

def get_normalized_members():
    data = _load_data()
    raw_members = _detect_members_list(data)
    names = []
    for m in raw_members:
        if isinstance(m, str):
            names.append(m)
        elif isinstance(m, dict):
            name = m.get("name") or m.get("nama") or m.get("username") or m.get("id")
            if name:
                names.append(str(name))
    # Tambahkan juga pemilik tugas yang mungkin belum masuk list members
    for t in get_normalized_tasks():
        if t["owner"] != "Belum ditentukan" and t["owner"] not in names:
            names.append(t["owner"])
    return names

def get_all_barters():
    data = _load_data()
    barters = data.get("barter_requests", [])
    tasks_map = {t["id"]: t for t in get_normalized_tasks()}
    enriched = []
    for b in reversed(barters):
        item = dict(b)
        offered = tasks_map.get(str(b.get("offered_task_id")))
        requested = tasks_map.get(str(b.get("requested_task_id")))
        item["offered_title"] = offered["title"] if offered else f"Tugas #{b.get('offered_task_id')}"
        item["requested_title"] = requested["title"] if requested else f"Tugas #{b.get('requested_task_id')}"
        item["offered_weight"] = offered["weight"] if offered else "-"
        item["requested_weight"] = requested["weight"] if requested else "-"
        enriched.append(item)
    return enriched

def create_barter_request(sender, receiver, offered_task_id, requested_task_id, reason=""):
    data = _load_data()
    barters = data.setdefault("barter_requests", [])
    new_req = {
        "id": str(uuid.uuid4())[:8],
        "sender": sender.strip(),
        "receiver": receiver.strip(),
        "offered_task_id": str(offered_task_id),
        "requested_task_id": str(requested_task_id),
        "reason": reason.strip(),
        "status": "pending",
        "created_at": datetime.now().strftime("%d %b %Y, %H:%M")
    }
    barters.append(new_req)
    _save_data(data)
    return new_req

def respond_barter(barter_id, action):
    data = _load_data()
    barters = data.get("barter_requests", [])
    _, raw_tasks = _detect_tasks_list(data)

    target = next((b for b in barters if b.get("id") == barter_id), None)
    if not target or target.get("status") != "pending":
        return False

    if action == "reject":
        target["status"] = "rejected"
        _save_data(data)
        return True

    if action == "accept":
        owner_keys = ["assignee", "owner", "pic", "pj", "member", "anggota"]
        for idx, task in enumerate(raw_tasks):
            if not isinstance(task, dict):
                continue
            t_id = str(task.get("id", task.get("task_id", idx)))
            active_key = next((k for k in owner_keys if k in task), "assignee")

            if t_id == str(target["offered_task_id"]):
                task[active_key] = target["receiver"]
            elif t_id == str(target["requested_task_id"]):
                task[active_key] = target["sender"]

        target["status"] = "accepted"
        target["resolved_at"] = datetime.now().strftime("%d %b %Y, %H:%M")
        _save_data(data)
        return True

    return False