# Research: Telegram Subscription Bot

**Feature**: 001-telegram-subscription-bot  
**Date**: 2025-11-22  
**Purpose**: Resolve technical unknowns and document best practice decisions for implementation

## Research Areas

### 1. lava.top Payment Integration

**Decision**: Use lava.top REST API with webhook receiver endpoint for payment notifications

**Rationale**:
- lava.top provides both card (recurring) and crypto (one-time) payment methods as required
- Webhook-based notifications enable asynchronous payment processing without polling
- Recurring payment support via payment_profile_id saves user payment method for future charges
- API provides idempotency keys to prevent duplicate subscription extensions

**Implementation Pattern**:
```python
# Payment service will handle two webhook types:
# 1. payment.success -> extend subscription, credit partner
# 2. payment.failed -> send notification, start grace period

async def handle_payment_webhook(webhook_data: dict):
    """Process payment webhook with idempotency protection."""
    idempotency_key = webhook_data.get("idempotency_key")
    
    # Check if already processed
    existing = await get_payment_by_idempotency_key(idempotency_key)
    if existing:
        return {"status": "already_processed"}
    
    # Process based on webhook type
    if webhook_data["event"] == "payment.success":
        await extend_subscription(webhook_data)
        if webhook_data.get("referral_code"):
            await credit_partner_commission(webhook_data)
    elif webhook_data["event"] == "payment.failed":
        await notify_payment_failure(webhook_data)
```

**Alternatives Considered**:
- Direct polling API: Rejected because webhook approach is more efficient and real-time
- Third-party payment aggregator (Stripe, YooKassa): Rejected because lava.top specified in requirements and supports crypto

**Resources**:
- lava.top API documentation (to be referenced during implementation)
- Webhook signature verification for security
- Rate limiting considerations for API calls

---

### 2. APScheduler with Asyncio

**Decision**: Use APScheduler with AsyncIOScheduler for periodic subscription checks and reminder notifications

**Rationale**:
- AsyncIOScheduler is designed for asyncio event loop, compatible with aiogram 3.x
- Supports both interval-based jobs (5-minute expiration checks) and one-time scheduled jobs (reminder notifications)
- Non-blocking execution prevents interference with bot message handling
- Built-in job persistence prevents duplicate execution

**Implementation Pattern**:
```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

scheduler = AsyncIOScheduler()

# Periodic task: Check expirations every 5 minutes
scheduler.add_job(
    check_subscription_expirations,
    trigger=IntervalTrigger(minutes=5),
    id="expiration_checker",
    replace_existing=True,
    max_instances=1  # Prevent overlap
)

# One-time scheduled task: Send reminder at specific time
scheduler.add_job(
    send_expiration_reminder,
    trigger="date",
    run_date=reminder_time,
    args=[user_id, "1_hour"],
    id=f"reminder_{user_id}_{reminder_time}"
)

scheduler.start()
```

**Alternatives Considered**:
- Celery with Redis: Rejected as overkill for simple periodic tasks, adds infrastructure complexity
- asyncio.create_task with sleep loops: Rejected due to lack of persistence and scheduling features
- Cron jobs calling separate script: Rejected because requires external process coordination

**Best Practices**:
- Use `max_instances=1` to prevent overlapping executions of periodic tasks
- Store scheduled reminder job IDs in database for cancellation if user renews before reminder fires
- Graceful shutdown: `scheduler.shutdown(wait=True)` on application exit

---

### 3. Telegram Bot API Channel Management

**Decision**: Use `createChatInviteLink` with `member_limit=1` for secure channel access, and `banChatMember` + `unbanChatMember` for removal

**Rationale**:
- Single-use invite links (`member_limit=1`) prevent link sharing abuse
- `banChatMember` followed by immediate `unbanChatMember` removes user without permanent ban
- Bot must be admin in channel with permissions: `can_invite_users`, `can_restrict_members`
- `exportChatInviteLink` generates permanent links (insecure for subscription model)

**Implementation Pattern**:
```python
async def grant_channel_access(bot: Bot, user_id: int, channel_id: str):
    """Generate single-use invite link for user."""
    invite_link = await bot.create_chat_invite_link(
        chat_id=channel_id,
        member_limit=1,  # Single use only
        name=f"Sub_{user_id}_{datetime.now().timestamp()}"
    )
    await bot.send_message(
        user_id, 
        "Ваш доступ активирован! Присоединяйтесь:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Войти в канал", url=invite_link.invite_link)]
        ])
    )

async def revoke_channel_access(bot: Bot, user_id: int, channel_id: str):
    """Remove user from channel without permanent ban."""
    await bot.ban_chat_member(chat_id=channel_id, user_id=user_id)
    await bot.unban_chat_member(chat_id=channel_id, user_id=user_id)
```

**Alternatives Considered**:
- Permanent invite links with manual validation: Rejected due to security risk of link sharing
- Adding users directly via `approveChatJoinRequest`: Requires user to request join first (extra friction)
- Using chat_id validation at entry: Still vulnerable if invite link leaked

**Rate Limits**:
- Telegram Bot API: ~30 requests/second for bot methods
- Batch operations (broadcasts, bulk removals) need rate limiting and retry logic

---

### 4. SQLAlchemy Async with PostgreSQL

**Decision**: Use SQLAlchemy 2.0+ async mode with asyncpg driver, connection pooling via `create_async_engine`

**Rationale**:
- asyncpg is fastest async PostgreSQL driver for Python
- SQLAlchemy 2.0 async API fully supports asyncio patterns required by constitution
- Connection pooling prevents connection exhaustion under concurrent load
- Explicit session management with async context managers ensures proper cleanup

**Implementation Pattern**:
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# Engine with connection pooling
engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost/dbname",
    pool_size=20,          # Max 20 concurrent connections
    max_overflow=10,       # Allow 10 additional connections under load
    pool_pre_ping=True,    # Verify connection before use
    echo=False             # Set True for query debugging
)

# Session factory
async_session_factory = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

# Usage in handlers/services
async def get_user_subscription(user_id: int) -> Subscription | None:
    async with async_session_factory() as session:
        result = await session.execute(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.status == "active")
        )
        return result.scalar_one_or_none()
```

**Alternatives Considered**:
- psycopg3 async: Viable but asyncpg has better performance benchmarks
- Synchronous SQLAlchemy with threading: Violates constitution async requirement
- Raw asyncpg without ORM: Rejected for loss of ORM benefits (migrations, relationships)

**Migration Management**:
- Alembic configured for async engine: `run_async` wrapper in `env.py`
- Auto-generate migrations from model changes: `alembic revision --autogenerate`
- Apply migrations: `alembic upgrade head`

---

### 5. Environment Configuration with pydantic-settings

**Decision**: Use pydantic-settings `BaseSettings` class for type-safe .env loading

**Rationale**:
- Type validation at startup prevents runtime errors from misconfigured env vars
- Automatic .env file loading via `python-dotenv` integration
- Clear error messages for missing required configuration
- IDE autocomplete for config attributes

**Implementation Pattern**:
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    # Bot configuration
    bot_token: str
    admin_ids: list[int]  # Comma-separated in .env: "123,456,789"
    
    # Database
    database_url: str  # postgresql+asyncpg://user:pass@host/db
    
    # Payment
    lava_api_key: str
    lava_webhook_secret: str
    
    # Channel
    private_channel_id: str  # e.g., "@channelname" or "-100123456789"
    
    # Partner program
    partner_commission_rate: float = 0.20  # Default 20%

# Load config at startup
config = Settings()
```

**Alternatives Considered**:
- os.environ direct access: Rejected for lack of validation and type safety
- ConfigParser (ini files): Rejected because .env is industry standard
- Custom JSON config: Rejected because secrets shouldn't be committed

**.env.example Template**:
```bash
# Bot Configuration
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_IDS=123456789,987654321

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/telegram_bot

# Payment Provider (lava.top)
LAVA_API_KEY=your_api_key_here
LAVA_WEBHOOK_SECRET=your_webhook_secret

# Telegram Channel
PRIVATE_CHANNEL_ID=@your_channel_name

# Partner Program
PARTNER_COMMISSION_RATE=0.20
```

---

### 6. Idempotent Webhook Processing

**Decision**: Store webhook idempotency keys in database and check before processing

**Rationale**:
- Payment providers may send duplicate webhooks due to network retries
- Processing same payment twice would incorrectly extend subscription or double-credit commission
- Idempotency keys provided by lava.top ensure exactly-once processing semantics

**Implementation Pattern**:
```python
from sqlalchemy import select
from models.payment import Payment

async def process_payment_webhook(webhook_data: dict) -> dict:
    """
    Process payment webhook with idempotency guarantee.
    
    Returns:
        dict: Processing result with status
    """
    idempotency_key = webhook_data.get("order_id")  # lava.top unique order ID
    
    async with async_session_factory() as session:
        # Check if already processed
        existing_payment = await session.execute(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        if existing_payment.scalar_one_or_none():
            return {"status": "duplicate", "message": "Already processed"}
        
        # Begin transaction
        async with session.begin():
            # Create payment record (locks this idempotency_key)
            payment = Payment(
                idempotency_key=idempotency_key,
                amount=webhook_data["amount"],
                user_id=webhook_data["user_id"],
                status="success"
            )
            session.add(payment)
            await session.flush()  # Acquire DB lock
            
            # Process business logic
            await extend_subscription(session, webhook_data)
            await credit_partner_if_referral(session, webhook_data)
            
            # Commit transaction
            await session.commit()
    
    return {"status": "processed"}
```

**Database Constraint**:
```python
# In Payment model
class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True)
    idempotency_key = Column(String, unique=True, nullable=False, index=True)
    # ... other fields
```

**Alternatives Considered**:
- Redis for idempotency tracking: Adds infrastructure dependency, database sufficient
- Application-level locks (asyncio.Lock): Not durable across restarts
- No idempotency checks: Unacceptable, would cause financial errors

---

### 7. Error Handling for Payment Failures

**Decision**: Implement 3-day grace period with explicit status tracking and retry notifications

**Rationale**:
- Payment failures can be temporary (insufficient funds, expired card)
- Immediate subscription cancellation creates poor user experience
- Grace period allows time for user to update payment method
- Clear status tracking enables targeted notifications

**Implementation Pattern**:
```python
from datetime import datetime, timedelta
from enum import Enum

class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    GRACE_PERIOD = "grace_period"  # Payment failed but still has access
    EXPIRED = "expired"

async def handle_payment_failure_webhook(webhook_data: dict):
    """
    Handle failed recurring payment with grace period logic.
    """
    user_id = webhook_data["user_id"]
    failure_reason = webhook_data.get("failure_reason", "Unknown")
    
    async with async_session_factory() as session:
        user = await get_user_by_telegram_id(session, user_id)
        
        # Mark status as grace period
        user.status = SubscriptionStatus.GRACE_PERIOD
        user.grace_period_end = datetime.now() + timedelta(days=3)
        await session.commit()
        
        # Send notification
        await bot.send_message(
            user_id,
            f"⚠️ Не удалось продлить подписку: {failure_reason}\n\n"
            "У вас есть 3 дня для обновления способа оплаты. "
            "После этого доступ к каналу будет закрыт.",
            reply_markup=get_update_payment_keyboard()
        )

async def check_grace_period_expirations():
    """
    Periodic task to expire subscriptions after grace period ends.
    Run every 5 minutes by APScheduler.
    """
    async with async_session_factory() as session:
        expired_users = await session.execute(
            select(User)
            .where(User.status == SubscriptionStatus.GRACE_PERIOD)
            .where(User.grace_period_end < datetime.now())
        )
        
        for user in expired_users.scalars():
            user.status = SubscriptionStatus.EXPIRED
            await revoke_channel_access(bot, user.telegram_id, config.private_channel_id)
            await send_expiration_notification(user)
        
        await session.commit()
```

**User Experience Flow**:
1. Recurring payment fails → Status: GRACE_PERIOD → Immediate notification with update link
2. User updates payment within 3 days → Manual retry or wait for next billing cycle
3. Grace period expires → Status: EXPIRED → Remove from channel → Send expiration reminder

**Alternatives Considered**:
- No grace period (immediate expiration): Creates poor UX for temporary failures
- Longer grace period (7+ days): Reduces urgency, risk of prolonged free access
- Automatic retry without user notification: User may not know payment method needs updating

---

## Summary of Technical Decisions

| Area | Technology/Pattern | Key Benefit |
|------|-------------------|-------------|
| Payment Integration | lava.top webhooks with idempotency | Real-time processing, duplicate prevention |
| Task Scheduling | APScheduler (AsyncIOScheduler) | Non-blocking periodic tasks, reminder scheduling |
| Channel Access | Single-use invite links | Security against link sharing |
| Database | SQLAlchemy async + asyncpg | High concurrency, connection pooling |
| Configuration | pydantic-settings | Type-safe env loading |
| Webhook Processing | Idempotency keys in DB | Exactly-once semantics |
| Payment Failures | 3-day grace period | Better UX, time for resolution |

## Open Questions for Implementation

None remaining. All technical unknowns have been researched and decisions documented.

## References

- aiogram 3.13.1 documentation: https://docs.aiogram.dev/en/latest/
- SQLAlchemy async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- APScheduler: https://apscheduler.readthedocs.io/
- Telegram Bot API: https://core.telegram.org/bots/api
- lava.top API: (provider-specific documentation)

