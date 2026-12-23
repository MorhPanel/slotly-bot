# Slotly

[![CI](https://github.com/MorhPanel/slotly-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/MorhPanel/slotly-bot/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Slotly is a Telegram appointment bot for a small barbershop. Clients book in a private chat, pick a barber or take the first available one at their preferred time, and manage visits without calling the shop.

**Book Appointment → Service → Barber → Date → Time → Contact → Review → Confirm**

The sample shop has three barbers, six services, USD pricing and a New York schedule. Clients pay in person. The sample address, names, phone, map and contact link are examples. Replace them before sharing the bot.

## Features

- A live calendar with weekly hours, breaks, one-off closures and cleanup time.
- Transactional booking and rescheduling. The original visit stays reserved if a move fails.
- Optional approval, two reminders, attendance confirmation and calendar downloads.
- Waitlist alerts, reviews, booking history and saved contact details.
- A Telegram admin dashboard for staff, schedules, clients, broadcasts, CSV and reports.

Built with Python, aiogram 3, SQLite, aiosqlite and APScheduler. Runs by long polling; no domain or inbound port is required.

## First run

1. Open the verified [@BotFather](https://t.me/BotFather) chat. Send `/newbot`, pick a display name and an available username ending in `bot`. Keep the token private. If exposed, revoke it in BotFather.
2. Install [Python 3.12](https://www.python.org/downloads/) (enable **Add Python to PATH** on Windows) and [Git](https://git-scm.com/downloads). Open PowerShell or a terminal.
3. Download the project and create an isolated environment:

```sh
git clone https://github.com/MorhPanel/slotly-bot.git
cd slotly-bot
python -m venv .venv
```

On Linux or macOS use `python3` to create the environment. On Debian/Ubuntu install `python3-venv` if needed.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\python -m pip install -r requirements.txt
```

**Linux / macOS**

```sh
cp .env.example .env
source .venv/bin/activate
python -m pip install -r requirements.txt
```

4. Open `.env` in a text editor. Paste the token after `BOT_TOKEN=`. To find your numeric Telegram ID, message [@userinfobot](https://t.me/userinfobot) with `/start` and copy the ID. This is a third-party service; never send it your bot token. Alternatively, use your account's numeric ID from a Telegram Desktop JSON data export. Put the number after `ADMIN_IDS=`.
5. Start the bot:

```powershell
# Windows
.\.venv\Scripts\python -m bot
```

```sh
# Linux / macOS, with the environment active
python -m bot
```

6. Open the new bot and send `/start`, then `/admin`. Each barber should start the bot and send `/id`. Add their numbers to `BARBER_IDS` in order and restart. Telegram requires every recipient to initiate a chat first. Stop with **Ctrl+C**.

## Configuration

| Setting | Meaning |
| --- | --- |
| `BOT_TOKEN` | BotFather token. Required. |
| `ADMIN_IDS` | Comma-separated Telegram user IDs. At least one required. |
| `BARBER_IDS` | Comma-separated IDs by database barber number, starting at 1. Empty positions are allowed. `,,` leaves all three unlinked. |
| `TIMEZONE` | IANA business timezone, default `America/New_York`. |
| `AUTO_CONFIRM` | `true` for instant booking; `false` for admin approval. |
| `DATABASE_PATH`, `LOG_FILE` | Local database and rotating log paths. Keep defaults in Docker. |
| `BOOKING_WINDOW_DAYS` | Today through the next 30 days, inclusive. |
| `SLOT_INTERVAL_MINUTES`, `BUFFER_MINUTES` | Slot grid (15) and cleanup (10). |
| `MIN_LEAD_MINUTES`, `CANCEL_LIMIT_MINUTES` | Earliest booking (120) and minimum notice for client changes (180). A last-minute booking may require calling to cancel. |
| `ANTIFLOOD_SECONDS`, `BROADCAST_DELAY` | Minimum interval between user actions and pause between broadcast recipients. |

Change contact information, English copy and initial demo data in [bot/texts.py](bot/texts.py). Seed data is inserted once. Use the dashboard for subsequent edits. Update the displayed opening hours if you change the schedule. Restart after changing the environment.

## Running the shop

| Command | Use |
| --- | --- |
| `/start` | Open the main menu and reset the current form. |
| `/cancel` | Leave the current form without cancelling an existing visit. |
| `/id` | Look up your Telegram ID. |
| `/admin` | Manage the shop with an authorized account. |

- **Bookings:** choose today, tomorrow, a date or a status. Open a booking to confirm, decline, move or cancel. Mark a confirmed visit as a no-show after its start or completed after its end. Completion triggers a review invitation.
- **New Booking:** enter details for a walk-in. For a registered user start from **Clients → Find Client → Book for Client** so Telegram notifications reach them.
- **Services:** add or edit with `Classic Haircut | 30 | 25.00`. Set the barber assignments in **Barbers → name → Services**. New services have no assignments by default.
- **Schedule:** select a barber, then set **Hours** (`Mon 09:00 19:00`), **Break** (`Mon 13:00 14:00`) or `Mon off` for the selected setting. Times are local and within a single day. **Block Time** accepts `2027-12-24` or `2027-12-24 10:00 12:00`. Use **Blocked Times** to reopen. Weekly edits do not cancel existing visits.
- **Statistics:** booking counts and completed revenue use creation dates. Staff totals show scheduled hours for confirmed and completed visits by appointment date. Revenue is an estimate, not a payment ledger.
- **Clients:** view history, block an account or find clients with at least two no-shows.
- **Broadcast:** send plain text or a single photo, review the preview, then confirm. Use only with an audience that has opted in. **Export CSV** accepts two inclusive dates. Treat the file as private.

## Deployment and development

- [Run on a VPS with automatic restarts and backups](docs/deployment.md)
- [Architecture, booking rules and operational limits](docs/architecture.md)
- [Manual testing checklist](docs/testing.md)

With your development environment active:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check .
ruff format --check .
```

Tests use temporary databases and simulated Telegram responses. Pull requests should include a test for each change to scheduling behavior. Keep `.env`, logs, exports and real customer records out of Git.

## Customer announcement

> Ready for your next haircut? Open our Telegram bot and tap **Book Appointment**. Pick a service, choose your barber and confirm a time. You can find your visit, download a calendar event or make changes in **My Bookings**. Pay at the shop.

Add your own `https://t.me/` bot link or QR code before printing.

## Ideas for future releases

- Two-way calendar sync and automatic conflict detection.
- PostgreSQL storage for multiple locations.
- Client-controlled data deletion and retention rules.
- Delivery tracking and opt-in controls for marketing campaigns.

MIT © MorhPanel
