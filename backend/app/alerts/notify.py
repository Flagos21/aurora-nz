"""The alert job: score every subscribed place and message chats whose threshold is reached."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.bot import send_safely
from app.alerts.telegram import Messenger
from app.locations import BY_SLUG
from app.models import KpIndex, SolarWind, Subscription
from app.schemas import ScoreOut
from app.scoring import compute_scores
from app.sources.openmeteo import CloudProvider
from app.timeutil import utcnow

log = logging.getLogger(__name__)


def alert_text(score: ScoreOut, kp: float | None, bz: float | None, url: str | None) -> str:
    name = escape(score.location.name if score.location else f"{score.lat}, {score.lon}")
    lines = [
        f"🌌 <b>Aurora alert: {name}</b>",
        f"Visibility score <b>{score.score:.0f}</b>/100 ({score.rating}).",
    ]
    if score.best_view:
        v = score.best_view
        lines.append(
            f"Look south: the oval is about {v.elevation_deg:.0f}° above the horizon "
            f"({v.probability:.0f}% aurora probability at {abs(v.lat):.0f}°S)."
        )
    conditions = []
    if kp is not None:
        conditions.append(f"Kp {kp:.1f}")
    if bz is not None:
        conditions.append(f"Bz {bz:+.1f} nT")
    if score.cloud_cover is not None:
        conditions.append(f"cloud {score.cloud_cover:.0f}%")
    if conditions:
        lines.append(", ".join(conditions) + ".")
    if url:
        lines.append(f'<a href="{escape(url)}">Open the dashboard</a>')
    return "\n".join(lines)


def check_alerts(
    session: Session,
    clouds: CloudProvider,
    messenger: Messenger,
    cooldown: timedelta = timedelta(hours=6),
    dashboard_url: str | None = None,
    now: datetime | None = None,
) -> int:
    """Send due alerts and return how many were sent.

    A chat hears about a place at most once per cooldown, so a long storm is one message,
    not one every few minutes.
    """
    now = now or utcnow()
    subs = session.scalars(select(Subscription)).all()
    if not subs:
        return 0
    slugs = sorted({s.location_slug for s in subs if s.location_slug in BY_SLUG})
    targets = [(BY_SLUG[s].lat, BY_SLUG[s].lon, BY_SLUG[s]) for s in slugs]
    scores = {
        sc.location.slug: sc
        for sc in compute_scores(session, clouds, targets, now)
        if sc.location is not None
    }
    kp = session.scalar(
        select(KpIndex.kp)
        .where(KpIndex.kind != "predicted", KpIndex.time <= now)
        .order_by(KpIndex.time.desc())
    )
    bz = session.scalar(
        select(SolarWind.bz).where(SolarWind.bz.is_not(None)).order_by(SolarWind.time.desc())
    )

    sent = 0
    for sub in subs:
        score = scores.get(sub.location_slug)
        if score is None or score.score < sub.threshold:
            continue
        if sub.last_alert_at and now - sub.last_alert_at < cooldown:
            continue
        if send_safely(session, messenger, sub.chat_id, alert_text(score, kp, bz, dashboard_url)):
            sub.last_alert_at = now
            sent += 1
    session.commit()
    if sent:
        log.info("sent %d aurora alerts", sent)
    return sent
