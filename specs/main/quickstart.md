# Quickstart Guide: Telegram Subscription Bot

**Feature**: 001-telegram-subscription-bot  
**Date**: 2025-11-22  
**Purpose**: Setup instructions for local development and deployment

## Prerequisites

Before you begin, ensure you have:

- **Python 3.12.3** installed (exact version per constitution)
- **PostgreSQL 15+** installed and running
- **Telegram Bot Token** from [@BotFather](https://t.me/BotFather)
- **lava.top Account** with API credentials
- **Private Channel** created with bot as admin
- **Git** for version control

## Quick Setup (5 minutes)

### 1. Clone Repository and Install Dependencies

```bash
# Clone repository
git clone <repository_url>
cd islam_c1

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create `.env` file in project root:

```bash
# Copy template
cp .env.example .env

# Edit .env with your credentials
```

Required environment variables:

```env
# Bot Configuration
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_IDS=123456789,987654321  # Comma-separated Telegram IDs

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/telegram_bot

# Payment Provider (lava.top)
LAVA_API_KEY=your_api_key_here
LAVA_API_SECRET=your_api_secret
LAVA_WEBHOOK_SECRET=your_webhook_secret

# Telegram Channel
PRIVATE_CHANNEL_ID=-1001234567890  # Or @channelname

# Partner Program
PARTNER_COMMISSION_RATE=0.20

# Media Assets (optional, can upload later)
WELCOME_VIDEO_FILE_ID=BAACAgIAAxkBAAI...
EXPIRATION_REMINDER_VIDEO_FILE_ID=BAACAgIAAxkBAAI...
```

**How to get your Telegram ID:**
1. Send `/start` to [@userinfobot](https://t.me/userinfobot)
2. Copy your ID to `ADMIN_IDS`

**How to get Channel ID:**
1. Add bot to channel as admin
2. Forward message from channel to [@userinfobot](https://t.me/userinfobot)
3. Copy Chat ID

### 3. Initialize Database

```bash
# Create database
createdb telegram_bot

# Run migrations
alembic upgrade head

# Seed initial data (tariffs)
python -m bot.scripts.seed_tariffs
```

### 4. Run Bot

```bash
# Start bot in development mode
python -m bot.main
```

You should see:

```
INFO: Bot started successfully
INFO: Polling for updates...
INFO: Scheduler started (5-minute expiration checks)
```

### 5. Test Bot

1. Open Telegram and search for your bot
2. Send `/start` - you should see welcome message with pricing
3. Send `/admin` with admin account - you should see admin panel
4. Test subscription flow (use test payment credentials from lava.top)

## Project Structure

```
islam_c1/
├── bot/
│   ├── main.py              # Application entry point
│   ├── config.py            # Environment configuration
│   ├── models/              # Database models
│   ├── services/            # Business logic
│   ├── handlers/            # Bot command handlers
│   ├── routers/             # Router configuration
│   ├── middlewares/         # Custom middlewares
│   ├── schedulers/          # Periodic tasks
│   └── utils/               # Helper functions
├── alembic/                 # Database migrations
├── tests/                   # Test suite (optional)
├── .env                     # Environment variables (NEVER commit)
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
└── README.md
```

## Development Workflow

### Making Code Changes

1. **Create feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes** following constitution principles:
   - Add type hints to all functions
   - Use async/await for all I/O
   - Add docstrings to public functions
   - Handle errors explicitly

3. **Format code:**
   ```bash
   black .
   isort .
   ```

4. **Check linting:**
   ```bash
   ruff check .
   mypy .
   ```

5. **Run tests (if implemented):**
   ```bash
   pytest
   ```

6. **Commit changes:**
   ```bash
   git add .
   git commit -m "feat: add feature description"
   ```

### Creating Database Migrations

When you modify models:

```bash
# Auto-generate migration
alembic revision --autogenerate -m "description of changes"

# Review generated migration in alembic/versions/

# Apply migration
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

### Testing Payment Webhooks Locally

Use ngrok to expose local server for webhook testing:

```bash
# Install ngrok
# Download from https://ngrok.com/

# Expose port 8080 (or your webhook port)
ngrok http 8080

# Copy ngrok URL (e.g., https://abc123.ngrok.io)
# Configure in lava.top dashboard:
# Webhook URL: https://abc123.ngrok.io/webhooks/lava/payment
```

## Common Tasks

### Add New Admin

1. Get user's Telegram ID (send `/start` to [@userinfobot](https://t.me/userinfobot))
2. Add to `.env`:
   ```env
   ADMIN_IDS=123456789,987654321,new_admin_id
   ```
3. Restart bot

### Update Tariff Prices

```bash
# Connect to database
psql telegram_bot

# Update price
UPDATE tariffs SET price_rub = 2000 WHERE duration_months = 1;
```

Or create migration:

```python
# In new migration file
def upgrade():
    op.execute("UPDATE tariffs SET price_rub = 2000 WHERE duration_months = 1")

def downgrade():
    op.execute("UPDATE tariffs SET price_rub = 1500 WHERE duration_months = 1")
```

### Manually Grant Subscription

Use admin panel:
1. Send `/admin` to bot
2. Select "🎁 Выдать подписку"
3. Choose duration
4. Enter activation count
5. Share generated link with user

### View Logs

```bash
# Development: logs to stdout
python -m bot.main

# Production: configure logging in config.py
# Logs stored in logs/bot.log
tail -f logs/bot.log
```

### Backup Database

```bash
# Full backup
pg_dump telegram_bot > backup_$(date +%Y%m%d).sql

# Restore from backup
psql telegram_bot < backup_20251122.sql
```

## Deployment

### Production Checklist

- [ ] Set `DEBUG=False` in config
- [ ] Use strong database password
- [ ] Enable SSL for database connection
- [ ] Configure proper logging (file + rotation)
- [ ] Set up systemd service or Docker container
- [ ] Configure reverse proxy (nginx) for webhooks
- [ ] Enable database backups (cron job)
- [ ] Monitor error rates (Sentry or similar)
- [ ] Set up health check endpoint
- [ ] Document recovery procedures

### Deploy with systemd (Linux)

Create `/etc/systemd/system/telegram-bot.service`:

```ini
[Unit]
Description=Telegram Subscription Bot
After=network.target postgresql.service

[Service]
Type=simple
User=botuser
WorkingDirectory=/opt/telegram-bot
Environment="PATH=/opt/telegram-bot/venv/bin"
ExecStart=/opt/telegram-bot/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
sudo systemctl status telegram-bot
```

### Deploy with Docker

```dockerfile
# Dockerfile
FROM python:3.12.3-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "-m", "bot.main"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  bot:
    build: .
    env_file: .env
    depends_on:
      - db
    restart: always

  db:
    image: postgres:15
    environment:
      POSTGRES_DB: telegram_bot
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

Run:

```bash
docker-compose up -d
```

## Troubleshooting

### Bot not responding

**Check:**
1. Bot token is correct in `.env`
2. Bot is running: `systemctl status telegram-bot`
3. No errors in logs: `journalctl -u telegram-bot -f`
4. Network connectivity to Telegram API

### Database connection errors

**Check:**
1. PostgreSQL is running: `systemctl status postgresql`
2. Database exists: `psql -l | grep telegram_bot`
3. Credentials in `.env` are correct
4. Connection string format: `postgresql+asyncpg://user:pass@host:port/db`

### Webhooks not received

**Check:**
1. Webhook URL configured in lava.top dashboard
2. Server is accessible from internet (use ngrok for local testing)
3. HTTPS is enabled (webhooks require SSL)
4. Webhook signature verification is correct

### Users not removed from channel

**Check:**
1. Bot is admin in channel
2. Bot has permissions: `can_invite_users`, `can_restrict_members`
3. Channel ID is correct (starts with `-100` for supergroups)
4. Periodic task is running (check scheduler logs)

### Type checking errors

**Fix:**
```bash
# Run mypy to see specific errors
mypy bot/

# Common issues:
# - Missing type hints → add them
# - Optional types → use `Type | None` or `Optional[Type]`
# - Async functions → return type should be `Coroutine[...]` or use `async def`
```

## Additional Resources

- [aiogram 3.x Documentation](https://docs.aiogram.dev/)
- [SQLAlchemy 2.0 Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [APScheduler Guide](https://apscheduler.readthedocs.io/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)

## Support

For questions or issues:
1. Check this quickstart guide
2. Review `/specs/main/` documentation
3. Check constitution principles in `.specify/memory/constitution.md`
4. Contact team lead or create issue in repository

## Next Steps

After basic setup:
1. Review data model in `specs/main/data-model.md`
2. Study handler contracts in `specs/main/contracts/`
3. Implement services layer (business logic)
4. Add tests for critical flows
5. Configure monitoring and alerts
6. Plan production deployment

---

**Last Updated**: 2025-11-22  
**Version**: 1.0.0

