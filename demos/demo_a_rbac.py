
from flask import Blueprint, render_template, request, redirect, url_for, session
from datetime import datetime

demo_a = Blueprint("demo_a", __name__)

users = {
    "student1": {
        "password": "student123",
        "role": "Student"
    },
    "faculty1": {
        "password": "faculty123",
        "role": "Faculty"
    },
    "registrar1": {
        "password": "registrar123",
        "role": "Registrar/HR Staff"
    },
    "soc1": {
        "password": "soc123",
        "role": "SOC/System Analyst"
    }
}

permissions = {
    "Student": ["own_student_record"],
    "Faculty": ["student_records"],
    "Registrar/HR Staff": ["student_records", "hr_records"],
    "SOC/System Analyst": ["audit_logs"]
}

student_accounts = {
    "student1": "2026-001"
}

audit_logs = []

students = [
    {"id": "2026-001", "name": "Dion Serrano", "course": "BSIT", "year": "2"},
    {"id": "2026-002", "name": "Maria Reyes", "course": "BSCS", "year": "3"},
    {"id": "2026-003", "name": "John Cruz", "course": "BSIS", "year": "1"},
    {"id": "2026-004", "name": "Sarah Garcia", "course": "BSIT", "year": "4"},
]

employees = [
    {"id": "EMP-001", "name": "Daniel Garcia", "department": "Human Resources", "position": "HR Officer"},
    {"id": "EMP-002", "name": "Angela Flores", "department": "Accounting", "position": "Accountant"},
    {"id": "EMP-003", "name": "Mark Rivera", "department": "IT Department", "position": "IT Staff"},
    {"id": "EMP-004", "name": "Christine Lopez", "department": "Admissions", "position": "Staff"},
]


def record_event(user, role, event, details, outcome):
    audit_logs.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user,
        "role": role,
        "event": event,
        "details": details,
        "outcome": outcome
    })


@demo_a.route("/login", methods=["POST"])
def login():
    username = request.form["username"]
    password = request.form["password"]

    if username in users and users[username]["password"] == password:
        session["user"] = username
        session["role"] = users[username]["role"]

        record_event(
            username,
            session["role"],
            "Login",
            "User logged into the system.",
            "Success"
        )

        return redirect(url_for("home"))

    record_event(
        username,
        "Unknown",
        "Login",
        "Invalid username or password.",
        "Failed"
    )

    return "Invalid username or password. <a href='/'>Go back</a>"


@demo_a.route("/logout")
def logout():
    if "user" in session:
        record_event(
            session["user"],
            session["role"],
            "Logout",
            "User logged out of the system.",
            "Success"
        )

    session.clear()
    return redirect(url_for("home"))


@demo_a.route("/student-records")
def student_records():
    if "user" not in session:
        record_event(
            "Anonymous",
            "Unknown",
            "Student Records Access",
            "User attempted access without logging in.",
            "Denied"
        )
        return "Access denied: Please log in first.", 401

    role = session["role"]
    username = session["user"]

    if role == "Student":
        if "own_student_record" not in permissions.get(role, []):
            record_event(
                username,
                role,
                "Student Records Access",
                "Student attempted to access their own record without permission.",
                "Denied"
            )
            return "Access denied: You do not have permission to view your student record.", 403

        student_id = student_accounts.get(username)

        student = next(
            (record for record in students if record["id"] == student_id),
            None
        )

        if student is None:
            return "Student record not found.", 404

        record_event(
            username,
            role,
            "Student Records Access",
            "Student viewed their own student record.",
            "Success"
        )

        return render_template("student_records.html", students=[student])

    elif role in ["Faculty", "Registrar/HR Staff"]:
        if "student_records" not in permissions.get(role, []):
            record_event(
                username,
                role,
                "Student Records Access",
                "User attempted to access student records without permission.",
                "Denied"
            )
            return "Access denied: You do not have permission to view student records.", 403

        record_event(
            username,
            role,
            "Student Records Access",
            role + " viewed student records.",
            "Success"
        )

        return render_template("student_records.html", students=students)

    else:
        record_event(
            username,
            role,
            "Student Records Access",
            "User attempted to access student records without permission.",
            "Denied"
        )
        return "Access denied: You do not have permission to view student records.", 403


@demo_a.route("/hr-records")
def hr_records():
    if "user" not in session:
        record_event(
            "Anonymous",
            "Unknown",
            "HR Records Access",
            "User attempted access without logging in.",
            "Denied"
        )
        return "Access denied: Please log in first.", 401

    role = session["role"]

    if "hr_records" not in permissions.get(role, []):
        record_event(
            session["user"],
            role,
            "HR Records Access",
            "User attempted to access HR records without permission.",
            "Denied"
        )
        return "Access denied: You do not have permission to view HR records.", 403

    record_event(
        session["user"],
        role,
        "HR Records Access",
        "User accessed HR records.",
        "Success"
    )

    return render_template("hr_records.html", employees=employees)


@demo_a.route("/revoke-student-access", methods=["POST"])
def revoke_student_access():
    if "user" not in session or session["role"] != "Registrar/HR Staff":
        record_event(
            session.get("user", "Anonymous"),
            session.get("role", "Unknown"),
            "Privilege Revocation",
            "Unauthorized attempt to revoke student access.",
            "Denied"
        )
        return "Access denied: Only Registrar/HR Staff can manage this permission.", 403

    permissions["Student"] = []

    record_event(
        session["user"],
        session["role"],
        "Privilege Revocation",
        "Registrar/HR Staff revoked student access to student records.",
        "Success"
    )

    return redirect(url_for("home"))


@demo_a.route("/audit-logs")
def view_audit_logs():
    if "user" not in session:
        record_event(
            "Anonymous",
            "Unknown",
            "Audit Logs Access",
            "User attempted to access audit logs without logging in.",
            "Denied"
        )
        return "Access denied: Please log in first.", 401

    role = session["role"]

    if "audit_logs" not in permissions.get(role, []):
        record_event(
            session["user"],
            role,
            "Audit Logs Access",
            "User attempted to access audit logs without permission.",
            "Denied"
        )
        return "Access denied: You do not have permission to view audit logs.", 403

    record_event(
        session["user"],
        role,
        "Audit Logs Access",
        "SOC/System Analyst viewed audit logs.",
        "Success"
    )

    return render_template("audit_logs.html", logs=reversed(audit_logs))
