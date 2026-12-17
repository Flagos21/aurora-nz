"""Chat commands: subscribe to a place, list or remove subscriptions, check the score now."""

from __future__ import annotations

import logging
from datetime import datetime
from html import escape

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.alerts.telegram import ChatBlocked, Messenger, TelegramClient
from app.locations import BY_SLUG, LOCATIONS, Location
from app.models import KeyValue, Subscription
from app.scoring import compute_scores
from app.sources.openmeteo import CloudProvider
from app.timeutil import utcnow

log = logging.getLogger(__name__)

DEFAULT_THRESHOLD = 30
OFFSET_KEY = "telegram_update_offset"

PLACES = ", ".join(loc.slug for loc in LOCATIONS)
HELP = (
    "<b>Aurora NZ alerts</b>\n"
    "I message you when the aurora australis is likely to be visible from a place in New "
    "Zealand.\n\n"
    "/subscribe <i>place</i> [<i>score</i>] - alert me when the score (0-100) reaches "
    f"<i>score</i> (default {DEFAULT_THRESHOLD})\n"
    "/unsubscribe <i>place</i> | all\n"
    "/list - your alerts\n"
    "/now [<i>place</i>] - the score right now\n\n"
    f"Places: {PLACES}"
)


def find_location(text: str) -> Location | None:
    """Match a slug, a name or the start of one: "tekapo", "Lake Tekapo", "inver"."""
    query = text.strip().lower().replace(" ", "-")
    if not query:
        return None
    if query in BY_SLUG:
        return BY_SLUG[query]
    for loc in LOCATIONS:
        names = (loc.slug, loc.name.lower().replace(" ", "-"))
        if any(n.startswith(query) or f"-{query}" in n for n in names):
            return loc
    return None


def handle_command(
    session: Session, clouds: CloudProvider, chat_id: int, text: str, now: datetime | None = None
) -> str:
    now = now or utcnow()
    command, _, rest = text.strip().partition(" ")
    command = command.split("@")[0].lower()  # "/list@AuroraNZBot" in group chats
    args = rest.split()

    if command in ("/start", "/help"):
        return HELP

    if command == "/subscribe":
        threshold = DEFAULT_THRESHOLD
        if args and args[-1].isdigit():
            threshold = int(args.pop())
        loc = find_location(" ".join(args))
        if loc is None:
            return f"Which place? Try one of: {PLACES}"
        if not 1 <= threshold <= 100:
            return "The score threshold must be between 1 and 100."
        sub = session.scalar(
            select(Subscription).where(
                Subscription.chat_id == chat_id, Subscription.location_slug == loc.slug
            )
        )
        if sub is None:
            sub = Subscription(chat_id=chat_id, location_slug=loc.slug, created_at=now)
            session.add(sub)
        sub.threshold = threshold
        sub.last_alert_at = None
        session.commit()
        return (
            f"Done. I will message you when the score for <b>{escape(loc.name)}</b> "
            f"reaches {threshold}/100."
        )

    if command == "/unsubscribe":
        query = select(Subscription).where(Subscription.chat_id == chat_id)
        if args and args[0].lower() != "all":
            loc = find_location(" ".join(args))
            if loc is None:
                return f"Which place? Try one of: {PLACES}"
            query = query.where(Subscription.location_slug == loc.slug)
        elif not args:
            return "Use /unsubscribe <i>place</i> or /unsubscribe all."
        subs = session.scalars(query).all()
        for sub in subs:
            session.delete(sub)
        session.commit()
        return f"Removed {len(subs)} alert{'s' if len(subs) != 1 else ''}."

    if command == "/list":
        subs = session.scalars(select(Subscription).where(Subscription.chat_id == chat_id)).all()
        if not subs:
            return "You have no alerts. Try /subscribe invercargill 30"
        lines = [f"• {escape(BY_SLUG[s.location_slug].name)}: score ≥ {s.threshold}" for s in subs]
        return "Your alerts:\n" + "\n".join(lines)

    if command == "/now":
        places = [find_location(" ".join(args))] if args else list(LOCATIONS)
        if places == [None]:
            return f"Which place? Try one of: {PLACES}"
        scores = compute_scores(session, clouds, [(p.lat, p.lon, p) for p in places], now)
        lines = [
            f"• {escape(s.location.name)}: <b>{s.score:.0f}</b>/100 ({s.rating})"
            for s in scores
            if s.location
        ]
        return "Aurora visibility right now:\n" + "\n".join(lines)

    return "I did not understand that. Send /help to see what I can do."


def process_updates(session: Session, telegram: TelegramClient, clouds: CloudProvider) -> int:
    """Answer new chat messages. Returns how many were handled."""
    stored = session.get(KeyValue, OFFSET_KEY)
    updates = telegram.get_updates(int(stored.value) if stored else None)
    for update in updates:
        message = update.get("message") or {}
        text, chat = message.get("text"), message.get("chat", {})
        if text and "id" in chat:
            try:
                reply = handle_command(session, clouds, chat["id"], text)
            except Exception:
                log.exception("failed to handle %r", text)
                session.rollback()
                reply = "Something went wrong on my side. Please try again later."
            send_safely(session, telegram, chat["id"], reply)
        session.merge(KeyValue(key=OFFSET_KEY, value=str(update["update_id"] + 1)))
        session.commit()
    return len(updates)


def send_safely(session: Session, messenger: Messenger, chat_id: int, text: str) -> bool:
    """Send a message; forget a chat that blocked the bot. Never raises."""
    try:
        messenger.send(chat_id, text)
        return True
    except ChatBlocked:
        log.info("chat %s blocked the bot; removing its alerts", chat_id)
        session.execute(delete(Subscription).where(Subscription.chat_id == chat_id))
        return False
    except Exception:
        log.exception("could not message chat %s", chat_id)
        return False
