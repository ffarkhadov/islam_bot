#!/bin/bash

# Quick update script for telegram bot
# Run this to pull latest changes and restart the bot

set -e

APP_DIR="/opt/telegram_bot"

echo "=== Updating Telegram Bot ==="
echo ""

cd $APP_DIR

# Pull latest changes
echo "1. Pulling latest changes..."
git pull origin main

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
echo "2. Updating dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run migrations
echo "3. Running database migrations..."
alembic upgrade head

# Restart service
echo "4. Restarting bot service..."
sudo systemctl restart telegram-bot

# Show status
echo ""
echo "=== Bot Status ==="
sudo systemctl status telegram-bot --no-pager

echo ""
echo "Update complete! Use 'sudo journalctl -u telegram-bot -f' to view logs"

