# Data Model: Telegram Subscription Bot

**Feature**: 001-telegram-subscription-bot  
**Date**: 2025-11-22  
**Purpose**: Define database schema, entity relationships, and validation rules

## Database Technology

**DBMS**: PostgreSQL 15+  
**ORM**: SQLAlchemy 2.0+ (async mode)  
**Driver**: asyncpg  
**Migrations**: Alembic

## Entity Relationship Diagram

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│    User     │────1:N──│ Subscription │────N:1──│   Tariff    │
└─────────────┘         └──────────────┘         └─────────────┘
      │                        │
      │                        │
      │                   ┌────┴────┐
      │                   │         │
      │              ┌────▼────┐    │
      │              │ Payment │    │
      │              └─────────┘    │
      │                             │
   ┌──┴──┐                          │
   │     │                          │
┌──▼─────▼──┐                 ┌─────▼────────┐
│  Partner  │────1:N──────────│   Referral   │
└───────────┘                 └──────────────┘
      │
      │
   ┌──▼───────────────┐
   │ PartnerWithdrawal│
   └──────────────────┘

┌──────────────────┐    ┌──────────────┐
│ ActivationLink   │    │  Broadcast   │
└──────────────────┘    └──────────────┘
```

## Entities

### 1. User

**Purpose**: Represents bot user with subscription and partner status

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Internal user ID |
| `telegram_id` | BigInteger | UNIQUE, NOT NULL, INDEXED | Telegram user ID |
| `username` | String(255) | NULLABLE | Telegram username (@username) |
| `status` | Enum | NOT NULL, DEFAULT 'guest' | Subscription status (guest/active/grace_period/expired) |
| `subscription_end_at` | DateTime(timezone=True) | NULLABLE | Subscription expiration timestamp (UTC) |
| `grace_period_end` | DateTime(timezone=True) | NULLABLE | Grace period expiration (3 days after payment failure) |
| `payment_profile_id` | String(255) | NULLABLE | lava.top recurring payment profile ID |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Account creation timestamp |
| `updated_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now(), ON UPDATE now() | Last update timestamp |

**Status Enum Values**:
- `guest`: Never purchased subscription
- `active`: Active subscription with valid `subscription_end_at`
- `grace_period`: Payment failed but still has access (3-day grace)
- `expired`: Subscription ended, no channel access

**Relationships**:
- One-to-Many: `subscriptions` (User.id → Subscription.user_id)
- One-to-Many: `payments` (User.id → Payment.user_id)
- One-to-One: `partner` (User.id → Partner.user_id)
- One-to-Many: `referrals_made` (User.id → Referral.referred_user_id)

**Indexes**:
- `idx_user_telegram_id` (telegram_id) - for fast lookup by Telegram ID
- `idx_user_status` (status) - for filtering by subscription status
- `idx_user_subscription_end` (subscription_end_at) - for expiration checks
- `idx_user_grace_period_end` (grace_period_end) - for grace period expiration checks

**Validation Rules**:
- `telegram_id` must be positive integer
- `subscription_end_at` must be future date if status is 'active'
- `grace_period_end` must be set if status is 'grace_period', and must be <= 3 days from current time
- `payment_profile_id` only present if user has purchased with card

**SQLAlchemy Model Signature**:
```python
class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[SubscriptionStatus] = mapped_column(Enum(SubscriptionStatus), nullable=False, default=SubscriptionStatus.GUEST)
    subscription_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    grace_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payment_profile_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="user")
    payments: Mapped[list["Payment"]] = relationship(back_populates="user")
    partner: Mapped["Partner"] = relationship(back_populates="user", uselist=False)
```

---

### 2. Tariff

**Purpose**: Defines subscription pricing tiers

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Tariff ID |
| `name` | String(100) | NOT NULL, UNIQUE | Tariff display name |
| `duration_months` | Integer | NOT NULL | Subscription duration (1, 6, or 12) |
| `price_rub` | Integer | NOT NULL | Price in Russian Rubles |
| `is_active` | Boolean | NOT NULL, DEFAULT True | Whether tariff is available for purchase |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Creation timestamp |

**Validation Rules**:
- `duration_months` must be one of: 1, 6, 12
- `price_rub` must be positive
- `name` must match format: "{duration_months} месяц(ев) – {price_rub} руб"

**Initial Data** (to be inserted via migration):
```sql
INSERT INTO tariffs (name, duration_months, price_rub) VALUES
('1 месяц – 1500 руб', 1, 1500),
('6 месяцев – 8000 руб', 6, 8000),
('12 месяцев – 10000 руб', 12, 10000);
```

**Relationships**:
- One-to-Many: `subscriptions` (Tariff.id → Subscription.tariff_id)

**SQLAlchemy Model Signature**:
```python
class Tariff(Base):
    __tablename__ = "tariffs"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    duration_months: Mapped[int] = mapped_column(nullable=False)
    price_rub: Mapped[int] = mapped_column(nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    subscriptions: Mapped[list["Subscription"]] = relationship(back_populates="tariff")
```

---

### 3. Subscription

**Purpose**: Represents a subscription period for a user

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Subscription ID |
| `user_id` | Integer | FOREIGN KEY(users.id), NOT NULL, INDEXED | User who owns subscription |
| `tariff_id` | Integer | FOREIGN KEY(tariffs.id), NOT NULL | Purchased tariff |
| `start_date` | DateTime(timezone=True) | NOT NULL | Subscription start (UTC) |
| `end_date` | DateTime(timezone=True) | NOT NULL, INDEXED | Subscription end (UTC) |
| `payment_method` | Enum | NOT NULL | Payment method used (card/crypto) |
| `is_recurring` | Boolean | NOT NULL, DEFAULT False | Whether subscription auto-renews |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Creation timestamp |

**Payment Method Enum Values**:
- `card`: Card payment with recurring capability
- `crypto`: Cryptocurrency one-time payment

**Validation Rules**:
- `end_date` must be after `start_date`
- `is_recurring` can only be True if `payment_method` is 'card'
- User can have multiple subscriptions (history), but only one with `end_date > now()` should be active

**Relationships**:
- Many-to-One: `user` (Subscription.user_id → User.id)
- Many-to-One: `tariff` (Subscription.tariff_id → Tariff.id)
- One-to-Many: `payments` (Subscription.id → Payment.subscription_id)

**Indexes**:
- `idx_subscription_user_id` (user_id) - for fetching user subscriptions
- `idx_subscription_end_date` (end_date) - for expiration checks

**SQLAlchemy Model Signature**:
```python
class Subscription(Base):
    __tablename__ = "subscriptions"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    tariff_id: Mapped[int] = mapped_column(ForeignKey("tariffs.id"), nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    payment_method: Mapped[PaymentMethod] = mapped_column(Enum(PaymentMethod), nullable=False)
    is_recurring: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship(back_populates="subscriptions")
    tariff: Mapped["Tariff"] = relationship(back_populates="subscriptions")
    payments: Mapped[list["Payment"]] = relationship(back_populates="subscription")
```

---

### 4. Payment

**Purpose**: Records payment transactions and enables idempotency

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Payment ID |
| `idempotency_key` | String(255) | UNIQUE, NOT NULL, INDEXED | lava.top order ID (prevents duplicates) |
| `user_id` | Integer | FOREIGN KEY(users.id), NOT NULL, INDEXED | User who made payment |
| `subscription_id` | Integer | FOREIGN KEY(subscriptions.id), NULLABLE | Associated subscription (if applicable) |
| `amount_rub` | Integer | NOT NULL | Payment amount in Russian Rubles |
| `payment_method` | Enum | NOT NULL | Payment method (card/crypto) |
| `payment_profile_id` | String(255) | NULLABLE | lava.top profile ID for recurring (card only) |
| `status` | Enum | NOT NULL | Payment status (pending/success/failed) |
| `referral_code` | String(50) | NULLABLE, INDEXED | Partner referral code used (if any) |
| `partner_commission_rub` | Integer | NULLABLE | Commission amount credited to partner |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Payment creation timestamp |
| `completed_at` | DateTime(timezone=True) | NULLABLE | Payment completion timestamp |

**Status Enum Values**:
- `pending`: Payment initiated but not confirmed
- `success`: Payment completed successfully
- `failed`: Payment failed

**Validation Rules**:
- `idempotency_key` must be unique (enforced by database constraint)
- `amount_rub` must be positive
- `payment_profile_id` only present if `payment_method` is 'card'
- `partner_commission_rub` only present if `referral_code` is set

**Relationships**:
- Many-to-One: `user` (Payment.user_id → User.id)
- Many-to-One: `subscription` (Payment.subscription_id → Subscription.id)

**Indexes**:
- `idx_payment_idempotency_key` (idempotency_key) - for duplicate detection
- `idx_payment_user_id` (user_id) - for user payment history
- `idx_payment_referral_code` (referral_code) - for partner commission queries

**SQLAlchemy Model Signature**:
```python
class Payment(Base):
    __tablename__ = "payments"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    subscription_id: Mapped[int | None] = mapped_column(ForeignKey("subscriptions.id"))
    amount_rub: Mapped[int] = mapped_column(nullable=False)
    payment_method: Mapped[PaymentMethod] = mapped_column(Enum(PaymentMethod), nullable=False)
    payment_profile_id: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[PaymentStatus] = mapped_column(Enum(PaymentStatus), nullable=False)
    referral_code: Mapped[str | None] = mapped_column(String(50), index=True)
    partner_commission_rub: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    
    # Relationships
    user: Mapped["User"] = relationship(back_populates="payments")
    subscription: Mapped["Subscription"] = relationship(back_populates="payments")
```

---

### 5. Partner

**Purpose**: Represents partner account for referral program

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Partner ID |
| `user_id` | Integer | FOREIGN KEY(users.id), UNIQUE, NOT NULL | User who became partner |
| `referral_code` | String(50) | UNIQUE, NOT NULL, INDEXED | Unique referral code |
| `total_referrals` | Integer | NOT NULL, DEFAULT 0 | Count of successful referrals |
| `total_earned_rub` | Integer | NOT NULL, DEFAULT 0 | Total commission earned (cumulative) |
| `available_balance_rub` | Integer | NOT NULL, DEFAULT 0 | Available balance for withdrawal |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Partner registration date |

**Validation Rules**:
- `referral_code` must be unique and URL-safe (alphanumeric + underscore)
- `available_balance_rub` must be non-negative
- `total_earned_rub` must be >= `available_balance_rub` (difference is withdrawn amount)

**Relationships**:
- One-to-One: `user` (Partner.user_id → User.id)
- One-to-Many: `referrals` (Partner.id → Referral.partner_id)
- One-to-Many: `withdrawals` (Partner.id → PartnerWithdrawal.partner_id)

**Indexes**:
- `idx_partner_referral_code` (referral_code) - for referral link attribution

**SQLAlchemy Model Signature**:
```python
class Partner(Base):
    __tablename__ = "partners"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)
    referral_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    total_referrals: Mapped[int] = mapped_column(default=0, nullable=False)
    total_earned_rub: Mapped[int] = mapped_column(default=0, nullable=False)
    available_balance_rub: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user: Mapped["User"] = relationship(back_populates="partner", uselist=False)
    referrals: Mapped[list["Referral"]] = relationship(back_populates="partner")
    withdrawals: Mapped[list["PartnerWithdrawal"]] = relationship(back_populates="partner")
```

---

### 6. Referral

**Purpose**: Tracks referral relationships and commission attribution

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Referral ID |
| `partner_id` | Integer | FOREIGN KEY(partners.id), NOT NULL, INDEXED | Partner who referred |
| `referred_user_id` | Integer | FOREIGN KEY(users.id), NOT NULL, INDEXED | User who was referred |
| `subscription_id` | Integer | FOREIGN KEY(subscriptions.id), NULLABLE | Subscription from referral |
| `commission_rub` | Integer | NOT NULL | Commission amount (20% of payment) |
| `commission_rate` | Float | NOT NULL | Commission rate applied (e.g., 0.20) |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Referral timestamp |

**Validation Rules**:
- `partner_id` and `referred_user_id` must be different (no self-referral)
- `commission_rub` must be positive
- `commission_rate` should be between 0 and 1 (typically 0.20)

**Relationships**:
- Many-to-One: `partner` (Referral.partner_id → Partner.id)
- Many-to-One: `referred_user` (Referral.referred_user_id → User.id)
- Many-to-One: `subscription` (Referral.subscription_id → Subscription.id)

**Indexes**:
- `idx_referral_partner_id` (partner_id) - for partner earnings queries
- `idx_referral_referred_user_id` (referred_user_id) - for checking existing referrals

**SQLAlchemy Model Signature**:
```python
class Referral(Base):
    __tablename__ = "referrals"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    partner_id: Mapped[int] = mapped_column(ForeignKey("partners.id"), nullable=False, index=True)
    referred_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    subscription_id: Mapped[int | None] = mapped_column(ForeignKey("subscriptions.id"))
    commission_rub: Mapped[int] = mapped_column(nullable=False)
    commission_rate: Mapped[float] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    partner: Mapped["Partner"] = relationship(back_populates="referrals")
    referred_user: Mapped["User"] = relationship(back_populates="referrals_made")
    subscription: Mapped["Subscription"] = relationship()
```

---

### 7. PartnerWithdrawal

**Purpose**: Tracks partner payout requests and approval workflow

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Withdrawal ID |
| `partner_id` | Integer | FOREIGN KEY(partners.id), NOT NULL, INDEXED | Partner requesting withdrawal |
| `amount_rub` | Integer | NOT NULL | Withdrawal amount requested |
| `payment_details` | Text | NOT NULL | User-provided payment details |
| `status` | Enum | NOT NULL, DEFAULT 'new' | Request status (new/approved/rejected) |
| `admin_notes` | Text | NULLABLE | Admin comments/rejection reason |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Request creation time |
| `processed_at` | DateTime(timezone=True) | NULLABLE | Admin processing timestamp |
| `processed_by_admin_id` | Integer | NULLABLE | Telegram ID of admin who processed |

**Status Enum Values**:
- `new`: Pending admin review
- `approved`: Approved, funds sent
- `rejected`: Rejected by admin

**Validation Rules**:
- `amount_rub` must be positive and <= partner's `available_balance_rub` at creation time
- `status` can only transition: new → approved OR new → rejected (no reversals)
- `processed_at` and `processed_by_admin_id` must be set when status changes from 'new'

**Relationships**:
- Many-to-One: `partner` (PartnerWithdrawal.partner_id → Partner.id)

**Indexes**:
- `idx_withdrawal_partner_id` (partner_id) - for partner withdrawal history
- `idx_withdrawal_status` (status) - for admin filtering pending requests

**SQLAlchemy Model Signature**:
```python
class PartnerWithdrawal(Base):
    __tablename__ = "partner_withdrawals"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    partner_id: Mapped[int] = mapped_column(ForeignKey("partners.id"), nullable=False, index=True)
    amount_rub: Mapped[int] = mapped_column(nullable=False)
    payment_details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[WithdrawalStatus] = mapped_column(Enum(WithdrawalStatus), nullable=False, default=WithdrawalStatus.NEW)
    admin_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processed_by_admin_id: Mapped[int | None]
    
    # Relationships
    partner: Mapped["Partner"] = relationship(back_populates="withdrawals")
```

---

### 8. ActivationLink

**Purpose**: Manual subscription activation codes generated by admins

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Activation link ID |
| `code` | String(100) | UNIQUE, NOT NULL, INDEXED | Unique activation code (UUID) |
| `max_activations` | Integer | NOT NULL | Maximum allowed activations |
| `current_activations` | Integer | NOT NULL, DEFAULT 0 | Number of times used |
| `duration_months` | Integer | NOT NULL | Subscription duration granted (1, 6, 12) |
| `created_by_admin_id` | Integer | NOT NULL | Telegram ID of admin creator |
| `expiry_date` | DateTime(timezone=True) | NULLABLE | Optional expiration date |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Creation timestamp |

**Validation Rules**:
- `code` must be unique (UUID recommended)
- `current_activations` must be <= `max_activations`
- Link is invalid if `current_activations >= max_activations` OR `expiry_date < now()`
- `duration_months` must be one of: 1, 6, 12

**Indexes**:
- `idx_activation_code` (code) - for fast lookup when user clicks link

**SQLAlchemy Model Signature**:
```python
class ActivationLink(Base):
    __tablename__ = "activation_links"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    max_activations: Mapped[int] = mapped_column(nullable=False)
    current_activations: Mapped[int] = mapped_column(default=0, nullable=False)
    duration_months: Mapped[int] = mapped_column(nullable=False)
    created_by_admin_id: Mapped[int] = mapped_column(nullable=False)
    expiry_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

---

### 9. Broadcast

**Purpose**: Admin message broadcasts to user segments

**Fields**:

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | Integer | PRIMARY KEY, AUTO_INCREMENT | Broadcast ID |
| `message_text` | Text | NULLABLE | Text content of broadcast |
| `media_file_id` | String(255) | NULLABLE | Telegram file_id for media (photo/video) |
| `target_segment` | Enum | NOT NULL | User segment to target |
| `status` | Enum | NOT NULL, DEFAULT 'draft' | Broadcast status |
| `scheduled_time` | DateTime(timezone=True) | NULLABLE | Scheduled send time (NULL = immediate) |
| `sent_at` | DateTime(timezone=True) | NULLABLE | Actual send timestamp |
| `recipient_count` | Integer | NULLABLE | Number of recipients reached |
| `created_by_admin_id` | Integer | NOT NULL | Admin creator Telegram ID |
| `created_at` | DateTime(timezone=True) | NOT NULL, DEFAULT now() | Creation timestamp |

**Target Segment Enum Values**:
- `all`: All users
- `active_subscribers`: Users with status 'active'
- `non_subscribers`: Users with status 'guest' or 'expired'
- `expired_only`: Users with status 'expired'
- `never_paid`: Users who have never completed payment

**Status Enum Values**:
- `draft`: Not yet sent
- `scheduled`: Scheduled for future send
- `sending`: Currently being sent
- `completed`: Successfully sent

**Validation Rules**:
- At least one of `message_text` or `media_file_id` must be present
- `scheduled_time` must be future date if status is 'scheduled'
- `recipient_count` only set after broadcast completes

**Indexes**:
- `idx_broadcast_status` (status) - for filtering scheduled/pending broadcasts
- `idx_broadcast_scheduled_time` (scheduled_time) - for scheduler task

**SQLAlchemy Model Signature**:
```python
class Broadcast(Base):
    __tablename__ = "broadcasts"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    message_text: Mapped[str | None] = mapped_column(Text)
    media_file_id: Mapped[str | None] = mapped_column(String(255))
    target_segment: Mapped[BroadcastSegment] = mapped_column(Enum(BroadcastSegment), nullable=False)
    status: Mapped[BroadcastStatus] = mapped_column(Enum(BroadcastStatus), nullable=False, default=BroadcastStatus.DRAFT)
    scheduled_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recipient_count: Mapped[int | None]
    created_by_admin_id: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
```

---

## Enum Definitions

```python
from enum import Enum as PyEnum

class SubscriptionStatus(str, PyEnum):
    GUEST = "guest"
    ACTIVE = "active"
    GRACE_PERIOD = "grace_period"
    EXPIRED = "expired"

class PaymentMethod(str, PyEnum):
    CARD = "card"
    CRYPTO = "crypto"

class PaymentStatus(str, PyEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class WithdrawalStatus(str, PyEnum):
    NEW = "new"
    APPROVED = "approved"
    REJECTED = "rejected"

class BroadcastSegment(str, PyEnum):
    ALL = "all"
    ACTIVE_SUBSCRIBERS = "active_subscribers"
    NON_SUBSCRIBERS = "non_subscribers"
    EXPIRED_ONLY = "expired_only"
    NEVER_PAID = "never_paid"

class BroadcastStatus(str, PyEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    COMPLETED = "completed"
```

## Critical Queries

These queries will be frequently executed and must be optimized:

### 1. Check Subscription Expirations (Every 5 minutes)
```sql
-- Check active subscriptions that expired
SELECT id, telegram_id, subscription_end_at
FROM users
WHERE status = 'active' 
  AND subscription_end_at < NOW();

-- Check grace period subscriptions that expired
SELECT id, telegram_id, grace_period_end
FROM users
WHERE status = 'grace_period'
  AND grace_period_end < NOW();
```
**Optimization**: Composite index on (status, subscription_end_at), separate index on (status, grace_period_end)

### 2. Get User Active Subscription
```sql
SELECT s.*, t.name, t.duration_months
FROM subscriptions s
JOIN tariffs t ON s.tariff_id = t.id
WHERE s.user_id = ? 
  AND s.end_date > NOW()
ORDER BY s.end_date DESC
LIMIT 1;
```
**Optimization**: Index on (user_id, end_date)

### 3. Get Partner Referrals with Earnings
```sql
SELECT COUNT(*) as total_referrals, SUM(commission_rub) as total_earned
FROM referrals
WHERE partner_id = ?;
```
**Optimization**: Index on partner_id

### 4. Admin Dashboard Statistics
```sql
SELECT 
    COUNT(*) FILTER (WHERE status = 'active') as active_count,
    COUNT(*) FILTER (WHERE status = 'expired') as expired_count,
    COUNT(*) FILTER (WHERE status = 'guest') as guest_count,
    COUNT(*) as total_users
FROM users;

SELECT COALESCE(SUM(amount_rub), 0) as total_revenue
FROM payments
WHERE status = 'success';
```
**Optimization**: Index on status, payment status

## Migration Strategy

1. **Initial migration**: Create all tables with constraints and indexes
2. **Seed data**: Insert 3 tariff records
3. **Future migrations**: Use Alembic auto-generate for schema changes
4. **Rollback plan**: Each migration must have downgrade() function

## Data Retention Policy

- User records: Retain indefinitely (for re-subscription)
- Payment records: Retain indefinitely (financial audit)
- Subscription history: Retain indefinitely
- Broadcast records: Archive after 1 year (optional)
- Activation links: Mark as expired but retain (audit trail)

## Backup Strategy

- **Frequency**: Daily automated backups
- **Retention**: 30 days rolling window
- **Critical tables**: Users, Payments, Partners (financial data)
- **Recovery Time Objective (RTO)**: < 1 hour
- **Recovery Point Objective (RPO)**: < 24 hours

## Constitution Compliance

✅ All models use async SQLAlchemy ORM (no raw SQL)  
✅ Type hints on all Mapped[] fields  
✅ Explicit foreign key relationships  
✅ Proper indexes for query performance  
✅ Timestamps with timezone awareness (UTC)  
✅ No business logic in models (pure data layer)

