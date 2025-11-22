#!/bin/bash

# Telegram Bot Deployment Script
# This script sets up the bot on a fresh Ubuntu/Debian server

set -e

echo "=== Telegram Bot Deployment Script ==="
echo ""

# Update system packages
echo "1. Updating system packages..."
sudo apt update
sudo apt upgrade -y

# Install Python 3.12 and dependencies
echo "2. Installing Python 3.12 and system dependencies..."
sudo apt install -y python3.12 python3.12-venv python3.12-dev python3-pip
sudo apt install -y postgresql postgresql-contrib nginx git

# Create application directory
echo "3. Creating application directory..."
APP_DIR="/opt/telegram_bot"
sudo mkdir -p $APP_DIR
sudo chown $USER:$USER $APP_DIR

# Clone repository (will be updated after repo is created)
echo "4. Setting up application code..."
cd $APP_DIR

# Create virtual environment
echo "5. Creating Python virtual environment..."
python3.12 -m venv venv
source venv/bin/activate

# Install dependencies
echo "6. Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Setup PostgreSQL database
echo "7. Setting up PostgreSQL database..."
sudo -u postgres psql <<EOF
CREATE DATABASE telegram_bot;
CREATE USER telegram_bot_user WITH PASSWORD 'secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE telegram_bot TO telegram_bot_user;
\q
EOF

# Create .env file
echo "8. Creating .env file..."
cat > .env <<EOF
# Bot Configuration
BOT_TOKEN=your_bot_token_from_botfather
ADMIN_IDS=123456789

# Database
DATABASE_URL=postgresql+asyncpg://telegram_bot_user:secure_password_here@localhost:5432/telegram_bot

# Payment Provider
LAVA_API_KEY=your_lava_api_key
LAVA_API_SECRET=your_lava_api_secret
LAVA_WEBHOOK_SECRET=your_lava_webhook_secret

# Telegram Channel
PRIVATE_CHANNEL_ID=-1001234567890

# Partner Program
PARTNER_COMMISSION_RATE=0.20
EOF

echo ""
echo "⚠️  IMPORTANT: Edit $APP_DIR/.env with your actual credentials!"
echo ""

# Run database migrations
echo "9. Running database migrations..."
alembic upgrade head

# Seed initial data
echo "10. Seeding database with initial tariffs..."
python -m bot.scripts.seed_tariffs

# Create systemd service
echo "11. Creating systemd service..."
sudo tee /etc/systemd/system/telegram-bot.service > /dev/null <<EOF
[Unit]
Description=Telegram Subscription Bot
After=network.target postgresql.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$APP_DIR
Environment="PATH=$APP_DIR/venv/bin"
ExecStart=$APP_DIR/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
echo "12. Enabling and starting telegram-bot service..."
sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot

# Check service status
echo ""
echo "=== Service Status ==="
sudo systemctl status telegram-bot --no-pager

echo ""
echo "=== Deployment Complete! ==="
echo ""
echo "Next steps:"
echo "1. Edit /opt/telegram_bot/.env with your credentials"
echo "2. Restart the service: sudo systemctl restart telegram-bot"
echo "3. View logs: sudo journalctl -u telegram-bot -f"
echo ""
echo "Useful commands:"
echo "  - Start bot:   sudo systemctl start telegram-bot"
echo "  - Stop bot:    sudo systemctl stop telegram-bot"
echo "  - Restart bot: sudo systemctl restart telegram-bot"
echo "  - View logs:   sudo journalctl -u telegram-bot -f"
echo "  - Bot status:  sudo systemctl status telegram-bot"
echo ""

