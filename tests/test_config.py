import pytest
from pydantic import ValidationError

from app.config import Settings


def make(**overrides) -> Settings:
    values = {
        "bot_token": "1:x",
        "bot_access_password": "secret",
        "database_url": "postgresql://u:p@localhost/db",
    }
    return Settings(_env_file=None, **{**values, **overrides})


def test_admin_ids_are_parsed():
    assert make(admin_user_ids="1, 22,").admin_ids == {1, 22}


@pytest.mark.parametrize(
    "bad",
    [
        {"admin_user_ids": "abc"},
        {"admin_user_ids": "-5"},
        {"database_url": "sqlite:///x"},
        {"timezone": "Mars/Base"},
        {"birthday_reminder_time": "25:00"},
        {"bot_access_password": "abc"},
    ],
)
def test_bad_settings_stop_the_bot_at_startup(bad):
    with pytest.raises(ValidationError):
        make(**bad)


def test_a_positive_group_id_is_ignored_instead_of_crashing():
    assert make(target_group_id=123).target_group_id is None


def test_secrets_are_not_in_the_repr():
    text = repr(make(bot_token="1:top-secret", bot_access_password="hidden-pass"))
    assert "top-secret" not in text
    assert "hidden-pass" not in text
