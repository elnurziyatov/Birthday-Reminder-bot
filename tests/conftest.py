"""Test settings. They are set before any `app` import, because the app reads them at import time."""

import os

os.environ["BOT_TOKEN"] = "123456:test-token"
os.environ["BOT_ACCESS_PASSWORD"] = "test-password"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://birthday_user:test@localhost:5432/birthday_test",
)
os.environ["ADMIN_USER_IDS"] = "1"
os.environ["TARGET_GROUP_ID"] = ""
os.environ["TIMEZONE"] = "Asia/Tashkent"
os.environ["LEAP_DAY_POLICY"] = "february_28"
