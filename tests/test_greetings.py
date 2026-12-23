from datetime import date

import pytest

from app.services import PersonData, make_greeting

TODAY = date(2026, 6, 15)
TELEGRAM_MESSAGE_LIMIT = 4096


def person(age: int, name: str = "Test Person") -> PersonData:
    return PersonData(7, name, date(TODAY.year - age, TODAY.month, TODAY.day), None, None)


@pytest.mark.parametrize("age", [1, 12, 13, 19, 20, 35, 36, 40, 50, 60, 95])
def test_every_age_group_gets_a_greeting_with_the_right_age(age):
    text = make_greeting(person(age), TODAY)
    assert f"{age} yoshni" in text
    assert len(text) <= TELEGRAM_MESSAGE_LIMIT


def test_names_are_escaped_for_telegram_html():
    text = make_greeting(person(30, "<script>&"), TODAY)
    assert "<script>" not in text
    assert "&lt;script&gt;&amp;" in text


def test_a_retry_sends_the_same_text():
    assert make_greeting(person(30), TODAY) == make_greeting(person(30), TODAY)


def test_elders_are_addressed_with_respect():
    assert "Muhtaram" in make_greeting(person(40), TODAY)
    assert "Muhtaram" not in make_greeting(person(39), TODAY)


def test_compact_greeting_is_shorter():
    assert len(make_greeting(person(30), TODAY, compact=True)) < len(make_greeting(person(30), TODAY))
