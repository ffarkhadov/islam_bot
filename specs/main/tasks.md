# Implementation Tasks: Telegram Subscription Bot

**Feature**: 001-telegram-subscription-bot  
**Generated**: 2025-11-22  
**Source Specification**: [spec.md](../.specify/specs/001-telegram-subscription-bot/spec.md)

## Overview

This document provides a dependency-ordered, actionable task list for implementing the Telegram Subscription Bot. Tasks are organized by user story to enable independent implementation and testing of each feature increment.

**Total Phases**: 9  
**Total Tasks**: 89  
**Parallel Opportunities**: 45 tasks marked [P]  
**MVP Scope**: Phase 3 (User Story 1) - 15 tasks

## Implementation Strategy

### Phased Delivery Approach

1. **Phase 1: Setup** - Project initialization and tooling (7 tasks)
2. **Phase 2: Foundational** - Shared infrastructure blocking all user stories (12 tasks)
3. **Phase 3: User Story 1 (P1)** - New User Subscription Purchase - **MVP** (15 tasks)
4. **Phase 4: User Story 2 (P1)** - Recurring Payment Processing (8 tasks)
5. **Phase 5: User Story 3 (P1)** - Subscription Expiration Management (9 tasks)
6. **Phase 6: User Story 4 (P2)** - Partner Program Participation (13 tasks)
7. **Phase 7: User Story 5 (P2)** - Admin Channel Management (18 tasks)
8. **Phase 8: User Story 6 (P3)** - Main Menu Navigation and Help (5 tasks)
9. **Phase 9: Polish** - Cross-cutting concerns and production readiness (2 tasks)

### Task Format Legend

```
- [ ] [T001] Task description with file path
- [ ] [T002] [P] Parallelizable task with file path
- [ ] [T003] [US1] User Story 1 task with file path
- [ ] [T004] [P] [US1] Parallelizable User Story 1 task with file path
```

**Markers**:
- `[Txxx]`: Sequential task ID
- `[P]`: Can be executed in parallel with other [P] tasks (no dependencies)
- `[USx]`: Belongs to User Story x
- File paths are explicit for each task

---

## Phase 1: Setup (Project Initialization)

**Goal**: Initialize project structure, configure development environment, and set up dependency management.

**Duration Estimate**: 1-2 hours

### Tasks

- [X] T001 Create project directory structure per plan.md (bot/, bot/models/, bot/services/, bot/handlers/, bot/routers/, bot/middlewares/, bot/schedulers/, bot/utils/, alembic/, tests/)
- [X] T002 Create requirements.txt with pinned dependencies: aiogram==3.13.1, sqlalchemy[asyncio], asyncpg, alembic, pydantic-settings, apscheduler, python-dotenv, black, ruff, mypy, pytest, pytest-asyncio
- [X] T003 Create .gitignore file with patterns for .env, __pycache__, *.pyc, venv/, .venv/, alembic/versions/*.pyc, logs/, .mypy_cache/
- [X] T004 Create .env.example template with all required environment variables (BOT_TOKEN, DATABASE_URL, ADMIN_IDS, LAVA_API_KEY, LAVA_API_SECRET, LAVA_WEBHOOK_SECRET, PRIVATE_CHANNEL_ID, PARTNER_COMMISSION_RATE, WELCOME_VIDEO_FILE_ID, EXPIRATION_REMINDER_VIDEO_FILE_ID)
- [X] T005 Create README.md with project description, setup instructions, and links to design documents in specs/main/
- [X] T006 Initialize git repository and create initial commit with project structure
- [ ] T007 Create virtual environment and install dependencies: python -m venv venv && pip install -r requirements.txt

**Completion Criteria**: Project structure exists, dependencies installed, .env.example documented.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Goal**: Implement shared infrastructure required by all user stories (database, configuration, models, core utilities).

**Duration Estimate**: 4-6 hours

**Dependencies**: Phase 1 must be complete.

### Tasks

- [X] T008 Create bot/config.py with pydantic-settings BaseSettings class loading all environment variables from .env with type validation
- [X] T009 Create bot/utils/database.py with create_async_engine (pool_size=20, max_overflow=10), async_sessionmaker, and get_session() async context manager
- [X] T010 [P] Create bot/models/__init__.py importing Base and all model classes
- [X] T011 [P] Create bot/models/user.py with User SQLAlchemy model (id, telegram_id, username, status enum, subscription_end_at, payment_profile_id, created_at, updated_at) with indexes per data-model.md
- [X] T012 [P] Create bot/models/subscription.py with Tariff model (id, name, duration_months, price_rub, is_active) and Subscription model (id, user_id FK, tariff_id FK, start_date, end_date, payment_method enum, is_recurring) with relationships
- [X] T013 [P] Create bot/models/payment.py with Payment model (id, idempotency_key unique, user_id FK, subscription_id FK, amount_rub, payment_method, payment_profile_id, status enum, referral_code, partner_commission_rub, created_at, completed_at) with indexes
- [X] T014 [P] Create bot/models/partner.py with Partner model (id, user_id FK unique, referral_code unique, total_referrals, total_earned_rub, available_balance_rub, created_at) and Referral model (id, partner_id FK, referred_user_id FK, subscription_id FK, commission_rub, commission_rate, created_at)
- [X] T015 [P] Create bot/models/withdrawal.py with PartnerWithdrawal model (id, partner_id FK, amount_rub, payment_details text, status enum, admin_notes, created_at, processed_at, processed_by_admin_id)
- [X] T016 [P] Create bot/models/activation.py with ActivationLink model (id, code unique, max_activations, current_activations, duration_months, created_by_admin_id, expiry_date, created_at)
- [X] T017 [P] Create bot/models/broadcast.py with Broadcast model (id, message_text, media_file_id, target_segment enum, status enum, scheduled_time, sent_at, recipient_count, created_by_admin_id, created_at)
- [X] T018 Configure alembic/env.py for async SQLAlchemy with target_metadata = Base.metadata and run_async wrapper
- [ ] T019 Generate initial alembic migration: alembic revision --autogenerate -m "Initial schema with all models" and verify migration file includes all tables, constraints, and indexes from data-model.md

**Completion Criteria**: All models defined with type hints, database engine configured, alembic migration ready to apply.

---

## Phase 3: User Story 1 - New User Subscription Purchase (P1) 💰 **MVP**

**User Story**: A new user discovers the bot, views pricing options, purchases a subscription, and gains immediate access to the exclusive private channel.

**Independent Test**: Send /start to bot → select pricing tier → complete payment with card → verify automatic channel access granted with correct expiration date.

**Duration Estimate**: 6-8 hours

**Dependencies**: Phase 2 must be complete.

### Tasks

- [ ] T020 [US1] Apply alembic migration to create database schema: alembic upgrade head
- [X] T021 [US1] Create database seed script bot/scripts/seed_tariffs.py to insert 3 tariff records (1 month - 1500 rub, 6 months - 8000 rub, 12 months - 10000 rub)
- [X] T022 [P] [US1] Create bot/services/subscription_service.py with async get_user_by_telegram_id(session, telegram_id) -> User | None function
- [X] T023 [P] [US1] Add async create_or_get_user(session, telegram_id, username) -> User function to bot/services/subscription_service.py
- [X] T024 [P] [US1] Add async get_all_active_tariffs(session) -> list[Tariff] function to bot/services/subscription_service.py
- [X] T025 [P] [US1] Add async get_tariff_by_id(session, tariff_id) -> Tariff | None function to bot/services/subscription_service.py
- [X] T026 [P] [US1] Create bot/services/payment_service.py with async create_payment_order_lava(user_id, tariff, payment_method, referral_code) -> dict function that calls lava.top API and returns payment URL
- [X] T027 [P] [US1] Add async process_successful_payment(session, webhook_data) -> bool function to bot/services/payment_service.py implementing idempotency check, Payment creation, Subscription creation, User status update per payment-handlers.yaml contract
- [X] T028 [P] [US1] Create bot/services/channel_service.py with async grant_channel_access(bot, user_id, channel_id) -> str function that generates single-use invite link via createChatInviteLink(member_limit=1)
- [X] T029 [P] [US1] Create bot/handlers/start.py with async /start command handler that creates user if not exists, checks for referral parameter, displays welcome video + pricing keyboard per user-commands.yaml contract
- [X] T030 [P] [US1] Create bot/handlers/payment.py with async callback handler for "buy:tariff:{duration_months}" that displays payment method selection keyboard per user-commands.yaml contract
- [X] T031 [P] [US1] Add async callback handler for "payment:card:{tariff_id}" to bot/handlers/payment.py that creates lava.top payment order and sends payment URL per payment-handlers.yaml contract
- [X] T032 [P] [US1] Add async callback handler for "payment:crypto:{tariff_id}" to bot/handlers/payment.py that creates lava.top crypto payment order per payment-handlers.yaml contract
- [X] T033 [US1] Create bot/routers/payment_router.py with webhook endpoint POST /webhooks/lava/payment that verifies HMAC signature, calls process_successful_payment, grants channel access, sends notification per payment-handlers.yaml contract
- [X] T034 [US1] Create bot/main.py with aiogram Bot and Dispatcher initialization, register all routers, start polling, and graceful shutdown handling

**Acceptance Criteria**:
- ✅ /start displays welcome video with 3 pricing buttons
- ✅ Selecting tariff shows "Card (recurring)" and "Crypto (one-time)" options
- ✅ Card payment creates order with payment_profile_id stored
- ✅ Successful payment webhook creates subscription, grants channel access
- ✅ User receives notification with channel invite link (member_limit=1)
- ✅ User status becomes "active" with subscription_end_at set correctly
- ✅ Idempotency: duplicate webhooks don't create multiple subscriptions

**Parallel Execution Example**: T022-T028 can run simultaneously (different services), T029-T033 can run after services complete.

---

## Phase 4: User Story 2 - Recurring Payment Processing (P1)

**User Story**: The system automatically processes recurring subscription payments via saved payment profiles, extends subscription access, and notifies users of renewal status.

**Independent Test**: Set up test subscription with short duration → wait for payment provider webhook → verify subscription extension and user notification.

**Duration Estimate**: 3-4 hours

**Dependencies**: Phase 3 must be complete (payment_service.py and webhook endpoint exist).

### Tasks

- [X] T035 [P] [US2] Add async extend_subscription(session, user, subscription, months) -> Subscription function to bot/services/subscription_service.py that extends end_date by duration
- [X] T036 [P] [US2] Add async handle_payment_failure(session, webhook_data) function to bot/services/payment_service.py that creates failed Payment record, sets user status to 'grace_period', schedules grace_period_end = now() + 3 days per payment-handlers.yaml
- [X] T037 [P] [US2] Create bot/services/notification_service.py with async send_renewal_success(bot, user, new_end_date) function that sends success notification per payment-handlers.yaml
- [X] T038 [P] [US2] Add async send_payment_failure(bot, user, failure_reason) function to bot/services/notification_service.py that sends grace period warning with "Update Card" button per payment-handlers.yaml
- [X] T039 [US2] Update bot/routers/payment_router.py webhook handler to handle event="payment.success" by calling extend_subscription + send_renewal_success
- [X] T040 [US2] Add webhook handler case for event="payment.failed" to bot/routers/payment_router.py that calls handle_payment_failure + send_payment_failure
- [X] T041 [US2] Create bot/schedulers/recurring_payment.py with APScheduler job that triggers 3 days before subscription_end_at, calls lava.top charge_recurring_payment API per scheduled-tasks.yaml
- [X] T042 [US2] Register recurring_payment scheduler job in bot/main.py with DateTrigger scheduling at subscription creation time

**Acceptance Criteria**:
- ✅ Recurring payment success webhook extends subscription_end_at by original period
- ✅ User receives "Subscription renewed" notification with new end date
- ✅ Payment failure webhook sets status='grace_period' with 3-day deadline
- ✅ User receives notification explaining grace period with card update link
- ✅ Idempotency maintained for renewal webhooks

**Parallel Execution Example**: T035-T038 can run in parallel, T039-T042 are sequential.

---

## Phase 5: User Story 3 - Subscription Expiration Management (P1)

**User Story**: System automatically monitors subscription status, removes expired users from channel, and sends timely reminders to encourage renewal.

**Independent Test**: Create subscription with immediate expiration → run periodic task manually → verify user removal from channel plus notification delivery.

**Duration Estimate**: 3-4 hours

**Dependencies**: Phase 3 must be complete (channel_service.py exists), Phase 4 recommended.

### Tasks

- [X] T043 [P] [US3] Add async revoke_channel_access(bot, user_id, channel_id) function to bot/services/channel_service.py that calls ban_chat_member + unban_chat_member per research.md
- [X] T044 [P] [US3] Add async send_expiration_reminder_1hour(bot, user, expiration_date) function to bot/services/notification_service.py with text per scheduled-tasks.yaml
- [X] T045 [P] [US3] Add async send_expiration_reminder_24hours(bot, user, expiration_date) function to bot/services/notification_service.py with video per scheduled-tasks.yaml
- [X] T046 [US3] Create bot/schedulers/expiration_checker.py with async check_subscription_expirations() function that queries users with status='active' AND subscription_end_at < now(), updates to 'expired', revokes channel access per scheduled-tasks.yaml
- [X] T047 [US3] Add grace period expiration logic to bot/schedulers/expiration_checker.py that queries status='grace_period' AND grace_period_end < now(), updates to 'expired', revokes access
- [X] T048 [US3] Add reminder scheduling to bot/schedulers/expiration_checker.py using APScheduler DateTrigger for 1 hour and 24 hours after expiration per scheduled-tasks.yaml
- [X] T049 [US3] Create bot/schedulers/reminder_sender.py with async send_scheduled_reminder(user_id, reminder_type) function that checks user status before sending
- [X] T050 [US3] Register expiration_checker in bot/main.py with APScheduler IntervalTrigger(minutes=5, max_instances=1) per scheduled-tasks.yaml
- [X] T051 [US3] Add cancellation logic to reminder scheduler: if user renews before reminder fires, cancel APScheduler job by job_id stored in database

**Acceptance Criteria**:
- ✅ Periodic task runs every 5 minutes without overlap (max_instances=1)
- ✅ Expired users status changes from 'active' to 'expired'
- ✅ Channel access revoked via ban+unban within 15 minutes of expiration
- ✅ First reminder sent exactly 1 hour after expiration
- ✅ Second reminder with video sent 24 hours after expiration
- ✅ Grace period users converted to 'expired' after 3 days
- ✅ Reminders cancelled if user renews subscription before firing

**Parallel Execution Example**: T043-T045 can run in parallel, T046-T051 are sequential.

---

## Phase 6: User Story 4 - Partner Program Participation (P2)

**User Story**: Users can become partners, receive unique referral codes, track earnings from referred subscriptions, and request payouts.

**Independent Test**: Send /partner command → generate referral link → have second user subscribe via that link → verify commission credit → submit withdrawal request.

**Duration Estimate**: 5-6 hours

**Dependencies**: Phase 3 must be complete (payment processing exists).

### Tasks

- [ ] T052 [P] [US4] Create bot/services/partner_service.py with async create_partner(session, user_id) -> Partner function that generates unique referral_code (UUID-based) and creates Partner record
- [ ] T053 [P] [US4] Add async get_partner_by_user_id(session, user_id) -> Partner | None function to bot/services/partner_service.py
- [ ] T054 [P] [US4] Add async get_partner_by_referral_code(session, code) -> Partner | None function to bot/services/partner_service.py
- [ ] T055 [P] [US4] Add async credit_partner_commission(session, payment, partner, commission_rate=0.20) function to bot/services/partner_service.py that creates Referral record, updates Partner balances, prevents self-referral per partner-handlers.yaml
- [ ] T056 [P] [US4] Add async create_withdrawal_request(session, partner_id, amount, payment_details) -> PartnerWithdrawal function to bot/services/partner_service.py with balance validation
- [ ] T057 [P] [US4] Create bot/handlers/partner.py with async /partner command handler that checks if user is partner, displays dashboard or registration prompt per partner-handlers.yaml
- [ ] T058 [P] [US4] Add async callback handler "partner:register" to bot/handlers/partner.py that creates Partner record and displays referral link per partner-handlers.yaml
- [ ] T059 [P] [US4] Add async callback handler "partner:link" to bot/handlers/partner.py that displays referral URL: https://t.me/{bot_username}?start={referral_code}
- [ ] T060 [P] [US4] Add async callback handler "partner:earnings" to bot/handlers/partner.py that queries Referral records and displays earnings history per partner-handlers.yaml
- [ ] T061 [US4] Add FSM-based withdrawal flow to bot/handlers/partner.py: "partner:withdraw" → WAITING_WITHDRAWAL_AMOUNT → WAITING_PAYMENT_DETAILS → create_withdrawal_request per partner-handlers.yaml
- [ ] T062 [US4] Update bot/handlers/start.py to detect referral parameter in /start command, extract partner code, store in session for attribution at payment per user-commands.yaml
- [ ] T063 [US4] Update bot/services/payment_service.py process_successful_payment to call credit_partner_commission when referral_code present in payment metadata per payment-handlers.yaml
- [ ] T064 [US4] Create bot/routers/partner_router.py and register all partner handlers, integrate into bot/main.py dispatcher

**Acceptance Criteria**:
- ✅ /partner displays "Become Partner" button for non-partners
- ✅ "Become Partner" creates Partner record with unique referral_code
- ✅ Partner dashboard shows balance, total referrals, total earned
- ✅ Referral link includes partner code: /start {referral_code}
- ✅ New user via referral link gets attributed to partner
- ✅ Payment completion credits 20% commission to partner balance
- ✅ Withdrawal request validates balance and creates PartnerWithdrawal record
- ✅ Self-referral attempts are blocked (partner_id != referred_user_id)

**Parallel Execution Example**: T052-T060 can run in parallel, T061-T064 are sequential dependencies.

---

## Phase 7: User Story 5 - Admin Channel Management (P2)

**User Story**: Administrators can broadcast messages to user segments, generate manual activation links, view statistics, and manage partner withdrawal requests.

**Independent Test**: Access /admin with authorized Telegram ID → create broadcast to specific segment → generate activation link with limited uses → approve withdrawal request.

**Duration Estimate**: 7-8 hours

**Dependencies**: Phase 3 (user/payment services), Phase 6 (partner services) must be complete.

### Tasks

- [ ] T065 [P] [US5] Create bot/middlewares/admin_check.py with async admin authorization middleware that checks user.telegram_id in config.admin_ids
- [ ] T066 [P] [US5] Create bot/services/admin_service.py with async get_bot_statistics(session) -> dict function querying user counts by status, payment totals, partner statistics per admin-handlers.yaml
- [ ] T067 [P] [US5] Add async get_users_by_segment(session, segment: BroadcastSegment) -> list[User] function to bot/services/admin_service.py per admin-handlers.yaml segments
- [ ] T068 [P] [US5] Add async create_broadcast(session, admin_id, message_text, media_file_id, segment, scheduled_time) -> Broadcast function to bot/services/admin_service.py
- [ ] T069 [P] [US5] Add async send_broadcast_messages(bot, broadcast_id) async function to bot/services/admin_service.py that iterates users with rate limiting (30 msg/sec), handles errors, updates recipient_count
- [ ] T070 [P] [US5] Add async create_activation_link(session, admin_id, duration_months, max_activations) -> ActivationLink function to bot/services/admin_service.py with UUID code generation
- [ ] T071 [P] [US5] Add async activate_subscription_by_code(session, user, code) -> bool function to bot/services/admin_service.py that validates code, increments usage, creates subscription
- [ ] T072 [P] [US5] Add async get_pending_withdrawals(session) -> list[PartnerWithdrawal] function to bot/services/admin_service.py
- [ ] T073 [P] [US5] Add async approve_withdrawal(session, withdrawal_id, admin_id) function to bot/services/admin_service.py with transaction: update status, deduct partner balance per admin-handlers.yaml
- [ ] T074 [P] [US5] Add async reject_withdrawal(session, withdrawal_id, admin_id, reason) function to bot/services/admin_service.py
- [ ] T075 [US5] Create bot/handlers/admin.py with async /admin command handler protected by admin_check middleware, displays admin panel per admin-handlers.yaml
- [ ] T076 [P] [US5] Add async callback handler "admin:stats" to bot/handlers/admin.py that calls get_bot_statistics and displays formatted dashboard
- [ ] T077 [US5] Add FSM-based broadcast flow to bot/handlers/admin.py: select segment → receive message → choose timing (now/scheduled) → send or schedule per admin-handlers.yaml
- [ ] T078 [US5] Add FSM-based activation link flow to bot/handlers/admin.py: select duration → enter max uses → generate link per admin-handlers.yaml
- [ ] T079 [US5] Add withdrawal management handlers to bot/handlers/admin.py: list pending → review details → approve/reject with FSM for rejection reason per admin-handlers.yaml
- [ ] T080 [US5] Update bot/handlers/payment.py to handle activation links: detect /start activation_{code} → validate code → activate subscription per payment-handlers.yaml
- [ ] T081 [US5] Create bot/schedulers/broadcast_scheduler.py with scheduled broadcast sender that checks Broadcast records with status='scheduled' and scheduled_time < now(), calls send_broadcast_messages
- [ ] T082 [US5] Create bot/routers/admin_router.py with admin_check middleware, register all admin handlers, integrate into bot/main.py dispatcher

**Acceptance Criteria**:
- ✅ /admin only accessible to telegram_ids in ADMIN_IDS env var
- ✅ Admin panel displays statistics: user counts, revenue, partner metrics
- ✅ Broadcast creation allows segment selection (all, active, expired, etc.)
- ✅ Immediate broadcasts send with rate limiting, handle blocked users
- ✅ Scheduled broadcasts execute at specified datetime via APScheduler
- ✅ Activation links generate with unique code, max uses, duration
- ✅ Activation link usage increments current_activations, creates subscription
- ✅ Withdrawal approval deducts partner balance in atomic transaction
- ✅ Withdrawal rejection returns balance, sends notification with reason

**Parallel Execution Example**: T065-T074 can run in parallel, T075-T082 are sequential or grouped dependencies.

---

## Phase 8: User Story 6 - Main Menu Navigation and Help (P3)

**User Story**: Users can navigate between key sections via main menu, access their subscription status, view help documentation, and contact support.

**Independent Test**: Access main menu → click each section button → verify correct information displays with appropriate user state.

**Duration Estimate**: 2-3 hours

**Dependencies**: Phase 3 (subscription service, user handlers) must be complete.

### Tasks

- [ ] T083 [P] [US6] Create bot/handlers/menu.py with async "Главное меню" message handler that displays reply keyboard with buttons: Тарифы, Моя подписка, Помощь, Партнёрка per user-commands.yaml
- [ ] T084 [P] [US6] Add async "Моя подписка" handler to bot/handlers/menu.py that queries subscription status and displays appropriate message/keyboard based on status (active/expired/guest) per user-commands.yaml
- [ ] T085 [P] [US6] Add async "Помощь" handler to bot/handlers/menu.py that displays FAQ text with support contact per user-commands.yaml
- [ ] T086 [P] [US6] Add async "Тарифы" handler to bot/handlers/menu.py that displays pricing options (same as /start) per user-commands.yaml
- [ ] T087 [US6] Create bot/routers/user_router.py and register menu handlers, integrate into bot/main.py dispatcher

**Acceptance Criteria**:
- ✅ Main menu displays with persistent reply keyboard
- ✅ "Моя подписка" shows different content based on user status
- ✅ Active users see channel access button
- ✅ Expired/guest users see pricing options
- ✅ "Помощь" displays FAQ with support contact link
- ✅ "Тарифы" shows all pricing tiers

**Parallel Execution Example**: T083-T086 can all run in parallel (independent handlers), T087 integrates them.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Goal**: Production readiness, error handling improvements, logging, and final testing.

**Duration Estimate**: 2-3 hours

**Dependencies**: All user story phases (3-8) should be complete.

### Tasks

- [ ] T088 Add comprehensive error handling to all bot handlers: wrap in try/except, log errors, send user-friendly fallback messages, prevent bot crashes
- [ ] T089 Configure production logging in bot/main.py: file rotation, log levels (INFO for production, DEBUG for development), structured logging with timestamps and request context

**Acceptance Criteria**:
- ✅ All handlers have try/except blocks with logging
- ✅ User errors show friendly messages, not stack traces
- ✅ Logging configured with daily rotation
- ✅ All critical operations (payments, withdrawals, channel access) logged

---

## Dependency Graph

### Phase Dependencies (Sequential)

```
Phase 1 (Setup)
    ↓
Phase 2 (Foundational)
    ↓
    ├─→ Phase 3 (US1 - P1) **MVP** ←─ Can deploy here
    │       ↓
    │   ├─→ Phase 4 (US2 - P1)
    │   └─→ Phase 5 (US3 - P1)
    │           ↓
    ├─→ Phase 6 (US4 - P2)
    └─→ Phase 7 (US5 - P2)
            ↓
        Phase 8 (US6 - P3)
            ↓
        Phase 9 (Polish)
```

### User Story Independence

- **US1 → US2 → US3**: Sequential (subscription → recurring → expiration)
- **US4**: Independent of US2/US3 but requires US1 (payment attribution)
- **US5**: Independent of US2/US3/US4 but requires US1 (user management)
- **US6**: Independent of all except US1 (requires subscription display)

### Critical Path

The minimum viable product (MVP) is **Phase 1 + Phase 2 + Phase 3** (25 tasks):
1. Setup project
2. Create foundational models and database
3. Implement subscription purchase flow with channel access

After MVP deployment, remaining user stories can be implemented incrementally in any order (P1 priority first recommended).

---

## Parallel Execution Opportunities

### Phase 2 Parallelization (Models)
- T011-T017: All model files can be created simultaneously by different developers

### Phase 3 Parallelization (US1)
- **Group A** (Services): T022-T028 can all run in parallel
- **Group B** (Handlers): T029-T033 can run in parallel after Group A completes

### Phase 4-8 Parallelization
Each phase has [P] tasks that can execute in parallel within that phase. See task markers.

### Cross-Phase Parallelization
After Phase 2 completes:
- Phase 6 (Partner) can start in parallel with Phase 4/5 (Recurring/Expiration)
- Phase 8 (Menu) can start in parallel with Phase 7 (Admin)

**Maximum Parallel Teams**: 3-4 developers can work simultaneously:
- Team 1: User subscription flow (Phase 3-5)
- Team 2: Partner program (Phase 6)
- Team 3: Admin panel (Phase 7)
- Team 4: Navigation/Polish (Phase 8-9)

---

## Testing Strategy Per User Story

### US1 Testing (Phase 3)
1. Manual: Send /start → Select 1 month tariff → Complete test payment → Verify channel invite received
2. Manual: Click channel invite link → Verify can access channel
3. Webhook: Send test webhook with event="payment.success" → Verify idempotency (send twice, only one subscription created)

### US2 Testing (Phase 4)
1. Webhook: Send payment.success webhook for existing subscription → Verify end_date extended
2. Webhook: Send payment.failed webhook → Verify status='grace_period' and notification sent
3. Timer: Set grace_period_end in past → Run expiration checker → Verify status='expired'

### US3 Testing (Phase 5)
1. Manual: Create user with subscription_end_at = now() - 1 minute → Run expiration checker → Verify removed from channel
2. Timer: Wait 1 hour after expiration → Verify first reminder sent
3. Timer: Wait 24 hours after expiration → Verify second reminder with video sent

### US4 Testing (Phase 6)
1. Manual: Send /partner → Click "Become Partner" → Verify referral link generated
2. Manual: Open referral link in second account → Complete payment → Verify commission credited
3. Manual: Request withdrawal of 1000 rub → Verify request created with status='new'

### US5 Testing (Phase 7)
1. Manual: Send /admin from admin account → Click "Statistics" → Verify counts displayed
2. Manual: Create broadcast to "Active Subscribers" segment → Send now → Verify delivered
3. Manual: Generate activation link (3 uses) → Use link 3 times → Verify 4th use rejected

### US6 Testing (Phase 8)
1. Manual: Click "Моя подписка" with active status → Verify shows channel access button
2. Manual: Click "Моя подписка" with expired status → Verify shows renewal options
3. Manual: Click "Помощь" → Verify FAQ displayed

---

## Constitution Compliance Checklist

This task list enforces constitution principles:

- ✅ **Type Hints**: All service functions require type hints (e.g., T022-T028)
- ✅ **Async/Await**: All I/O operations async (database, bot API, webhooks)
- ✅ **Error Handling**: Explicit error handling tasks (T088)
- ✅ **Secrets Management**: Config with pydantic-settings (T008), .env.example (T004)
- ✅ **Clean Architecture**: Clear separation: models (T011-T017) → services (T022-T028) → handlers (T029-T033)
- ✅ **Scalability**: Connection pooling (T009), rate limiting (T069), max_instances=1 for schedulers (T050)
- ✅ **Documentation**: Docstrings implied in service creation, README (T005)

---

## Success Metrics Mapping

Tasks mapped to Success Criteria from spec.md:

- **SC-001** (Purchase in <3 min): Phase 3 tasks (T020-T034)
- **SC-002** (Recurring in 5 min): Phase 4 tasks (T035-T042)
- **SC-003** (Removal in 15 min): Phase 5 tasks (T043-T051)
- **SC-004** (Reminders on time): Phase 5 tasks (T044-T051)
- **SC-005** (Commission in 1 min): Phase 6 tasks (T055, T063)
- **SC-006** (Broadcast 95% in 10 min): Phase 7 tasks (T069, T077)
- **SC-007** (Activation immediate): Phase 7 tasks (T070-T071, T080)
- **SC-008** (99.9% accuracy): All phases (idempotency, transactions)
- **SC-009** (Response <2s): Phase 9 optimizations (T088-T089)
- **SC-010** (Zero unauthorized): Phase 3 (T028 single-use links), Phase 5 (T043 removal)

---

## Notes for Implementation

1. **MVP First**: Deploy after Phase 3 to validate core subscription flow with real users before building additional features.

2. **Database Transactions**: Use `async with session.begin()` for all financial operations (payments, commissions, withdrawals) to ensure ACID guarantees.

3. **Idempotency Keys**: Always check Payment.idempotency_key before processing webhooks (T027, T040).

4. **Rate Limiting**: Implement exponential backoff for Telegram API calls in broadcast sending (T069).

5. **Security**: 
   - Verify webhook HMAC signatures (T033)
   - Use single-use invite links (T028)
   - Admin authorization middleware on all admin routes (T065)

6. **Testing**: Each phase lists specific test scenarios. Run tests before marking phase complete.

7. **Logging**: Add structured logging at critical points (payment webhooks, channel access, withdrawals) for debugging and audit trails.

8. **Error Recovery**: Design schedulers (T046-T051) to be safe for overlap and missed runs using last_run_timestamp tracking.

---

**Generated by**: /speckit.tasks command  
**Total Tasks**: 89  
**Estimated Total Duration**: 35-45 hours  
**Recommended Team Size**: 2-4 developers  
**MVP Duration**: 11-16 hours (Phases 1-3)

