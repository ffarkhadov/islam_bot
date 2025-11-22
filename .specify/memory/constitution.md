<!--
SYNC IMPACT REPORT
==================
Version Change: Initial → 1.0.0
Change Type: MINOR (Initial constitution establishment)
Date: 2025-11-22

New Principles Added:
  I. Tech Stack Compliance
  II. Clean Architecture
  III. Code Quality Standards (NON-NEGOTIABLE)
  IV. Security First
  V. Scalability & Concurrency
  VI. Documentation Excellence

New Sections Added:
  - Development Workflow
  - Testing Requirements

Templates Status:
  ✅ plan-template.md - Constitution Check section already in place
  ✅ spec-template.md - Requirements section compatible
  ✅ tasks-template.md - Phase structure aligns with principles
  ⚠️  Templates should be reviewed to ensure Python/async patterns are mentioned

Follow-up TODOs:
  - None (all placeholders filled)

Rationale for Version 1.0.0:
  Initial ratification of project constitution for Telegram bot development.
  Establishes foundational principles for Python 3.12+, aiogram 3.13+, PostgreSQL,
  and async-first architecture.
-->

# Telegram Bot Project Constitution

## Core Principles

### I. Tech Stack Compliance

The project MUST adhere to the following technology stack with NO exceptions unless explicitly amended through governance process:

- **Python**: Version 3.12.3 (strict)
- **Bot Framework**: aiogram 3.13.1 (or compatible 3.13.x patch version)
- **Database**: PostgreSQL with SQLAlchemy (async mode ONLY)
- **Migrations**: Alembic for all database schema changes
- **Dependency Management**: Requirements must be pinned with exact versions

**Rationale**: Version consistency prevents "works on my machine" issues, ensures team alignment, and enables reproducible deployments. Async SQLAlchemy is mandatory for concurrency requirements.

### II. Clean Architecture

Code MUST be organized into clearly separated layers with unidirectional dependencies:

- **Database Layer** (`models/`): SQLAlchemy ORM models, database schemas
- **Business Logic Layer** (`services/`): Domain logic, business rules, orchestration
- **Presentation Layer** (`handlers/`, `routers/`): Bot message handlers, command routers, user interaction
- **NO** direct database access from handlers
- **NO** business logic in models
- Services MUST NOT import from handlers/routers

**Rationale**: Separation of concerns enables independent testing, easier refactoring, and clearer code ownership. Business logic becomes reusable across different interfaces.

### III. Code Quality Standards (NON-NEGOTIABLE)

All code MUST meet these quality gates before merge:

- **Type Hints**: Every function signature, class attribute, and return type MUST be typed using `typing` module
- **Async/Await**: ALL I/O operations (database, network, file) MUST use `async`/`await` - no blocking calls
- **Error Handling**: Every external interaction (DB queries, API calls) MUST have explicit try/except with proper error types
- **PEP8 Compliance**: Code MUST pass `black` formatting and `ruff` linting with project configuration
- **Imports**: MUST be organized (stdlib, third-party, local) and sorted with `isort`

**Enforcement**: CI/CD pipeline MUST fail on violations. No manual overrides permitted.

**Rationale**: Type safety catches bugs at development time. Async consistency prevents thread-blocking. Explicit error handling makes failure modes visible and manageable. Consistent formatting reduces cognitive load.

### IV. Security First

Security MUST be baked into every layer, not added as afterthought:

- **Secrets Management**: ALL sensitive data (bot tokens, database URLs, API keys, admin user IDs) MUST be loaded from `.env` file
- **NO** hardcoded credentials, tokens, or IDs in source code (including comments or docstrings)
- **Environment Variables**: Use `python-dotenv` or equivalent; `.env` MUST be in `.gitignore`
- **Input Validation**: ALL user inputs MUST be validated before processing
- **SQL Injection Prevention**: ONLY use SQLAlchemy ORM or parameterized queries - no string concatenation
- **Admin Authorization**: Admin commands MUST verify user ID against whitelist

**Rationale**: One leaked token can compromise entire system. Environment-based secrets enable secure CI/CD and production deployment without code changes.

### V. Scalability & Concurrency

System MUST be designed for high concurrency from day one:

- **Asyncio First**: Leverage asyncio for concurrent request handling
- **Connection Pooling**: Database connections MUST use connection pooling (SQLAlchemy engine configuration)
- **Non-Blocking I/O**: No synchronous database drivers or blocking HTTP libraries
- **Stateless Handlers**: Handlers MUST NOT rely on shared mutable state (use database or caching layer)
- **Resource Limits**: Configure appropriate timeouts for database queries and external API calls

**Performance Target**: Bot MUST handle at least 100 concurrent users without degradation.

**Rationale**: Telegram bots can receive bursts of messages. Async architecture enables handling thousands of requests with minimal resources. Blocking calls create bottlenecks.

### VI. Documentation Excellence

Code MUST be self-documenting with strategic comments:

- **Docstrings**: REQUIRED for all public functions/classes (use Google or NumPy style)
- **Complex Logic**: Business rules (especially recurring payments, state machines, multi-step flows) MUST have explanatory comments
- **Type Hints as Documentation**: Function signatures serve as primary interface documentation
- **Module-Level Docs**: Each module MUST have docstring explaining its purpose
- **NO** obvious comments (e.g., `# Increment counter` for `counter += 1`)
- **README**: MUST include setup instructions, environment variables, and quickstart

**Rationale**: Future developers (including yourself in 3 months) need to understand intent quickly. Good types + docstrings reduce need for external documentation.

## Development Workflow

### Pre-Commit Requirements

Before committing, developer MUST:

1. Run `black .` and `isort .` for formatting
2. Run `ruff check .` for linting (all errors resolved)
3. Run `mypy .` for type checking (no errors)
4. Ensure all modified files have proper type hints
5. Update docstrings if function behavior changed

### Code Review Gates

Pull requests MUST:

- Pass all CI checks (linting, type checking, tests if present)
- Have no TODOs or FIXMEs unless tracked in issue tracker
- Include migration files for database schema changes
- Update `.env.example` if new environment variables added
- Demonstrate manual testing for user-facing features

## Testing Requirements

### Test Philosophy

Tests are OPTIONAL but RECOMMENDED for:

- Complex business logic (payment calculations, state transitions)
- Data transformation functions
- Critical security flows (admin authorization)

When tests are written:

- Use `pytest` with `pytest-asyncio` for async test support
- Mock external dependencies (database, Telegram API)
- Tests MUST be independent and parallelizable

### Test Types (if implemented)

- **Unit Tests**: Services and utility functions (`tests/unit/`)
- **Integration Tests**: Database interactions with test DB (`tests/integration/`)
- **Contract Tests**: Handler inputs/outputs (`tests/contract/`)

## Governance

### Amendment Process

This constitution supersedes all informal practices. To amend:

1. Proposed change MUST be documented with rationale
2. Team review and approval required
3. Version bump per semantic versioning:
   - **MAJOR**: Removing/redefining core principles (e.g., switching from async to sync)
   - **MINOR**: Adding new principles or sections
   - **PATCH**: Clarifications, typo fixes, wording improvements
4. All dependent documentation MUST be updated (templates, README)

### Compliance

- All code reviews MUST verify constitutional compliance
- Complexity that violates principles (e.g., using non-async library) MUST be justified in writing
- Justifications tracked in implementation plans (see `plan-template.md` Complexity Tracking section)

### Living Document

This constitution evolves with the project. Use `.specify/memory/constitution.md` as the single source of truth for development standards.

**Version**: 1.0.0 | **Ratified**: 2025-11-22 | **Last Amended**: 2025-11-22
