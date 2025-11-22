# Implementation Plan: [FEATURE]

**Branch**: `[###-feature-name]` | **Date**: [DATE] | **Spec**: [link]
**Input**: Feature specification from `/specs/[###-feature-name]/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.12.3 (per constitution)  
**Primary Dependencies**: aiogram 3.13.1, SQLAlchemy (async), Alembic, python-dotenv  
**Storage**: PostgreSQL with async SQLAlchemy ORM  
**Testing**: pytest with pytest-asyncio (if tests required)  
**Target Platform**: Linux/Windows server (Python async runtime)
**Project Type**: [single/web/mobile - determines source structure]  
**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]  
**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]  
**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Verify compliance with `.specify/memory/constitution.md` principles:

- [ ] **Tech Stack**: Uses Python 3.12.3, aiogram 3.13.1, PostgreSQL, SQLAlchemy (async), Alembic
- [ ] **Clean Architecture**: Clear separation between models/, services/, handlers/ - no circular dependencies
- [ ] **Code Quality**: Type hints present, all I/O is async/await, error handling explicit, PEP8 compliant
- [ ] **Security**: All secrets loaded from .env, no hardcoded credentials
- [ ] **Scalability**: Uses asyncio, connection pooling configured, no blocking calls
- [ ] **Documentation**: Docstrings for public interfaces, complex logic explained

*Mark as [x] when verified. Document any violations in Complexity Tracking section with justification.*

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
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# Telegram Bot Project Structure (Clean Architecture)
bot/
├── models/          # SQLAlchemy ORM models, database schemas
├── services/        # Business logic, domain rules, orchestration
├── handlers/        # Message/command handlers for user interactions
├── routers/         # Bot router configuration
├── middlewares/     # Custom aiogram middlewares (if needed)
├── utils/           # Helper functions, validators, formatters
└── config.py        # Environment configuration loader

alembic/
├── versions/        # Database migration files
└── env.py

tests/ (optional)
├── unit/            # Unit tests for services and utilities
├── integration/     # Tests with test database
└── contract/        # Handler input/output tests

.env                 # Environment variables (NEVER commit)
.env.example         # Template for required env vars
requirements.txt     # Pinned dependencies
```

**Structure Decision**: Clean architecture with strict layer separation per 
Constitution Principle II. Handlers depend on services, services depend on models. 
No reverse dependencies allowed.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
