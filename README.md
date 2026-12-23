# Birthday Reminder Bot

[![CI](https://github.com/elnurziyatov/Birthday-Reminder-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/elnurziyatov/Birthday-Reminder-bot/actions/workflows/ci.yml)

**English** · [O‘zbekcha](README.uz.md)

A Telegram bot that remembers a family's birthdays. Every morning it posts a personal greeting, with a photo and a song, to the right family group. The bot's messages are in Uzbek.

**Stack:** Python 3.11 · aiogram 3 · PostgreSQL 16 · SQLAlchemy 2 (async) · Alembic · APScheduler · Docker Compose

## What it does

- Serves many Telegram groups. Each group has its own list of people, reminder time and time zone.
- Writes the greeting for the person's age, with a different wish each year.
- Lets admins add, edit, archive and move people in a private chat, and send an announcement to the groups.
- Handles 29 February with a setting: greet on 28 February or on 1 March.

## How it works

```mermaid
flowchart LR
    Admin[Admin, private chat] --> Handlers[aiogram handlers]
    Handlers --> DB[(PostgreSQL)]
    Cron[APScheduler, every minute] --> Check{Reminder time reached<br/>and not sent yet?}
    DB --> Check
    Check -- yes --> Send[Send greeting]
    Send --> Group[Family group]
    Send --> Log[notification_logs]
    Log --> DB
```

Decisions worth knowing before you read the code:

- **One greeting per person, group and year.** The scheduler runs every minute, so `notification_logs` has a unique constraint on `(person_id, birthday_year, chat_id)`. A greeting marked `sent` is never sent again, even after a restart.
- **Bounded retries.** A failed send is retried after 10 minutes, at most 5 times a day.
- **Groups can change their ID.** When Telegram turns a group into a supergroup, the bot saves the new chat ID. People belong to the group's row, not to its chat ID, so nothing is lost.
- **Admin access has two steps.** The user ID must be in `ADMIN_USER_IDS`, and the password must match. The password is compared in constant time, and 5 wrong attempts lock the account for 15 minutes.
- **Logs never contain message text**, only the command name and how long it took.

## Run it

You need Docker and a bot token from [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/elnurziyatov/Birthday-Reminder-bot.git
cd Birthday-Reminder-bot
```

Create a file named `.env` with the variables below, then start the bot and its database:

```bash
docker compose up -d --build
```

Migrations run when the container starts. Open a private chat with the bot, send `/start` and enter the password. Then add the bot to a group and send `/setgroup` there.

## Configuration

`.env` is git-ignored. Never commit it.

| Variable | Required | Example or default | Meaning |
|---|---|---|---|
| `BOT_TOKEN` | yes | | Token from @BotFather |
| `BOT_ACCESS_PASSWORD` | yes | | Password an admin enters after `/start`, at least 4 characters |
| `ADMIN_USER_IDS` | yes | `123456789` | Telegram user IDs of the admins, separated by commas |
| `POSTGRES_PASSWORD` | yes | | Password of the database container |
| `DATABASE_URL` | yes | `postgresql+asyncpg://birthday_user:<POSTGRES_PASSWORD>@db:5432/birthday_db` | Use `localhost:5437` as the host when the bot runs outside Docker |
| `TARGET_GROUP_ID` | no | `-1001234567890` | First group, used only while the database has none |
| `TIMEZONE` | no | `Asia/Tashkent` | Time zone of the scheduler and of new groups |
| `BIRTHDAY_REMINDER_TIME` | no | `09:00` | Reminder time of new groups |
| `LEAP_DAY_POLICY` | no | `february_28` | `february_28` or `march_1` |
| `LOG_LEVEL` | no | `INFO` | Python logging level |

## Commands

| Command | Where | What it does |
|---|---|---|
| `/add`, `/edit`, `/delete ID` | private | Manage people |
| `/setphoto ID`, `/setmusic ID` | private | Attach a photo or a song to a greeting |
| `/groups`, `/assign ID` | private | Choose the group to work with, move a person to it |
| `/testbirthday ID` | private | Preview a greeting |
| `/broadcast`, `/status` | private | Announce to the groups, show the bot's state |
| `/setgroup`, `/removegroup`, `/chatid` | group | Connect or disconnect the group |
| `/birthdays`, `/today`, `/next`, `/upcoming` | both | See the list |

## Tests

The scheduler tests use a real PostgreSQL database, because the once-only rule depends on it. They drop their tables, so give them a database of their own.

```bash
pip install -r requirements-dev.txt
export TEST_DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/birthday_test
ruff check .
pytest
```

CI runs the linter, the tests, the migrations on an empty database and a Docker build.

## Known limits

- Run one copy only. Telegram allows one poller per token.
- `app/handlers.py` is about 1,800 lines and should be split by feature.
- The tests cover dates, greetings, settings and the scheduler. The chat handlers have no tests yet.
- Animated emoji appear only when the bot's owner has Telegram Premium. Otherwise people see normal emoji.
