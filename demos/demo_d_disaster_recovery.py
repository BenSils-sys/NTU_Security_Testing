
import sqlite3
import shutil
import time
from pathlib import Path
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request

demo_d = Blueprint("demo_d", __name__)

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATABASE_FOLDER = PROJECT_FOLDER / "database"
BACKUP_FOLDER = PROJECT_FOLDER / "backups"

DATABASE_FILE = DATABASE_FOLDER / "ntu_dummy.db"
BACKUP_FILE = BACKUP_FOLDER / "ntu_dummy_backup.db"

DATABASE_FOLDER.mkdir(exist_ok=True)
BACKUP_FOLDER.mkdir(exist_ok=True)

# Proposed NTU recovery objectives
RTO_TARGET = 2 * 60 * 60       # 2 hours
RPO_TARGET = 4 * 60 * 60       # 4 hours

recovery_history = []
backup_created_at = None
data_loss_at = None


def initialize_database():
    connection = sqlite3.connect(DATABASE_FILE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            course TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def get_students():
    initialize_database()

    connection = sqlite3.connect(DATABASE_FILE)
    connection.row_factory = sqlite3.Row

    students = connection.execute(
        "SELECT * FROM students ORDER BY id"
    ).fetchall()

    connection.close()

    return students


def get_backup_students():
    connection = sqlite3.connect(BACKUP_FILE)
    connection.row_factory = sqlite3.Row

    students = connection.execute(
        "SELECT * FROM students ORDER BY id"
    ).fetchall()

    connection.close()

    return students


@demo_d.route("/disaster-recovery")
def disaster_recovery_dashboard():
    students = get_students()

    return render_template(
        "demo_d.html",
        students=students,
        backup_exists=BACKUP_FILE.exists(),
        recovery_history=recovery_history,
        message=request.args.get("message"),
        rto_target=RTO_TARGET,
        rpo_target=RPO_TARGET
    )


@demo_d.route("/disaster-recovery/add", methods=["POST"])
def add_student():
    student_name = request.form.get("student_name", "").strip()
    course = request.form.get("course", "").strip()

    if not student_name or not course:
        return redirect(url_for(
            "demo_d.disaster_recovery_dashboard",
            message="Please enter both student name and course."
        ))

    initialize_database()

    connection = sqlite3.connect(DATABASE_FILE)

    connection.execute(
        "INSERT INTO students (student_name, course) VALUES (?, ?)",
        (student_name, course)
    )

    connection.commit()
    connection.close()

    return redirect(url_for(
        "demo_d.disaster_recovery_dashboard",
        message="Dummy student record added successfully."
    ))


@demo_d.route("/disaster-recovery/backup", methods=["POST"])
def create_backup():
    global backup_created_at, data_loss_at

    initialize_database()

    shutil.copy2(DATABASE_FILE, BACKUP_FILE)

    backup_created_at = datetime.now()
    data_loss_at = None

    return redirect(url_for(
        "demo_d.disaster_recovery_dashboard",
        message="Database backup created successfully."
    ))


@demo_d.route("/disaster-recovery/simulate-loss", methods=["POST"])
def simulate_data_loss():
    global data_loss_at

    if not DATABASE_FILE.exists():
        return redirect(url_for(
            "demo_d.disaster_recovery_dashboard",
            message="Database file does not exist."
        ))

    connection = sqlite3.connect(DATABASE_FILE)

    connection.execute("DELETE FROM students")

    connection.commit()
    connection.close()

    data_loss_at = datetime.now()

    return redirect(url_for(
        "demo_d.disaster_recovery_dashboard",
        message="Data loss simulation completed. Student records have been deleted."
    ))


@demo_d.route("/disaster-recovery/restore", methods=["POST"])
def restore_backup():
    if not BACKUP_FILE.exists():
        return redirect(url_for(
            "demo_d.disaster_recovery_dashboard",
            message="No backup found. Create a backup first."
        ))

    backup_students = get_backup_students()

    start_time = time.perf_counter()

    shutil.copy2(BACKUP_FILE, DATABASE_FILE)

    recovery_time = time.perf_counter() - start_time

    restored_students = get_students()

    integrity_verified = [
        dict(student) for student in backup_students
    ] == [
        dict(student) for student in restored_students
    ]

    # Evaluate RTO using the measured database file-copy duration
    rto_met = recovery_time <= RTO_TARGET

    # Calculate the time between the latest backup and simulated data loss
    if data_loss_at is not None:
        if backup_created_at is not None:
            backup_time = backup_created_at
        else:
            backup_time = datetime.fromtimestamp(
                BACKUP_FILE.stat().st_mtime
            )

        rpo_elapsed = max(
            0,
            (data_loss_at - backup_time).total_seconds()
        )

        rpo_met = rpo_elapsed <= RPO_TARGET
        rpo_status = "Met" if rpo_met else "Exceeded"
    else:
        rpo_elapsed = None
        rpo_status = "Not Measured"

    recovery_history.append({
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "recovery_time": round(recovery_time, 4),
        "restored_records": len(restored_students),
        "integrity": "Verified" if integrity_verified else "Failed",
        "rto_status": "Met" if rto_met else "Exceeded",
        "rpo_elapsed": (
            round(rpo_elapsed, 2)
            if rpo_elapsed is not None else None
        ),
        "rpo_status": rpo_status
    })

    message = (
        "Database restoration completed successfully. "
        "Data integrity verified."
        if integrity_verified
        else "Database restored, but data integrity verification failed."
    )

    return redirect(url_for(
        "demo_d.disaster_recovery_dashboard",
        message=message
    ))


initialize_database()
