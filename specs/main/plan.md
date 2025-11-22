# Implementation Plan: Telegram Subscription Bot

**Branch**: `001-telegram-subscription-bot` | **Date**: 2025-11-22 | **Spec**: [001-telegram-subscription-bot/spec.md](../.specify/specs/001-telegram-subscription-bot/spec.md)
**Input**: Feature specification from `.specify/specs/001-telegram-subscription-bot/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build a Telegram bot that sells subscriptions to a private channel "Я иду от $100 к миллиарду по Исламу — без харама, открыто". The bot handles payment processing (card with recurring and crypto one-time via lava.top), automatic channel access management, subscription expiration monitoring with timed reminders, partner referral program with 20% commission, and admin panel for broadcasts, statistics, and manual subscription activation. System uses async Python 3.12.3 with aiogram 3.13.1, PostgreSQL with SQLAlchemy, and APScheduler for periodic tasks.

## Technical Context

**Language/Version**: Python 3.12.3 (per constitution)  
**Primary Dependencies**: aiogram 3.13.1, SQLAlchemy (async), Alembic, pydantic-settings, APScheduler, asyncpg  
**Storage**: PostgreSQL with async SQLAlchemy ORM  
**Payment Integration**: lava.top API (card recurring + crypto one-time)  
**Configuration**: .env with pydantic-settings for environment management  
**Scheduler**: APScheduler for recurring tasks (subscription checks every 5 minutes, reminder notifications)  
**Testing**: pytest with pytest-asyncio (optional, recommended for payment logic)  
**Target Platform**: Linux/Windows server (Python async runtime)  
**Project Type**: Single async application (bot server)  
**Performance Goals**: 
  - Handle 100 concurrent users without degradation (per constitution)
  - Bot response time <2 seconds (per SC-009)
  - Recurring payment processing within 5 minutes of webhook (per SC-002)
  - Channel access removal within 15 minutes of expiration (per SC-003)
**Constraints**: 
  - Telegram Bot API rate limits for batch operations
  - Payment webhook delivery timing (best-effort from lava.top)
  - Database connection pooling for concurrent async operations
  - Periodic task overlap prevention (5-minute intervals)
**Scale/Scope**: 
  - Expected user base: Thousands of subscribers
  - Single private channel management
  - Three subscription tiers (1, 6, 12 months)
  - Partner program with 20% commission structure
  - Admin operations (broadcasts, statistics, manual activations)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verify compliance with `.specify/memory/constitution.md` principles:

- [x] **Tech Stack**: Uses Python 3.12.3, aiogram 3.13.1, PostgreSQL, SQLAlchemy (async), Alembic, pydantic-settings
- [x] **Clean Architecture**: Clear separation between models/ (SQLAlchemy), services/ (business logic), handlers/ (bot commands), routers/ - no circular dependencies
- [x] **Code Quality**: Type hints required on all functions, all I/O is async/await (database, payment webhooks, bot handlers), explicit error handling for external calls, PEP8 compliant with black/ruff
- [x] **Security**: All secrets (BOT_TOKEN, DATABASE_URL, ADMIN_IDS, PAYMENT_API_KEY) loaded from .env, no hardcoded credentials
- [x] **Scalability**: Uses asyncio throughout, PostgreSQL connection pooling via SQLAlchemy async engine, APScheduler configured for non-blocking periodic tasks
- [x] **Documentation**: Docstrings required for services and complex business logic (payment processing, partner commission calculation, subscription state transitions)

*Initial check passed. Will re-verify after Phase 1 design artifacts are generated.*

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
islam_c1/
├── bot/
│   ├── __init__.py
│   ├── main.py                    # Application entry point, bot initialization
│   ├── config.py                  # Environment configuration with pydantic-settings
│   ├── models/                    # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── user.py               # User, status enum
│   │   ├── subscription.py       # Subscription, Tariff
│   │   ├── payment.py            # Payment transactions
│   │   ├── partner.py            # Partner, Referral
│   │   ├── withdrawal.py         # PartnerWithdrawal
│   │   ├── activation.py         # ActivationLink
│   │   └── broadcast.py          # Broadcast
│   ├── services/                  # Business logic layer
│   │   ├── __init__.py
│   │   ├── subscription_service.py   # Subscription creation, expiration logic
│   │   ├── payment_service.py        # Payment webhook handling, lava.top integration
│   │   ├── partner_service.py        # Commission calculation, withdrawal processing
│   │   ├── channel_service.py        # Channel access control (invite, kick)
│   │   ├── notification_service.py   # Reminder scheduling and sending
│   │   └── admin_service.py          # Broadcast, statistics, activation links
│   ├── handlers/                  # Bot command and message handlers
│   │   ├── __init__.py
│   │   ├── start.py              # /start command, pricing flow
│   │   ├── subscription.py       # "Моя подписка" menu handler
│   │   ├── payment.py            # Payment callback handlers
│   │   ├── partner.py            # /partner command, partner dashboard
│   │   ├── admin.py              # /admin command, admin panel
│   │   └── menu.py               # Main menu navigation
│   ├── routers/                   # aiogram Router configuration
│   │   ├── __init__.py
│   │   ├── user_router.py        # User-facing command routes
│   │   ├── payment_router.py     # Payment webhook routes
│   │   ├── partner_router.py     # Partner program routes
│   │   └── admin_router.py       # Admin panel routes
│   ├── middlewares/               # Custom middlewares
│   │   ├── __init__.py
│   │   ├── auth.py               # User authentication, status check
│   │   └── admin_check.py        # Admin authorization middleware
│   ├── schedulers/                # APScheduler tasks
│   │   ├── __init__.py
│   │   ├── expiration_checker.py # Periodic subscription expiration task (every 5 min)
│   │   └── reminder_sender.py    # Scheduled reminder notifications
│   └── utils/                     # Helper functions
│       ├── __init__.py
│       ├── validators.py         # Input validation helpers
│       ├── formatters.py         # Message formatting utilities
│       └── database.py           # Database session management, engine setup
├── alembic/
│   ├── versions/                  # Migration files (auto-generated)
│   ├── env.py                     # Alembic environment config
│   └── alembic.ini                # Alembic configuration
├── tests/ (optional)
│   ├── unit/
│   │   ├── test_subscription_service.py
│   │   ├── test_payment_service.py
│   │   └── test_partner_service.py
│   ├── integration/
│   │   └── test_database_queries.py
│   └── contract/
│       └── test_handler_flows.py
├── .env                           # Environment variables (NEVER commit)
├── .env.example                   # Template with required env vars
├── requirements.txt               # Pinned dependencies
├── .gitignore
└── README.md
```

**Structure Decision**: Clean architecture with strict layer separation per Constitution Principle II. 
- Handlers depend on services (call business logic)
- Services depend on models (query database via ORM)
- No reverse dependencies allowed (models/services never import handlers)
- Routers organize handlers by domain (user, admin, partner, payment)
- Schedulers run independently via APScheduler, call services for business logic

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations found. All design artifacts comply with constitution principles.

## Post-Design Constitution Re-Check

**Date**: 2025-11-22  
**Artifacts Reviewed**: research.md, data-model.md, contracts/, quickstart.md

### Verification Results

- [x] **Tech Stack Compliance**: All designs use Python 3.12.3, aiogram 3.13.1, PostgreSQL async, SQLAlchemy, Alembic, pydantic-settings
  - research.md documents proper async patterns
  - data-model.md uses SQLAlchemy 2.0 async with type hints
  - contracts specify async handlers throughout
  
- [x] **Clean Architecture**: Clear layer separation maintained
  - data-model.md: Pure data models with no business logic
  - contracts: Handlers call services, services call models
  - No circular dependencies in design
  - Project structure in plan.md enforces separation

- [x] **Code Quality Standards**: Design enforces quality
  - data-model.md: All models use Mapped[] with type hints
  - contracts: All handlers specify input/output types
  - research.md: Documents async/await patterns for all I/O
  - quickstart.md: Includes linting steps (black, ruff, mypy)

- [x] **Security First**: Secrets management designed correctly
  - config.py uses pydantic-settings for .env loading
  - quickstart.md documents all secrets in .env (never hardcoded)
  - Payment webhooks use HMAC signature verification
  - Admin authorization checks telegram_id against config

- [x] **Scalability**: Async concurrency throughout
  - research.md: Connection pooling configured (pool_size=20)
  - data-model.md: All queries use async SQLAlchemy
  - contracts: All handlers are async
  - Scheduled tasks use AsyncIOScheduler (non-blocking)

- [x] **Documentation**: Design artifacts provide clear documentation
  - data-model.md: Entity relationships, validation rules, indexes documented
  - contracts: Each handler has input/output/side-effects/errors
  - research.md: Technical decisions with rationale
  - quickstart.md: Complete setup and troubleshooting guide

### Summary

**PASS**: All design artifacts comply with constitution principles. No violations require justification. Implementation can proceed following these design documents.
