# Telegram Subscription Bot

A Telegram bot that manages paid subscriptions to a private channel with automatic payment processing, recurring billing, partner referral program, and admin panel.

## Features

- 💳 **Payment Processing**: Card (recurring) and crypto (one-time) payments via lava.top
- 🔄 **Recurring Billing**: Automatic subscription renewals with grace period handling
- 👥 **Partner Program**: 20% commission referral system with withdrawal management
- 🔒 **Channel Access Control**: Automatic invite link generation and expiration management
- 📊 **Admin Panel**: Broadcasting, statistics, manual activation links, and withdrawal approvals
- ⏰ **Smart Reminders**: Automated expiration notifications (1 hour and 24 hours after expiry)
- 🔔 **Scheduled Tasks**: Periodic subscription checks every 5 minutes

## Tech Stack

- **Language**: Python 3.12.3
- **Framework**: aiogram 3.13.1
- **Database**: PostgreSQL with SQLAlchemy (async)
- **Migrations**: Alembic
- **Scheduler**: APScheduler
- **Configuration**: pydantic-settings with .env

## Quick Start

### Prerequisites

- Python 3.12.3
- PostgreSQL 15+
- Telegram Bot Token (from @BotFather)
- lava.top API credentials
- Private Telegram Channel (with bot as admin)

### Installation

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

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Initialize database
createdb telegram_bot
alembic upgrade head

# Seed tariffs
python -m bot.scripts.seed_tariffs

# Run bot
python -m bot.main
```

### Configuration

See `.env.example` for all required environment variables:

- `BOT_TOKEN`: Telegram Bot API token
- `ADMIN_IDS`: Comma-separated Telegram IDs of administrators
- `DATABASE_URL`: PostgreSQL connection string
- `LAVA_API_KEY`, `LAVA_API_SECRET`, `LAVA_WEBHOOK_SECRET`: Payment provider credentials
- `PRIVATE_CHANNEL_ID`: Target channel ID (e.g., `-1001234567890`)
- `PARTNER_COMMISSION_RATE`: Commission rate (default: 0.20 for 20%)

## Project Structure

```
islam_c1/
├── bot/
│   ├── main.py              # Application entry point
│   ├── config.py            # Environment configuration
│   ├── models/              # SQLAlchemy ORM models
│   ├── services/            # Business logic layer
│   ├── handlers/            # Bot command handlers
│   ├── routers/             # Router configuration
│   ├── middlewares/         # Custom middlewares
│   ├── schedulers/          # Periodic tasks
│   ├── utils/               # Helper functions
│   └── scripts/             # Database seeding scripts
├── alembic/                 # Database migrations
├── tests/                   # Test suite
├── specs/main/              # Design documentation
│   ├── plan.md             # Technical plan
│   ├── data-model.md       # Database schema
│   ├── research.md         # Technical decisions
│   ├── quickstart.md       # Setup guide
│   ├── tasks.md            # Implementation tasks
│   └── contracts/          # API contracts
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
└── README.md               # This file
```

## Documentation

Detailed documentation is available in `specs/main/`:

- **[plan.md](specs/main/plan.md)**: Technical architecture and project structure
- **[data-model.md](specs/main/data-model.md)**: Database schema and entity relationships
- **[research.md](specs/main/research.md)**: Technical decisions and best practices
- **[quickstart.md](specs/main/quickstart.md)**: Complete setup and deployment guide
- **[tasks.md](specs/main/tasks.md)**: Implementation task breakdown (89 tasks)
- **[contracts/](specs/main/contracts/)**: Handler contracts and API specifications

## User Stories

### 1. New User Subscription Purchase (P1 - MVP)
User discovers bot → views pricing → purchases subscription → gains immediate channel access

### 2. Recurring Payment Processing (P1)
System automatically processes recurring payments → extends subscription → notifies user

### 3. Subscription Expiration Management (P1)
System monitors expirations → removes users from channel → sends timely reminders

### 4. Partner Program Participation (P2)
Users become partners → receive referral codes → earn 20% commission → request payouts

### 5. Admin Channel Management (P2)
Admins broadcast messages → view statistics → generate activation links → manage withdrawals

### 6. Main Menu Navigation (P3)
Users navigate via main menu → check subscription status → access help → view pricing

## Development

### Code Quality

```bash
# Format code
black .
isort .

# Check linting
ruff check .
mypy .

# Run tests
pytest
```

### Database Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Testing Webhooks Locally

Use ngrok to expose local server:

```bash
ngrok http 8080
# Configure webhook URL in lava.top dashboard
```

## Deployment

See [specs/main/quickstart.md](specs/main/quickstart.md) for detailed deployment instructions including:

- systemd service configuration
- Docker deployment
- Production checklist
- Monitoring setup

## Architecture Principles

This project follows strict clean architecture principles (see `.specify/memory/constitution.md`):

- ✅ Type hints on all functions
- ✅ Async/await for all I/O operations
- ✅ Clear layer separation (models → services → handlers)
- ✅ No circular dependencies
- ✅ Secrets in .env (never hardcoded)
- ✅ Connection pooling for database
- ✅ Idempotent webhook processing

## Success Metrics

- **SC-001**: Purchase flow completes in <3 minutes
- **SC-002**: Recurring payments processed within 5 minutes
- **SC-003**: Channel access revoked within 15 minutes of expiration
- **SC-004**: Reminders sent at exact scheduled times
- **SC-005**: Commission credited within 1 minute of payment
- **SC-006**: Broadcasts reach 95% of recipients within 10 minutes
- **SC-007**: Activation links work immediately
- **SC-008**: 99.9% financial accuracy (no duplicate subscriptions)
- **SC-009**: Bot response time <2 seconds
- **SC-010**: Zero unauthorized channel access

## License

[Specify license]

## Support

For questions or issues:
1. Check documentation in `specs/main/`
2. Review constitution principles in `.specify/memory/constitution.md`
3. Contact team lead or create issue

---

**Version**: 1.0.0  
**Last Updated**: 2025-11-22  
**Feature Branch**: 001-telegram-subscription-bot

