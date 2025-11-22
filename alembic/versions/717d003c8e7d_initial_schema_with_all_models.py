"""Initial schema with all models

Revision ID: 717d003c8e7d
Revises: 
Create Date: 2025-11-22 06:46:53.035196

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '717d003c8e7d'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create enum types
    subscription_status_enum = postgresql.ENUM('guest', 'active', 'grace_period', 'expired', name='subscriptionstatus')
    payment_method_enum = postgresql.ENUM('card', 'crypto', name='paymentmethod')
    payment_status_enum = postgresql.ENUM('pending', 'success', 'failed', name='paymentstatus')
    withdrawal_status_enum = postgresql.ENUM('new', 'approved', 'rejected', name='withdrawalstatus')
    broadcast_segment_enum = postgresql.ENUM('all', 'active_subscribers', 'non_subscribers', 'expired_only', 'never_paid', name='broadcastsegment')
    broadcast_status_enum = postgresql.ENUM('draft', 'scheduled', 'sending', 'completed', name='broadcaststatus')
    
    subscription_status_enum.create(op.get_bind())
    payment_method_enum.create(op.get_bind())
    payment_status_enum.create(op.get_bind())
    withdrawal_status_enum.create(op.get_bind())
    broadcast_segment_enum.create(op.get_bind())
    broadcast_status_enum.create(op.get_bind())
    
    # Create users table
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('telegram_id', sa.BigInteger(), nullable=False),
        sa.Column('username', sa.String(length=255), nullable=True),
        sa.Column('status', subscription_status_enum, nullable=False, server_default='guest'),
        sa.Column('subscription_end_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('grace_period_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('payment_profile_id', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_user_telegram_id', 'users', ['telegram_id'], unique=True)
    op.create_index('idx_user_status', 'users', ['status'])
    op.create_index('idx_user_subscription_end', 'users', ['subscription_end_at'])
    op.create_index('idx_user_grace_period_end', 'users', ['grace_period_end'])
    
    # Create tariffs table
    op.create_table('tariffs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('duration_months', sa.Integer(), nullable=False),
        sa.Column('price_rub', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name')
    )
    
    # Insert initial tariff data
    op.execute("""
        INSERT INTO tariffs (name, duration_months, price_rub) VALUES
        ('1 месяц – 1500 руб', 1, 1500),
        ('6 месяцев – 8000 руб', 6, 8000),
        ('12 месяцев – 10000 руб', 12, 10000)
    """)
    
    # Create subscriptions table
    op.create_table('subscriptions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('tariff_id', sa.Integer(), nullable=False),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('payment_method', payment_method_enum, nullable=False),
        sa.Column('is_recurring', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['tariff_id'], ['tariffs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_subscription_user_id', 'subscriptions', ['user_id'])
    op.create_index('idx_subscription_end_date', 'subscriptions', ['end_date'])
    
    # Create payments table
    op.create_table('payments',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('idempotency_key', sa.String(length=255), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('subscription_id', sa.Integer(), nullable=True),
        sa.Column('amount_rub', sa.Integer(), nullable=False),
        sa.Column('payment_method', payment_method_enum, nullable=False),
        sa.Column('payment_profile_id', sa.String(length=255), nullable=True),
        sa.Column('status', payment_status_enum, nullable=False),
        sa.Column('referral_code', sa.String(length=50), nullable=True),
        sa.Column('partner_commission_rub', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['subscription_id'], ['subscriptions.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_payment_idempotency_key', 'payments', ['idempotency_key'], unique=True)
    op.create_index('idx_payment_user_id', 'payments', ['user_id'])
    op.create_index('idx_payment_referral_code', 'payments', ['referral_code'])
    
    # Create partners table
    op.create_table('partners',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('referral_code', sa.String(length=50), nullable=False),
        sa.Column('total_referrals', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_earned_rub', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('available_balance_rub', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_partner_referral_code', 'partners', ['referral_code'], unique=True)
    op.create_index('idx_partner_user_id', 'partners', ['user_id'], unique=True)
    
    # Create referrals table
    op.create_table('referrals',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('partner_id', sa.Integer(), nullable=False),
        sa.Column('referred_user_id', sa.Integer(), nullable=False),
        sa.Column('subscription_id', sa.Integer(), nullable=True),
        sa.Column('commission_rub', sa.Integer(), nullable=False),
        sa.Column('commission_rate', sa.Float(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], ),
        sa.ForeignKeyConstraint(['referred_user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['subscription_id'], ['subscriptions.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_referral_partner_id', 'referrals', ['partner_id'])
    op.create_index('idx_referral_referred_user_id', 'referrals', ['referred_user_id'])
    
    # Create partner_withdrawals table
    op.create_table('partner_withdrawals',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('partner_id', sa.Integer(), nullable=False),
        sa.Column('amount_rub', sa.Integer(), nullable=False),
        sa.Column('payment_details', sa.Text(), nullable=False),
        sa.Column('status', withdrawal_status_enum, nullable=False, server_default='new'),
        sa.Column('admin_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processed_by_admin_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['partner_id'], ['partners.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_withdrawal_partner_id', 'partner_withdrawals', ['partner_id'])
    op.create_index('idx_withdrawal_status', 'partner_withdrawals', ['status'])
    
    # Create activation_links table
    op.create_table('activation_links',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=100), nullable=False),
        sa.Column('max_activations', sa.Integer(), nullable=False),
        sa.Column('current_activations', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('duration_months', sa.Integer(), nullable=False),
        sa.Column('created_by_admin_id', sa.Integer(), nullable=False),
        sa.Column('expiry_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_activation_code', 'activation_links', ['code'], unique=True)
    
    # Create broadcasts table
    op.create_table('broadcasts',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('message_text', sa.Text(), nullable=True),
        sa.Column('media_file_id', sa.String(length=255), nullable=True),
        sa.Column('target_segment', broadcast_segment_enum, nullable=False),
        sa.Column('status', broadcast_status_enum, nullable=False, server_default='draft'),
        sa.Column('scheduled_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('recipient_count', sa.Integer(), nullable=True),
        sa.Column('created_by_admin_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_broadcast_status', 'broadcasts', ['status'])
    op.create_index('idx_broadcast_scheduled_time', 'broadcasts', ['scheduled_time'])


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_table('broadcasts')
    op.drop_table('activation_links')
    op.drop_table('partner_withdrawals')
    op.drop_table('referrals')
    op.drop_table('partners')
    op.drop_table('payments')
    op.drop_table('subscriptions')
    op.drop_table('tariffs')
    op.drop_table('users')
    
    # Drop enum types
    op.execute('DROP TYPE IF EXISTS broadcaststatus')
    op.execute('DROP TYPE IF EXISTS broadcastsegment')
    op.execute('DROP TYPE IF EXISTS withdrawalstatus')
    op.execute('DROP TYPE IF EXISTS paymentstatus')
    op.execute('DROP TYPE IF EXISTS paymentmethod')
    op.execute('DROP TYPE IF EXISTS subscriptionstatus')

