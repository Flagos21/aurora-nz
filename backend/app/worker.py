"""Ingestion worker: polls NOAA SWPC on a fixed schedule and writes to the database.

Run with ``python -m app.worker``.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from app.alerts.bot import process_updates
from app.alerts.notify import check_alerts
from app.alerts.telegram import TelegramClient
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.ingest import ingest_kp, ingest_ovation, ingest_solar_wind
from app.sources.openmeteo import OpenMeteoClient
from app.sources.swpc import SwpcClient

log = logging.getLogger("aurora.worker")


@dataclass
class Job:
    name: str
    interval_s: int
    run: Callable[[], object]
    next_run: float = 0.0


def run_forever() -> None:
    settings = get_settings()
    init_db()
    swpc = SwpcClient(settings.swpc_base_url, settings.http_timeout_s)

    def with_session(fn: Callable, *args) -> Callable[[], object]:
        def call() -> object:
            with SessionLocal() as session:
                return fn(session, swpc, *args)

        return call

    # The RTSW feed carries the last ~24 h, so the first run also backfills a day.
    jobs = [
        Job("solar-wind", settings.solar_wind_interval_s, with_session(ingest_solar_wind)),
        Job("kp", settings.kp_interval_s, with_session(ingest_kp)),
        Job(
            "ovation",
            settings.ovation_interval_s,
            with_session(ingest_ovation, settings.ovation_max_latitude),
        ),
    ]
    if settings.telegram_bot_token:
        telegram = TelegramClient(settings.telegram_bot_token, settings.telegram_api_url)
        clouds = OpenMeteoClient(settings.open_meteo_url, settings.http_timeout_s)

        def bot() -> object:
            with SessionLocal() as session:
                return process_updates(session, telegram, clouds)

        def alerts() -> object:
            with SessionLocal() as session:
                return check_alerts(
                    session,
                    clouds,
                    telegram,
                    cooldown=timedelta(hours=settings.alert_cooldown_hours),
                    dashboard_url=settings.dashboard_url,
                )

        jobs += [Job("telegram-bot", 3, bot), Job("alerts", settings.alert_interval_s, alerts)]
    else:
        log.info("AURORA_TELEGRAM_BOT_TOKEN not set: Telegram bot and alerts are off")
    log.info("worker started with %d jobs", len(jobs))
    while True:
        now = time.monotonic()
        for job in jobs:
            if now >= job.next_run:
                try:
                    job.run()
                except Exception:  # keep the loop alive; the next run retries
                    log.exception("job %s failed", job.name)
                job.next_run = now + job.interval_s
        time.sleep(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    run_forever()
