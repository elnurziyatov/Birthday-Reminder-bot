from datetime import date

import pytest

from app import services


def test_birthday_later_this_year():
    assert services.next_birthday(date(2000, 12, 31), date(2026, 12, 1)) == date(2026, 12, 31)


def test_passed_birthday_moves_to_next_year():
    assert services.next_birthday(date(2000, 1, 5), date(2026, 12, 1)) == date(2027, 1, 5)


def test_birthday_today_is_zero_days_away():
    today = date(2026, 5, 9)
    assert services.days_until(date(1990, 5, 9), today) == 0
    assert services.turning_age(date(1990, 5, 9), today) == 36


@pytest.mark.parametrize(
    ("today", "expected"),
    [(date(2026, 5, 8), 25), (date(2026, 5, 9), 26), (date(2026, 5, 10), 26)],
)
def test_age_changes_on_the_birthday(today, expected):
    assert services.age_on(date(2000, 5, 9), today) == expected


def test_leap_day_uses_28_february_by_default():
    born = date(2004, 2, 29)
    assert services.birthday_date_for_year(born, 2027) == date(2027, 2, 28)
    assert services.birthday_date_for_year(born, 2028) == date(2028, 2, 29)


def test_leap_day_can_use_1_march(monkeypatch):
    monkeypatch.setattr(services.settings, "leap_day_policy", "march_1")
    assert services.birthday_date_for_year(date(2004, 2, 29), 2027) == date(2027, 3, 1)


def test_year_boundary():
    assert services.days_until(date(1999, 1, 1), date(2026, 12, 31)) == 1
