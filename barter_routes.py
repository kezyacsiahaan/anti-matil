from flask import Blueprint, render_template, request, redirect, url_for, flash
from barter_logic import (
    get_normalized_tasks,
    get_normalized_members,
    get_all_barters,
    create_barter_request,
    respond_barter,
)

barter_bp = Blueprint("barter", __name__, url_prefix="/barter")

@barter_bp.route("/", methods=["GET"])
def index():
    tasks = get_normalized_tasks()
    members = get_normalized_members()
    barters = get_all_barters()
    return render_template(
        "barter.html",
        tasks=tasks,
        members=members,
        barters=barters,
    )

@barter_bp.route("/create", methods=["POST"])
def create():
    sender = request.form.get("sender", "").strip()
    receiver = request.form.get("receiver", "").strip()
    offered_task_id = request.form.get("offered_task_id", "").strip()
    requested_task_id = request.form.get("requested_task_id", "").strip()
    reason = request.form.get("reason", "").strip()

    if not (sender and receiver and offered_task_id and requested_task_id):
        flash("Lengkapi semua kolom barter terlebih dahulu.", "error")
        return redirect(url_for("barter.index"))

    if offered_task_id == requested_task_id:
        flash("Tidak bisa menukar tugas yang sama.", "error")
        return redirect(url_for("barter.index"))

    create_barter_request(sender, receiver, offered_task_id, requested_task_id, reason)
    flash("Penawaran barter tugas berhasil dikirim!", "success")
    return redirect(url_for("barter.index"))

@barter_bp.route("/respond/<barter_id>/<action>", methods=["POST"])
def respond(barter_id, action):
    if action in ("accept", "reject"):
        ok = respond_barter(barter_id, action)
        if ok:
            msg = "Barter diterima! Kepemilikan tugas otomatis ditukar." if action == "accept" else "Penawaran barter ditolak."
            flash(msg, "success")
    return redirect(url_for("barter.index"))