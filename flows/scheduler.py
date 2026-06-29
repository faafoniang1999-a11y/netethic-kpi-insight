"""
scheduler.py — Orchestration & scheduling for the School Analytics pipeline

Sections:
    1. Scheduler setup    — Prefect schedules & deployment
    2. Pipeline execution — main flow definition
    3. Monitoring         — escalation check
    4. Failure handling   — fallback + alert integration

Usage:
    # Run the pipeline once
    python prefect/scheduler.py

    # Deploy with cron schedule
    python prefect/scheduler.py --deploy --schedule daily-6am

    # Show health report
    python prefect/scheduler.py --monitoring

    # Show last N runs
    python prefect/scheduler.py --history 10

    # Health report for last N runs
    python prefect/scheduler.py --last 20

    # Reset run journal
    python prefect/scheduler.py --reset

    # Start Prefect server (dashboard)
    python -m prefect server start

    # Start worker
    python -m prefect worker start --pool school-analytics-pool
"""

import os
import sys
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prefect import flow, get_run_logger
from prefect_gitlab.repositories import GitLabRepository

from flows.monitoring import (
    on_flow_completion,
    on_flow_failure,
    on_flow_cancellation,
    health_report,
    print_health_report,
    print_run_history,
    alert_failure,
    _load_history,
    HISTORY_FILE,
)
from flows.tasks import connect, extract, transform, compute_kpis, load_postgres, export_reports, fallback
from src.config import PIPELINE_CONFIG


# ── CONSTANTS ────────────────────────────────────────────────

MAX_CONSECUTIVE_FAILURES = PIPELINE_CONFIG["max_consecutive_failures"]


# ── SECTION 1 : SCHEDULER SETUP ──────────────────────────────

SCHEDULES = {
    "daily-6am": {
        "cron":        "0 6 * * *",
        "description": "Every day at 06:00",
    },
    "weekly-monday": {
        "cron":        "0 6 * * 1",
        "description": "Every Monday at 06:00",
    },
    "every-30min": {
        "cron":        "*/30 * * * *",
        "description": "Every 30 minutes",
    },
    "test-5min": {
        "cron":        "*/5 * * * *",
        "description": "Every 5 minutes (test only)",
    },
}


def deploy(schedule_name: str = "daily-6am") -> None:
    if schedule_name not in SCHEDULES:
        raise ValueError(f"Unknown schedule: {schedule_name}. Choose from {list(SCHEDULES)}")

    schedule = SCHEDULES[schedule_name]
    print(f"Deploying : school-analytics-pipeline [{schedule_name}]")
    print(f"Schedule  : {schedule['description']}")
    print(f"Cron      : {schedule['cron']}")
    print("Dashboard : http://127.0.0.1:4200  (run: python -m prefect server start)")
    print("-" * 60)

    school_analytics_flow.serve(
        name=schedule_name,
        cron=schedule["cron"],
        tags=["etl", "kpi", "school-analytics", schedule_name],
        pause_on_shutdown=False,
    )


# ── SECTION 2 : PIPELINE EXECUTION ───────────────────────────

@flow(
    name="school-analytics-pipeline",
    description=(
        "Full ETL pipeline — School visibility analytics on social networks and the web.\n\n"
        "Steps  : Connect → Extract → Transform → KPIs → Load PostgreSQL\n"
        "Sources: PostgreSQL (24 schools) + MongoDB (3 484 profiles, 51 802 publications)\n"
        "Output : 8 analytics_kpi* tables in PostgreSQL"
    ),
    version="1.0.0",
    log_prints=True,
    on_completion=[on_flow_completion],
    on_failure=[on_flow_failure],
    on_cancellation=[on_flow_cancellation],
)
def school_analytics_flow():
    logger     = get_run_logger()
    start_time = datetime.now()

    logger.info("=" * 60)
    logger.info("   SCHOOL ANALYTICS PIPELINE  v1.0.0")
    logger.info(f"   Axone Data — {start_time.strftime('%d/%m/%Y  %H:%M:%S')}")
    logger.info("=" * 60)

    pg, mongo = connect()
    raw_schools, raw_profiles, raw_publications = extract(pg, mongo)
    schools, profiles, publications, enriched   = transform(raw_schools, raw_profiles, raw_publications)
    kpis                                         = compute_kpis(schools, profiles, enriched)

    if PIPELINE_CONFIG.get("export_postgres", True):
        try:
            load_postgres(kpis, pg)
        except Exception as e:
            logger.error(f"PostgreSQL unavailable: {e}")
            logger.warning("Activating CSV fallback...")
            fallback(kpis)

    if PIPELINE_CONFIG.get("export_reports", True):
        export_reports(kpis)

    duration = (datetime.now() - start_time).seconds
    logger.info("=" * 60)
    logger.info(f"   PIPELINE DONE  —  duration: {duration}s")
    logger.info(f"   KPIs produced  —  {len(kpis)} tables")
    logger.info("=" * 60)

    check_escalation()


# ── SECTION 3 : MONITORING ───────────────────────────────────

def check_escalation() -> None:
    """Trigger escalation alert if MAX_CONSECUTIVE_FAILURES is reached."""
    report = health_report()
    if "message" in report:
        return

    runs               = _load_history()
    consecutive_count  = 0
    for run in reversed(runs):
        if run["status"] == "failure":
            consecutive_count += 1
        else:
            break

    if consecutive_count >= MAX_CONSECUTIVE_FAILURES:
        print("\n" + "=" * 60)
        print(f"  ESCALATION: {consecutive_count} consecutive failures detected!")
        print("  Check PostgreSQL and MongoDB connections.")
        print("  Logs: logs/run_history.json")
        print("=" * 60 + "\n")


# ── SECTION 4 : FAILURE HANDLING — CLI ───────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="School Analytics — Scheduler & Monitoring",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    # Pipeline
    parser.add_argument("--deploy",    action="store_true", help="Enable automatic scheduling (Prefect)")
    parser.add_argument(
        "--schedule",
        choices=list(SCHEDULES.keys()),
        default="daily-6am",
        help=(
            "Schedule to use (default: daily-6am)\n"
            "  daily-6am      -> every day at 06:00\n"
            "  weekly-monday  -> every Monday at 06:00\n"
            "  every-30min    -> every 30 minutes\n"
            "  test-5min      -> every 5 minutes (test)\n"
        ),
    )

    # Monitoring
    parser.add_argument("--monitoring", action="store_true", help="Show full health report")
    parser.add_argument("--history",    type=int, metavar="N", nargs="?", const=10, help="Show last N runs (default: 10)")
    parser.add_argument("--last",       type=int, metavar="N", help="Health report for last N runs")
    parser.add_argument("--reset",      action="store_true", help="Reset the run journal")

    args = parser.parse_args()

    if args.reset:
        if HISTORY_FILE.exists():
            HISTORY_FILE.unlink()
        print("Run journal reset.")
    elif args.history is not None:
        print_run_history(args.history)
    elif args.monitoring or args.last:
        print_health_report(args.last)
    elif args.deploy:
        deploy(args.schedule)
    else:
        school_analytics_flow()
