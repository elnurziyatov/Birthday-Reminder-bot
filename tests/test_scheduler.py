from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio

from app import scheduler
from app.database import Base, SessionLocal, engine
from app.messaging import GroupTarget
from app.models import GroupConfig, NotificationLog, Person

NOW = datetime(2026, 6, 15, 9, 0, tzinfo=timezone.utc)


def log(**fields) -> NotificationLog:
    values = {"status": "failed", "attempts": 1, "last_attempt_at": NOW - timedelta(hours=1)}
    return NotificationLog(**{**values, **fields})


def test_first_attempt_is_allowed():
    assert scheduler._should_attempt(None, NOW)


def test_a_sent_greeting_is_never_sent_again():
    assert not scheduler._should_attempt(log(status="sent"), NOW)


def test_a_failure_is_retried_only_after_the_interval():
    recent = NOW - scheduler.RETRY_INTERVAL + timedelta(seconds=1)
    assert not scheduler._should_attempt(log(last_attempt_at=recent), NOW)
    assert scheduler._should_attempt(log(last_attempt_at=NOW - scheduler.RETRY_INTERVAL), NOW)


def test_retries_stop_at_the_daily_limit():
    assert not scheduler._should_attempt(log(attempts=scheduler.MAX_ATTEMPTS_PER_DAY), NOW)


@pytest.mark.parametrize("value", ["", "9", "24:00", "09:60", "nine"])
def test_bad_reminder_time_is_rejected(value):
    with pytest.raises(ValueError):
        scheduler._parse_reminder_time(value)


@pytest_asyncio.fixture
async def database():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


class Result:
    def __init__(self, chat_id: int, sent: bool) -> None:
        self.chat_id = chat_id
        self.greeting_sent = sent
        self.message_id = 1 if sent else None
        self.music_error = None
        self.error = None if sent else "telegram is down"


async def _family(chat_id: int, name: str, born: date) -> GroupTarget:
    async with SessionLocal() as session:
        group = GroupConfig(chat_id=chat_id, title=name, timezone="UTC", reminder_time="00:00")
        session.add(group)
        await session.flush()
        session.add(Person(full_name=name, birth_date=born, group_id=group.id))
        await session.commit()
        return GroupTarget(
            id=group.id, chat_id=chat_id, title=name, timezone="UTC", reminder_time="00:00"
        )


async def test_each_group_is_greeted_once_and_only_for_its_own_family(database, monkeypatch):
    monkeypatch.setattr(scheduler, "birthdays_today", _everyone_in_group)
    first = await _family(-1001, "Family A", date(2000, 1, 1))
    second = await _family(-1002, "Family B", date(2000, 1, 1))
    sent = []

    async def send(bot, chat_id, person, day):
        sent.append((chat_id, person.full_name))
        return Result(chat_id, sent=True)

    monkeypatch.setattr(scheduler, "send_birthday_greeting", send)
    for _ in range(3):  # the job runs every minute
        await scheduler._process_group(None, first)
        await scheduler._process_group(None, second)

    assert sent == [(-1001, "Family A"), (-1002, "Family B")]


async def test_a_failed_send_is_logged_and_not_repeated_at_once(database, monkeypatch):
    monkeypatch.setattr(scheduler, "birthdays_today", _everyone_in_group)
    group = await _family(-1001, "Family A", date(2000, 1, 1))
    calls = []

    async def send(bot, chat_id, person, day):
        calls.append(chat_id)
        return Result(chat_id, sent=False)

    monkeypatch.setattr(scheduler, "send_birthday_greeting", send)
    await scheduler._process_group(None, group)
    await scheduler._process_group(None, group)

    assert calls == [-1001]
    async with SessionLocal() as session:
        entry = await session.get(NotificationLog, 1)
    assert (entry.status, entry.attempts, entry.error_message) == ("failed", 1, "telegram is down")


async def _everyone_in_group(session, today, group_id):
    """The date rules have their own tests; here everyone has a birthday."""
    from app.services import list_people

    return await list_people(session, group_id)
