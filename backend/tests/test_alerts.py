from datetime import timedelta

import httpx
import pytest
import respx
from sqlalchemy import select

from app.alerts.bot import find_location, handle_command, process_updates
from app.alerts.notify import check_alerts
from app.alerts.telegram import ChatBlocked, TelegramClient
from app.models import KeyValue, Subscription
from tests.conftest import WINTER_NIGHT, FakeClouds

CHAT = 4242


class Inbox:
    """Collects messages instead of sending them to Telegram."""

    def __init__(self, blocked: bool = False):
        self.sent: list[tuple[int, str]] = []
        self.blocked = blocked

    def send(self, chat_id: int, text: str) -> None:
        if self.blocked:
            raise ChatBlocked("Forbidden: bot was blocked by the user")
        self.sent.append((chat_id, text))


@pytest.fixture
def session(session_factory):
    with session_factory() as s:
        yield s


def run(session, text: str) -> str:
    return handle_command(session, FakeClouds(), CHAT, text, now=WINTER_NIGHT)


@pytest.mark.parametrize(
    ("text", "slug"),
    [
        ("invercargill", "invercargill"),
        ("Lake Tekapo", "lake-tekapo"),
        ("tekapo", "lake-tekapo"),
        ("rakiura", "stewart-island"),
        ("STEWART", "stewart-island"),
    ],
)
def test_find_location(text, slug):
    assert find_location(text).slug == slug


def test_find_location_unknown():
    assert find_location("narnia") is None
    assert find_location("") is None


def test_subscribe_list_unsubscribe(session):
    assert "Invercargill" in run(session, "/subscribe invercargill 40")
    assert "reaches 30/100" in run(session, "/subscribe@AuroraNZBot lake tekapo")
    listing = run(session, "/list")
    assert "Invercargill: score ≥ 40" in listing and "Lake Tekapo: score ≥ 30" in listing

    # Subscribing again updates the threshold instead of adding a duplicate.
    run(session, "/subscribe invercargill 55")
    subs = session.scalars(select(Subscription).where(Subscription.chat_id == CHAT)).all()
    assert sorted(s.threshold for s in subs) == [30, 55]

    assert run(session, "/unsubscribe tekapo") == "Removed 1 alert."
    assert run(session, "/unsubscribe all") == "Removed 1 alert."
    assert "no alerts" in run(session, "/list")


def test_subscribe_rejects_bad_input(session):
    assert "Which place?" in run(session, "/subscribe narnia 20")
    assert "between 1 and 100" in run(session, "/subscribe dunedin 0")
    assert "Which place?" in run(session, "/subscribe")


def test_now_and_help(session):
    assert "/subscribe" in run(session, "/start")
    now = run(session, "/now")
    assert now.count("•") == 8 and "Stewart Island" in now
    assert run(session, "/now dunedin").count("•") == 1
    assert "did not understand" in run(session, "hello")


def test_alert_sent_once_per_cooldown(session):
    run(session, "/subscribe invercargill 1")
    inbox = Inbox()
    assert check_alerts(session, FakeClouds(), inbox, now=WINTER_NIGHT) == 1
    chat, text = inbox.sent[0]
    assert chat == CHAT and "Aurora alert: Invercargill" in text and "Look south" in text

    later = WINTER_NIGHT + timedelta(hours=1)
    assert check_alerts(session, FakeClouds(), inbox, now=later) == 0
    after_cooldown = WINTER_NIGHT + timedelta(hours=7)
    assert check_alerts(session, FakeClouds(), inbox, now=after_cooldown) == 1


def test_no_alert_below_threshold_or_under_cloud(session):
    run(session, "/subscribe invercargill 100")
    assert check_alerts(session, FakeClouds(), Inbox(), now=WINTER_NIGHT) == 0
    run(session, "/subscribe invercargill 1")
    assert check_alerts(session, FakeClouds(cover=100), Inbox(), now=WINTER_NIGHT) == 0


def test_blocked_chat_is_forgotten(session):
    run(session, "/subscribe invercargill 1")
    assert check_alerts(session, FakeClouds(), Inbox(blocked=True), now=WINTER_NIGHT) == 0
    assert session.scalars(select(Subscription)).all() == []


@respx.mock(base_url="https://tg.test/botTOKEN")
def test_process_updates_replies_and_stores_offset(respx_mock, session):
    updates = respx_mock.post("/getUpdates")
    updates.side_effect = [
        httpx.Response(
            200,
            json={
                "ok": True,
                "result": [
                    {
                        "update_id": 10,
                        "message": {"chat": {"id": CHAT}, "text": "/subscribe dunedin 25"},
                    },
                    {"update_id": 11, "message": {"chat": {"id": CHAT}, "sticker": {}}},
                ],
            },
        ),
        httpx.Response(200, json={"ok": True, "result": []}),
    ]
    send = respx_mock.post("/sendMessage").mock(
        return_value=httpx.Response(200, json={"ok": True, "result": {}})
    )
    telegram = TelegramClient("TOKEN", "https://tg.test")

    assert process_updates(session, telegram, FakeClouds()) == 2
    assert send.call_count == 1
    assert b"Dunedin" in send.calls[0].request.content
    assert session.get(KeyValue, "telegram_update_offset").value == "12"

    assert process_updates(session, telegram, FakeClouds()) == 0
    assert b'"offset":12' in updates.calls[1].request.content.replace(b" ", b"")


@respx.mock(base_url="https://tg.test/botTOKEN")
def test_telegram_forbidden_raises_chat_blocked(respx_mock):
    respx_mock.post("/sendMessage").mock(
        return_value=httpx.Response(403, json={"ok": False, "description": "blocked"})
    )
    with pytest.raises(ChatBlocked):
        TelegramClient("TOKEN", "https://tg.test").send(CHAT, "hi")
