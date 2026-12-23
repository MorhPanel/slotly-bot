# Running Slotly around the clock

For a small shop, start with a low-cost Linux VPS with persistent storage, one virtual CPU and 1 GB of RAM. Use a supported Ubuntu LTS release. Keep the operating system patched and restrict SSH access. The bot needs outbound HTTPS to Telegram.

1. Log in over SSH. Install Git (`sudo apt update`, then `sudo apt install git`) and follow the [Docker Engine instructions for Ubuntu](https://docs.docker.com/engine/install/ubuntu/), including the Compose plugin.
2. Stop any local instance using the same bot token. Run the following on the server:

```sh
git clone https://github.com/MorhPanel/slotly-bot.git
cd slotly-bot
cp .env.example .env
chmod 600 .env
nano .env
```

Fill in the settings as described in the README. Save with Ctrl+O, Enter, Ctrl+X.

```sh
sudo systemctl enable --now docker
sudo docker compose up -d --build
sudo docker compose ps
sudo docker compose logs --tail 50 slotly
```

Open Telegram and try `/start` and `/admin`. The container runs as an unprivileged user. Compose uses `restart: unless-stopped` and persistent volumes for data and logs. Run only one replica. Do not use `docker compose down -v`: it deletes the volumes.

## Back up and update

Create a consistent database backup using SQLite's online backup API. Run from the project directory with the default database path:

```sh
umask 077
sudo docker compose exec -T slotly python -c "import sqlite3; sqlite3.connect('data/slotly.db').backup(sqlite3.connect('/tmp/slotly-backup.db'))"
sudo docker compose cp slotly:/tmp/slotly-backup.db ../slotly-backup.db
sudo chmod 600 ../slotly-backup.db
sudo docker compose exec -T slotly rm /tmp/slotly-backup.db
```

Store an encrypted copy off the server. Test restoration in a separate environment. Keep the backup and `.env` private. SQLite contains personal information and is not encrypted by this application.

```sh
git pull --ff-only
sudo docker compose up -d --build
sudo docker compose logs --tail 50 slotly
```

Review schema changes before upgrades. To apply only environment changes run `sudo docker compose up -d --force-recreate`. A plain restart does not reload Compose environment settings.

If Telegram reports a polling conflict, stop other processes using the token. If staff receive no alerts, check ID ordering and make sure every staff member has sent `/start` to the bot.
