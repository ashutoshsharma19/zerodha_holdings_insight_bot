from __future__ import annotations

import logging
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from analyzer import analyze_portfolio, save_report
from config_loader import load_config

Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    filename="logs/scheduler.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


def run_job() -> None:
    cfg = load_config()
    logging.info("Starting scheduled portfolio analysis")
    report = analyze_portfolio()
    paths = save_report(report, cfg.get("output_dir", "reports"))
    logging.info("Portfolio analysis completed: %s", paths)


def start_scheduler() -> None:
    cfg = load_config()
    hour, minute = str(cfg.get("schedule_time", "09:30")).split(":")
    scheduler = BlockingScheduler(timezone=cfg.get("timezone", "Asia/Kolkata"))
    scheduler.add_job(run_job, CronTrigger(hour=int(hour), minute=int(minute)))
    logging.info("Scheduler started for %s %s", cfg.get("schedule_time"), cfg.get("timezone"))
    print(f"Scheduler started. Bot will run daily at {cfg.get('schedule_time')} {cfg.get('timezone')}.")
    print("Press Ctrl+C to stop.")
    scheduler.start()


if __name__ == "__main__":
    start_scheduler()
