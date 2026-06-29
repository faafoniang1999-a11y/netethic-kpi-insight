"""
monitoring.py — Job monitoring for School Analytics pipeline

Sections:
    1. Run journal  — record and persist every run
    2. Health report — success rate, avg duration, last run
    3. Alerts        — console alert (extensible to email / Slack)
    4. Prefect hooks — on_completion, on_failure, on_cancellation
"""

import json
import sys
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import (
    PIPELINE_CONFIG,
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
    ALERT_EMAIL_FROM, ALERT_EMAIL_TO,
)


# ── CONSTANTS ────────────────────────────────────────────────

HISTORY_FILE = Path(PIPELINE_CONFIG["history_file"])
MAX_HISTORY  = PIPELINE_CONFIG["max_history"]


# ── SECTION 1 : RUN JOURNAL ──────────────────────────────────

def _load_history() -> list:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_history(history: list) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(
        json.dumps(history[-MAX_HISTORY:], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def record_run(status: str, duration_s: float, details: dict = None) -> None:
    """Record a run entry. status: 'success' | 'failure' | 'cancelled'"""
    entry = {
        "timestamp":  datetime.now().isoformat(timespec="seconds"),
        "status":     status,
        "duration_s": round(duration_s, 1),
        "details":    details or {},
    }
    history = _load_history()
    history.append(entry)
    _save_history(history)


# ── SECTION 2 : HEALTH REPORT ────────────────────────────────

def health_report(last_n: int = None) -> dict:
    """Return key metrics computed from run history."""
    history = _load_history()
    if last_n:
        history = history[-last_n:]

    if not history:
        return {"message": "No runs recorded yet."}

    total     = len(history)
    successes = [r for r in history if r["status"] == "success"]
    failures  = [r for r in history if r["status"] == "failure"]
    durations = [r["duration_s"] for r in history if r["duration_s"] > 0]
    last      = history[-1]

    return {
        "total_runs":      total,
        "successes":       len(successes),
        "failures":        len(failures),
        "success_rate":    f"{len(successes) / total * 100:.1f}%",
        "avg_duration_s":  round(sum(durations) / len(durations), 1) if durations else None,
        "last_run":        last["timestamp"],
        "last_status":     last["status"],
        "last_duration_s": last["duration_s"],
    }


def print_health_report(last_n: int = None) -> None:
    """Print the health report to the console."""
    report = health_report(last_n)

    if "message" in report:
        print(report["message"])
        return

    label = f"(last {last_n} runs)" if last_n else "(all runs)"
    print("=" * 50)
    print(f"  HEALTH REPORT — School Analytics {label}")
    print("=" * 50)
    print(f"  Total runs      : {report['total_runs']}")
    print(f"  Successes       : {report['successes']}")
    print(f"  Failures        : {report['failures']}")
    print(f"  Success rate    : {report['success_rate']}")
    print(f"  Avg duration    : {report['avg_duration_s']}s")
    print(f"  Last run        : {report['last_run']}")
    print(f"  Last status     : {report['last_status'].upper()}")
    print(f"  Last duration   : {report['last_duration_s']}s")
    print("=" * 50)


def print_run_history(n: int = 10) -> None:
    """Print the last n runs."""
    history = _load_history()
    runs = history[-n:]

    if not runs:
        print("No runs recorded yet.")
        return

    print(f"\n{'Timestamp':<22} {'Status':<12} {'Duration':>9}  Details")
    print("-" * 70)
    for r in reversed(runs):
        icon       = "OK" if r["status"] == "success" else "KO"
        details    = r.get("details", {})
        detail_str = ""
        if r["status"] == "failure" and "error" in details:
            detail_str = details["error"][:40]
        print(f"  {icon} {r['timestamp']:<20} {r['status']:<12} {r['duration_s']:>7}s  {detail_str}")
    print()


# ── SECTION 3 : ALERTS ───────────────────────────────────────

def _send_email(subject: str, body: str) -> None:
    """Send an email via SMTP. Silently skipped if credentials are missing."""
    if not SMTP_USER or not SMTP_PASSWORD or not ALERT_EMAIL_TO:
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = ALERT_EMAIL_FROM
    msg["To"]      = ALERT_EMAIL_TO
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(ALERT_EMAIL_FROM, ALERT_EMAIL_TO, msg.as_string())
    except Exception as e:
        print(f"  [email] Envoi échoué : {e}")


def alert_failure(flow_name: str, error: str, duration_s: float) -> None:
    """Console + email alert on failure."""
    timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    print("\n" + "!" * 60)
    print(f"  FAILURE ALERT — {flow_name}")
    print(f"  Time      : {timestamp}")
    print(f"  Duration  : {duration_s}s")
    print(f"  Error     : {error[:200]}")
    print("!" * 60 + "\n")

    subject = f"[School Analytics] ECHEC — {flow_name} ({timestamp})"
    body = (
        f"Le pipeline School Analytics a échoué.\n\n"
        f"Flow     : {flow_name}\n"
        f"Date     : {timestamp}\n"
        f"Durée    : {duration_s}s\n"
        f"Erreur   : {error}\n\n"
        f"Vérifiez les connexions PostgreSQL et MongoDB.\n"
        f"Logs     : logs/run_history.json\n"
        f"Dashboard: http://127.0.0.1:4200"
    )
    _send_email(subject, body)


# ── SECTION 4 : PREFECT HOOKS ────────────────────────────────

def _flow_duration(flow_run) -> float:
    """Compute flow_run duration in seconds."""
    if not flow_run.start_time:
        return 0.0
    try:
        from datetime import timezone
        end   = flow_run.end_time or datetime.now(tz=timezone.utc)
        start = flow_run.start_time
        if hasattr(start, "tzinfo") and start.tzinfo is not None:
            if end.tzinfo is None:
                end = end.replace(tzinfo=timezone.utc)
        return round((end - start).total_seconds(), 1)
    except Exception:
        return 0.0


def on_flow_completion(flow, flow_run, state):
    record_run(
        status="success",
        duration_s=_flow_duration(flow_run),
        details={"flow_run_id": str(flow_run.id)},
    )


def on_flow_failure(flow, flow_run, state):
    duration_s = _flow_duration(flow_run)
    error      = str(state.message or "Unknown error")
    record_run(
        status="failure",
        duration_s=duration_s,
        details={"error": error, "flow_run_id": str(flow_run.id)},
    )
    alert_failure(flow_name=flow.name, error=error, duration_s=duration_s)


def on_flow_cancellation(flow, flow_run, state):
    record_run(
        status="cancelled",
        duration_s=_flow_duration(flow_run),
        details={"flow_run_id": str(flow_run.id)},
    )
