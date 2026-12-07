
import pandas as pd
from flask import Blueprint, render_template, request, redirect, url_for

demo_b = Blueprint("demo_b", __name__)

incident_status = {}
incident_notes = {}

allowed_statuses = [
    "Open",
    "Under Investigation",
    "Resolved"
]

LOG_FILE = "logs/security_logs.csv"


def analyze_security_logs():
    logs = pd.read_csv(LOG_FILE)

    alerts = []

    failed_logins = logs[
        (logs["event_type"] == "LOGIN") &
        (logs["outcome"] == "Failed")
    ]

    failed_counts = failed_logins.groupby(
        ["username", "source_ip"]
    ).size().reset_index(name="attempts")

    # Detect repeated failed login attempts
    for _, row in failed_counts.iterrows():
        if row["attempts"] >= 5:
            alert_id = "ALERT-" + str(len(alerts) + 1).zfill(3)

            alerts.append({
                "id": alert_id,
                "severity": "High",
                "alert": "Repeated Failed Login Attempts",
                "username": row["username"],
                "source_ip": row["source_ip"],
                "details": str(row["attempts"]) + " failed login attempts",
                "status": incident_status.get(alert_id, "Open"),
                "response_note": incident_notes.get(alert_id, "")
            })

    # Detect successful login following repeated failures
    for index, row in logs.iterrows():
        if row["event_type"] == "LOGIN" and row["outcome"] == "Success":

            success_time = pd.to_datetime(row["timestamp"])

            prior_failed = logs[
                (logs["event_type"] == "LOGIN") &
                (logs["outcome"] == "Failed") &
                (logs["username"] == row["username"]) &
                (logs["source_ip"] == row["source_ip"]) &
                (pd.to_datetime(logs["timestamp"]) >= success_time - pd.Timedelta(minutes=15)) &
                (pd.to_datetime(logs["timestamp"]) <= success_time)
            ]

            if len(prior_failed) >= 5:
                alert_id = "ALERT-" + str(len(alerts) + 1).zfill(3)

                alerts.append({
                    "id": alert_id,
                    "severity": "High",
                    "alert": "Successful Login After Repeated Failures",
                    "username": row["username"],
                    "source_ip": row["source_ip"],
                    "details": "Successful login following " + str(len(prior_failed)) + " failed attempts",
                    "status": incident_status.get(alert_id, "Open"),
                    "response_note": incident_notes.get(alert_id, "")
                })

    # Detect unusual login hours (before 6 AM or from 6 PM onward)
    for _, row in logs.iterrows():
        if row["event_type"] == "LOGIN" and row["outcome"] == "Success":

            login_time = pd.to_datetime(row["timestamp"])

            if login_time.hour < 6 or login_time.hour >= 18:
                alert_id = "ALERT-" + str(len(alerts) + 1).zfill(3)

                alerts.append({
                    "id": alert_id,
                    "severity": "Medium",
                    "alert": "Unusual-Hour Login",
                    "username": row["username"],
                    "source_ip": row["source_ip"],
                    "details": "Successful login outside normal hours",
                    "status": incident_status.get(alert_id, "Open"),
                    "response_note": incident_notes.get(alert_id, "")
                })

    # Detect denied access attempts
    denied_access = logs[
        (logs["event_type"] == "ACCESS") &
        (logs["outcome"] == "Denied")
    ]

    for _, row in denied_access.iterrows():
        alert_id = "ALERT-" + str(len(alerts) + 1).zfill(3)

        alerts.append({
            "id": alert_id,
            "severity": "Medium",
            "alert": "Unauthorized Access Attempt",
            "username": row["username"],
            "source_ip": row["source_ip"],
            "details": "Attempted to access " + row["resource"],
            "status": incident_status.get(alert_id, "Open"),
            "response_note": incident_notes.get(alert_id, "")
        })

    summary = {
        "total_logs": len(logs),
        "failed_logins": len(failed_logins),
        "denied_access": len(denied_access),
        "total_alerts": len(alerts)
    }

    return logs.to_dict(orient="records"), alerts, summary


@demo_b.route("/siem")
def siem_dashboard():
    logs, alerts, summary = analyze_security_logs()

    pd.DataFrame(alerts).to_csv(
        "logs/detected_alerts.csv",
        index=False
    )

    return render_template(
        "demo_b.html",
        logs=logs,
        alerts=alerts,
        summary=summary
    )


@demo_b.route("/update-incident/<alert_id>", methods=["POST"])
def update_incident(alert_id):
    _, alerts, _ = analyze_security_logs()

    if alert_id not in [alert["id"] for alert in alerts]:
        return "Alert not found.", 404

    status = request.form.get("status")
    response_note = request.form.get("response_note", "")

    if status not in allowed_statuses:
        return "Invalid incident status.", 400

    incident_status[alert_id] = status
    incident_notes[alert_id] = response_note

    return redirect(url_for("demo_b.siem_dashboard"))
