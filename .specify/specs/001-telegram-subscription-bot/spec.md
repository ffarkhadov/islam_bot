# Feature Specification: Telegram Subscription Bot for Private Channel

**Feature Branch**: `001-telegram-subscription-bot`  
**Created**: 2025-11-22  
**Status**: Draft  
**Input**: User description: "I have a detailed requirement document for a Telegram Bot selling subscriptions to a private channel. Please translate the following requirements into your detailed specification format (User Stories, Functional Requirements). Keep all specific details like pricing, button names, and exact logic flows."

## Clarifications

### Session 2025-11-22

- Q: Which payment provider(s) will be integrated for card and crypto payments? → A: Mixed: lava.top for card payments and crypto transfers (to be integrated later)
- Q: What is the partner commission percentage for referral sales? → A: 20%
- Q: What is the periodic task interval (N minutes) for checking subscription expirations? → A: 5 minutes
- Q: What is the grace period duration when recurring payment fails before subscription is marked as expired? → A: 3 days
- Q: Which database technology will be used for persistent data storage? → A: PostgreSQL

## User Scenarios & Testing *(mandatory)*

### User Story 1 - New User Subscription Purchase (Priority: P1)

A new user discovers the bot, views pricing options, purchases a subscription, and gains immediate access to the exclusive private channel "Я иду от $100 к миллиарду по Исламу — без харама, открыто".

**Why this priority**: This is the core revenue-generating flow. Without it, the bot cannot fulfill its primary purpose of selling subscriptions.

**Independent Test**: Can be fully tested by sending /start to bot, selecting a pricing tier, completing payment with card, and verifying automatic channel access is granted with correct expiration date.

**Acceptance Scenarios**:

1. **Given** user sends /start command for first time, **When** bot responds, **Then** user sees welcome message with video and three pricing buttons: "1 месяц – 1500 руб", "6 месяцев – 8000 руб", "12 месяцев – 10000 руб"
2. **Given** user selects any pricing tier, **When** payment screen displays, **Then** user sees four options: "Картой (рекуррент)", "Криптой (разовый)", "Задать вопрос", "Оферта"
3. **Given** user selects "Картой (рекуррент)", **When** payment is completed successfully, **Then** system creates subscription record with subscription_end_at date, marks user status as "active", saves payment_profile_id for future recurring charges, and automatically invites user to private channel
4. **Given** user selects "Криптой (разовый)", **When** crypto payment is completed, **Then** subscription is created without recurring capability and user gains channel access
5. **Given** user completes payment, **When** user navigates to "Моя подписка", **Then** user sees list of available communities with inline buttons for channel entry
6. **Given** user has active subscription, **When** user clicks channel entry button, **Then** bot validates subscription status and generates invitation link or adds user directly by chat_id

---

### User Story 2 - Recurring Payment Processing (Priority: P1)

The system automatically processes recurring subscription payments via saved payment profiles, extends subscription access, and notifies users of renewal status.

**Why this priority**: Ensures continuous revenue stream and seamless user experience without manual intervention. Critical for business sustainability.

**Independent Test**: Can be tested by setting up test subscription with short duration, waiting for payment provider webhook to trigger, and verifying subscription extension and user notification.

**Acceptance Scenarios**:

1. **Given** user has active subscription with saved payment_profile_id, **When** subscription approaches end date, **Then** system attempts automatic charge via payment provider
2. **Given** recurring payment succeeds, **When** payment provider webhook received, **Then** system extends subscription_end_at by purchased period, sends confirmation notification to user, and maintains "active" status
3. **Given** recurring payment fails, **When** payment provider sends failure webhook, **Then** system sends notification requesting user update payment card details, retains subscription as "active" temporarily with 3-day grace period
4. **Given** payment continues to fail, **When** subscription_end_at is reached, **Then** system changes status to "expired" and removes channel access

---

### User Story 3 - Subscription Expiration Management (Priority: P1)

System automatically monitors subscription status, removes expired users from channel, and sends timely reminders to encourage renewal.

**Why this priority**: Protects exclusive content from unauthorized access and creates urgency for renewals. Essential for maintaining channel value.

**Independent Test**: Can be tested by creating subscription with immediate expiration, running periodic task manually, and verifying user removal from channel plus notification delivery.

**Acceptance Scenarios**:

1. **Given** periodic task runs (every 5 minutes), **When** system finds users with status "active" and subscription_end_at < now(), **Then** system changes status to "expired" and executes kickChatMember/banChatMember + unban to remove user from channel
2. **Given** user subscription just expired, **When** 1 hour passes, **Then** system sends text message: "Подписка закончилась" with renewal prompt
3. **Given** user subscription expired and 1-hour notification sent, **When** 24 hours pass from expiration, **Then** system sends video message plus text explaining renewal benefits
4. **Given** user with "expired" status, **When** user renews subscription, **Then** system restores status to "active" and re-grants channel access

---

### User Story 4 - Partner Program Participation (Priority: P2)

Users can become partners, receive unique referral codes, track earnings from referred subscriptions, and request payouts.

**Why this priority**: Creates viral growth mechanism and incentivizes user acquisition without direct marketing costs. Important for scaling but secondary to core subscription flow.

**Independent Test**: Can be tested by sending /partner command, generating referral link, having second user subscribe via that link, verifying commission credit, and submitting withdrawal request.

**Acceptance Scenarios**:

1. **Given** user sends /partner command without being partner, **When** bot responds, **Then** user sees "Стать партнёром" button
2. **Given** user clicks "Стать партнёром", **When** system processes request, **Then** partner record created with unique referral code (refcode) and user sees partner dashboard
3. **Given** user is partner, **When** user accesses /partner, **Then** user sees menu with: "Моя ссылка", "Доходы", "Вывод средств", "Поддержка"
4. **Given** new user clicks partner's referral link, **When** user sends /start with partner parameter, **Then** system records referral attribution to partner
5. **Given** referred user completes payment, **When** payment webhook received, **Then** system calculates partner commission percentage, credits partner balance, and records transaction
6. **Given** partner has sufficient balance, **When** partner submits withdrawal request with amount and payment details, **Then** system creates withdrawal request with status "new" and notifies admin
7. **Given** admin approves withdrawal, **When** admin confirms in admin panel, **Then** system sets status to "approved", deducts from partner balance, and notifies partner
8. **Given** admin rejects withdrawal, **When** admin selects reject, **Then** system sets status to "rejected", returns balance to partner, and notifies partner with reason

---

### User Story 5 - Admin Channel Management (Priority: P2)

Administrators can broadcast messages to user segments, generate manual activation links, view statistics, and manage partner withdrawal requests.

**Why this priority**: Enables business operations, marketing campaigns, and customer support. Critical for operations but bot can function without it initially.

**Independent Test**: Can be tested by accessing /admin with authorized Telegram ID, creating broadcast to specific segment, generating activation link with limited uses, and approving withdrawal request.

**Acceptance Scenarios**:

1. **Given** user with Telegram ID in .env admin list sends /admin, **When** bot responds, **Then** user sees admin panel menu
2. **Given** user Telegram ID not in admin list sends /admin, **When** bot responds, **Then** bot denies access
3. **Given** admin accesses broadcasts section, **When** admin creates new broadcast, **Then** admin can compose message and select segment: "Всем", "Подписчикам", "Исключая подписчиков", "Просрочившим", "Не платившим"
4. **Given** admin composes broadcast, **When** admin chooses delivery, **Then** admin can select "Отправить сейчас" or schedule for future time
5. **Given** admin selects "Выдать подписку", **When** admin specifies parameters, **Then** system generates activation link valid for N activations
6. **Given** user clicks activation link, **When** user is not at subscription limit, **Then** system creates/extends subscription automatically and grants channel access
7. **Given** admin accesses statistics, **When** dashboard loads, **Then** admin sees total users, active subscribers, expired subscribers, and revenue metrics
8. **Given** admin views withdrawal requests, **When** admin sees list, **Then** each request shows partner name, amount, payment details, and buttons for "Одобрить"/"Отклонить"

---

### User Story 6 - Main Menu Navigation and Help (Priority: P3)

Users can navigate between key sections via main menu, access their subscription status, view help documentation, and contact support.

**Why this priority**: Improves user experience and reduces support burden. Important for usability but not blocking core functionality.

**Independent Test**: Can be tested by accessing main menu, clicking each section button, and verifying correct information displays with appropriate user state.

**Acceptance Scenarios**:

1. **Given** user returns to main menu, **When** menu displays, **Then** user sees buttons: "Тарифы", "Моя подписка", "Помощь", "Партнёрка"
2. **Given** user clicks "Тарифы", **When** screen loads, **Then** user sees same pricing options as /start flow
3. **Given** user with active subscription clicks "Моя подписка", **When** screen loads, **Then** user sees subscription status "active", expiration date, and channel access buttons
4. **Given** user with expired subscription clicks "Моя подписка", **When** screen loads, **Then** user sees status "expired", last valid date, and renewal prompt
5. **Given** user clicks "Помощь", **When** help screen loads, **Then** user sees FAQ section and contact information for support

---

### Edge Cases

- What happens when user attempts to join channel directly without active subscription? Bot detects unauthorized access attempt and blocks user.
- What happens when payment webhook arrives late or out of order? System uses idempotency keys to prevent duplicate subscription extensions.
- What happens when user has both card and crypto subscription active simultaneously? System uses latest expiration date for access control.
- What happens when partner tries to refer themselves? System detects self-referral and blocks commission credit.
- What happens when activation link exceeds N uses? System rejects activation and notifies user link is exhausted.
- What happens when user manually leaves channel during active subscription? User can re-enter via "Моя подписка" button anytime before expiration.
- What happens when multiple admins approve same withdrawal request simultaneously? System uses transaction locking to prevent double processing.
- What happens when channel invite link gets shared publicly? System uses user_id validation and single-use links to prevent unauthorized access.
- What happens when periodic task fails to run on schedule? System uses safe overlap windows and tracks last successful run to catch missed expirations.
- What happens when user payment card expires before renewal? System detects expired card error and sends specific notification requesting card update.

## Requirements *(mandatory)*

### Functional Requirements

*Note: All requirements must comply with constitution principles (type hints, async/await, error handling, .env secrets)*

#### Bot Commands & User Interface

- **FR-001**: Bot MUST respond to /start command with welcome message, video, and three pricing buttons displaying "1 месяц – 1500 руб", "6 месяцев – 8000 руб", "12 месяцев – 10000 руб"
- **FR-002**: Bot MUST respond to /start with referral parameter by recording partner attribution before showing welcome flow
- **FR-003**: Bot MUST display payment options screen with exactly four buttons: "Картой (рекуррент)", "Криптой (разовый)", "Задать вопрос", "Оферта"
- **FR-004**: Bot MUST display main menu with buttons: "Тарифы", "Моя подписка", "Помощь", "Партнёрка"
- **FR-005**: Bot MUST respond to /partner command by showing partner dashboard if user is partner, or "Стать партнёром" button if not
- **FR-006**: Bot MUST respond to /admin command only for Telegram IDs listed in .env configuration, denying others
- **FR-007**: Bot MUST display "Моя подписка" screen showing current subscription status ("active" or "expired"), expiration date, and channel access buttons

#### Subscription Management

- **FR-008**: System MUST create subscription record with subscription_end_at timestamp calculated from purchase date plus subscription period (1, 6, or 12 months)
- **FR-009**: System MUST set user status to "active" immediately upon successful payment confirmation
- **FR-010**: System MUST store payment_profile_id when user pays with card for recurring payment capability
- **FR-011**: System MUST NOT store payment_profile_id for crypto payments (one-time only)
- **FR-012**: System MUST run periodic task every 5 minutes to check subscription expirations
- **FR-013**: Periodic task MUST identify all users with status "active" where subscription_end_at < current time
- **FR-014**: Periodic task MUST change identified users' status from "active" to "expired"
- **FR-015**: System MUST allow status change from "expired" back to "active" when user renews subscription

#### Channel Access Control

- **FR-016**: System MUST automatically invite user to private channel immediately after subscription creation
- **FR-017**: System MUST generate channel invitation using createChatInviteLink with member_limit=1 and creates_join_request=False for single-use secure access
- **FR-018**: System MUST validate user subscription status before granting channel entry when user clicks access button
- **FR-019**: System MUST deny channel access if subscription status is "expired"
- **FR-020**: System MUST remove user from channel by executing kickChatMember/banChatMember followed by unbanChatMember when subscription expires
- **FR-021**: System MUST restore channel access when "expired" user renews and status returns to "active"
- **FR-022**: System MUST protect against invite link sharing by using single-use links or user_id validation at channel entry

#### Recurring Payments

- **FR-023**: System MUST listen for payment provider webhooks indicating successful recurring charge
- **FR-024**: System MUST extend subscription_end_at by original subscription period when recurring payment succeeds
- **FR-025**: System MUST send confirmation notification to user when subscription automatically renews
- **FR-026**: System MUST listen for payment provider webhooks indicating failed recurring charge
- **FR-027**: System MUST send notification requesting payment card update when recurring payment fails, change user status to "grace_period", and set grace_period_end timestamp to 3 days from failure
- **FR-028**: System MUST use webhook idempotency keys to prevent duplicate subscription extensions

#### Expiration Notifications

- **FR-029**: System MUST send first reminder message "Подписка закончилась" exactly 1 hour after subscription expires
- **FR-030**: System MUST send second reminder with video plus text exactly 24 hours after subscription expires
- **FR-031**: Both reminder messages MUST include call-to-action buttons for subscription renewal

#### Partner Program

- **FR-032**: System MUST create partner record with unique referral code (refcode) when user clicks "Стать партнёром"
- **FR-033**: System MUST display partner dashboard menu with options: "Моя ссылка", "Доходы", "Вывод средств", "Поддержка"
- **FR-034**: System MUST track referral attribution when new user arrives via /start with partner parameter
- **FR-035**: System MUST calculate and credit partner commission at 20% of payment amount when referred user completes payment
- **FR-036**: System MUST record commission transactions with timestamp, referred user, and amount
- **FR-037**: System MUST accept withdrawal requests with user-specified amount and payment details
- **FR-038**: System MUST create withdrawal request record with status "new" upon submission
- **FR-039**: System MUST prevent withdrawal if requested amount exceeds partner available balance
- **FR-040**: System MUST block self-referral by detecting when partner code owner matches new user

#### Data Persistence

- **FR-052**: System MUST use PostgreSQL database for all persistent data storage with proper connection pooling and async queries (asyncpg library)
- **FR-053**: Database schema MUST include appropriate indexes on subscription_end_at and status fields for efficient periodic task queries
- **FR-054**: System MUST use database transactions with ACID guarantees for all financial operations (payments, commission credits, withdrawals)

#### Admin Panel

- **FR-041**: System MUST verify admin access by checking if user Telegram ID exists in .env admin list
- **FR-042**: Admin panel MUST provide broadcast creation interface with message composition and segment selection
- **FR-043**: Admin MUST be able to select target segment: "Всем" (all users), "Подписчикам" (active subscribers), "Исключая подписчиков" (non-subscribers), "Просрочившим" (expired), "Не платившим" (never paid)
- **FR-044**: Admin MUST be able to send broadcast immediately or schedule for future datetime
- **FR-045**: Admin panel MUST provide activation link generation feature accepting number of allowed activations (N)
- **FR-046**: System MUST track activation link usage count and reject when N activations reached
- **FR-047**: Activation link MUST create or extend subscription without payment when used by any user who has not previously used that specific activation code (first-come basis up to max_activations limit)
- **FR-048**: Admin panel MUST display statistics dashboard showing: total users, active subscribers count, expired subscribers count, total revenue
- **FR-049**: Admin panel MUST display list of partner withdrawal requests with status, partner name, amount, and payment details
- **FR-050**: Admin MUST be able to approve withdrawal request, which sets status to "approved", deducts partner balance, and notifies partner
- **FR-051**: Admin MUST be able to reject withdrawal request, which sets status to "rejected", returns balance, and notifies partner
- **FR-055**: System MUST expire subscription and remove channel access if payment failure is not resolved within 3-day grace period

### Key Entities

- **User**: Represents bot user with attributes including Telegram ID, username, status enum (guest/active/grace_period/expired), subscription_end_at timestamp, grace_period_end timestamp (optional), payment_profile_id (optional), is_partner flag, partner_refcode (optional), partner_balance (for partners)
- **Subscription**: Represents subscription period with attributes including user reference, start_date, end_date (subscription_end_at), duration_months (1, 6, or 12), payment_method (card/crypto), recurring_enabled flag
- **Payment**: Represents payment transaction with attributes including user reference, amount, currency (RUB), payment_method, payment_profile_id (for recurring), status, timestamp, partner_commission_amount
- **Partner**: Represents partner account with attributes including user reference, referral_code (unique), total_referrals count, total_earnings, available_balance, creation_date
- **Referral**: Represents referral relationship with attributes including partner reference, referred_user reference, subscription reference, commission_amount, commission_rate, timestamp
- **WithdrawalRequest**: Represents payout request with attributes including partner reference, amount, payment_details (user-provided string), status (new/approved/rejected), creation_date, processed_date, admin_notes
- **ActivationLink**: Represents manual subscription activation link with attributes including unique_code, max_activations, current_activations, duration_months, created_by_admin, expiry_date (optional)
- **Broadcast**: Represents admin message broadcast with attributes including message_content, target_segment, scheduled_datetime (optional), sent_datetime, recipient_count, admin_creator

## Success Criteria *(mandatory)*

### Measurable Outcomes

*Note: Time constraints represent SLA targets with automatic retries on transient failures; persistent failures are logged but do not block system operation.*

- **SC-001**: New users can complete entire subscription purchase flow (from /start to channel access) in under 3 minutes
- **SC-002**: System processes recurring payments and extends subscriptions within 5 minutes of payment provider webhook receipt (up to 3 retry attempts for transient failures)
- **SC-003**: Users with expired subscriptions are removed from channel within 15 minutes of expiration time (allows up to 3 periodic task cycles @ 5 min intervals)
- **SC-004**: Expiration reminder messages are delivered within 5 minutes of scheduled time (1 hour and 24 hours after expiry, with automatic retry on delivery failure)
- **SC-005**: Partner commission credits appear in partner dashboard within 1 minute of referred user payment completion
- **SC-006**: Admin broadcasts to "Всем" segment reach 95% of users within 10 minutes
- **SC-007**: Activation links generated by admin work immediately and track usage count accurately
- **SC-008**: System maintains subscription accuracy with 99.9% correctness (no false expirations or unauthorized access)
- **SC-009**: Bot responds to all user commands within 2 seconds under normal load
- **SC-010**: Zero unauthorized channel access attempts succeed (100% security on expired/non-subscriber attempts)

## Assumptions

- lava.top payment provider supports both one-time and recurring card payments with webhook notifications
- lava.top supports cryptocurrency transfers for one-time transactions
- Telegram Bot API provides necessary permissions to manage channel membership (add/remove users)
- Partner commission is fixed at 20% of referred subscription payment amount
- "Подписка закончилась" expiration text content is configured in system settings (exact wording provided)
- Video content for welcome and expiration reminders is hosted externally and referenced by URL/file_id
- Telegram API rate limits permit batch operations for periodic task and broadcasts
- Admin Telegram IDs are stored as comma-separated list or array in .env file
- Private channel "Я иду от $100 к миллиарду по Исламу — без харама, открыто" is already created and bot has admin permissions
- PostgreSQL database is used for persisting all entity data with appropriate indexes for periodic queries, providing ACID guarantees for financial transactions
- System timezone is consistent for subscription_end_at calculations and scheduled tasks

## Out of Scope

- Multi-currency payment support (only RUB specified)
- Multiple private channels (single channel specified)
- Custom subscription durations beyond 1, 6, 12 months
- Refund processing workflow
- Partner tier levels or variable commission rates
- User profile customization beyond subscription and partner data
- In-bot content delivery (content lives in private channel only)
- Payment dispute resolution interface
- Automated fraud detection beyond self-referral blocking
- Multi-language support (assumes Russian language only)
- Subscription pause/resume functionality
- Gift subscriptions or promo codes (beyond admin activation links)

