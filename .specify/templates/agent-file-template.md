# [PROJECT NAME] Development Guidelines

Auto-generated from all feature plans. Last updated: [DATE]

## Active Technologies

- **Language**: Python 3.12.3
- **Framework**: aiogram 3.13.1 (Telegram Bot API)
- **Database**: PostgreSQL with SQLAlchemy (async mode)
- **Migrations**: Alembic
- **Code Quality**: black, ruff, isort, mypy
- **Environment**: python-dotenv for .env management

## Project Structure

```text
bot/
├── models/          # SQLAlchemy ORM models (database layer)
├── services/        # Business logic (service layer)
├── handlers/        # Message/command handlers (presentation layer)
├── routers/         # Bot router configuration
├── middlewares/     # Custom middlewares
├── utils/           # Helper functions
└── config.py        # Environment configuration

alembic/
└── versions/        # Database migrations

tests/
├── unit/            # Service and utility tests
├── integration/     # Database integration tests
└── contract/        # Handler input/output tests
```

## Commands

[ONLY COMMANDS FOR ACTIVE TECHNOLOGIES]

## Code Style

### Python Standards (Per Constitution)

- **Type Hints**: REQUIRED on all function signatures, class attributes, return types
- **Async/Await**: ALL I/O operations MUST be async (no blocking calls)
- **Error Handling**: Explicit try/except blocks for external interactions
- **Formatting**: Use black (line length 88) and isort for imports
- **Linting**: ruff with default configuration
- **Type Checking**: mypy in strict mode
- **Docstrings**: Google or NumPy style for all public functions/classes
- **Imports Order**: stdlib → third-party → local (isort enforced)

### Pre-Commit Checklist

```bash
black bot/ tests/
isort bot/ tests/
ruff check bot/ tests/
mypy bot/
```

## Recent Changes

[LAST 3 FEATURES AND WHAT THEY ADDED]

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->
