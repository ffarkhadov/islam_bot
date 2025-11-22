# 🚀 Руководство по деплою Telegram Bot

## Шаг 1: Создание репозитория на GitHub

1. Откройте браузер и перейдите на https://github.com/new
2. Введите название репозитория: `telegram-subscription-bot` (или любое другое)
3. Выберите видимость:
   - **Private** (рекомендуется) - только вы можете видеть репозиторий
   - **Public** - публичный репозиторий
4. **НЕ ДОБАВЛЯЙТЕ** README, .gitignore или лицензию (они уже есть в проекте)
5. Нажмите "Create repository"
6. Скопируйте URL репозитория (например: `https://github.com/username/telegram-subscription-bot.git`)

### После создания репозитория выполните в PowerShell:

```powershell
cd C:\Users\tovar\Desktop\islam_c1
git remote add origin https://github.com/ВАШ_USERNAME/telegram-subscription-bot.git
git branch -M main
git push -u origin main
```

---

## Шаг 2: Подключение к серверу через Remote-SSH

### Метод 1: Через Command Palette (рекомендуется)

1. Нажмите `F1` или `Ctrl+Shift+P`
2. Введите: `Remote-SSH: Connect to Host...`
3. Выберите: `telegram-bot-server`
4. Введите пароль: `y4i!4ggCSRAx`
5. Дождитесь подключения (появится "SSH: telegram-bot-server" в левом нижнем углу)

### Метод 2: Через кнопку в интерфейсе

1. Нажмите на зеленую кнопку в левом нижнем углу (><)
2. Выберите "Connect to Host..."
3. Выберите `telegram-bot-server`
4. Введите пароль: `y4i!4ggCSRAx`

---

## Шаг 3: Деплой на сервер

После успешного подключения к серверу через Remote-SSH:

### 3.1 Откройте терминал на сервере

В Cursor: `Terminal > New Terminal` (или `Ctrl+~`)

### 3.2 Установите Git (если не установлен)

```bash
sudo apt update
sudo apt install -y git
```

### 3.3 Клонируйте репозиторий

```bash
cd /opt
sudo mkdir telegram_bot
sudo chown $USER:$USER telegram_bot
cd telegram_bot

# Замените URL на ваш репозиторий!
git clone https://github.com/ВАШ_USERNAME/telegram-subscription-bot.git .
```

### 3.4 Запустите скрипт автоматического деплоя

```bash
chmod +x deploy.sh
./deploy.sh
```

Скрипт автоматически:
- ✅ Обновит систему
- ✅ Установит Python 3.12
- ✅ Установит PostgreSQL
- ✅ Создаст виртуальное окружение
- ✅ Установит зависимости
- ✅ Создаст базу данных
- ✅ Создаст файл .env
- ✅ Запустит миграции
- ✅ Создаст systemd сервис
- ✅ Запустит бота

### 3.5 Настройте .env файл

```bash
nano /opt/telegram_bot/.env
```

Заполните реальные данные:
- `BOT_TOKEN` - токен от @BotFather
- `ADMIN_IDS` - ваш Telegram ID
- `LAVA_API_KEY`, `LAVA_API_SECRET`, `LAVA_WEBHOOK_SECRET` - данные от lava.top
- `PRIVATE_CHANNEL_ID` - ID вашего приватного канала

Сохраните: `Ctrl+O`, `Enter`, `Ctrl+X`

### 3.6 Перезапустите бота

```bash
sudo systemctl restart telegram-bot
```

### 3.7 Проверьте статус

```bash
sudo systemctl status telegram-bot
```

Если статус "active (running)" - всё отлично! ✅

### 3.8 Просмотр логов в реальном времени

```bash
sudo journalctl -u telegram-bot -f
```

Для выхода: `Ctrl+C`

---

## Полезные команды

### Управление ботом

```bash
# Запустить бота
sudo systemctl start telegram-bot

# Остановить бота
sudo systemctl stop telegram-bot

# Перезапустить бота
sudo systemctl restart telegram-bot

# Статус бота
sudo systemctl status telegram-bot

# Логи (последние 100 строк)
sudo journalctl -u telegram-bot -n 100

# Логи в реальном времени
sudo journalctl -u telegram-bot -f
```

### Обновление бота

```bash
cd /opt/telegram_bot
chmod +x update.sh
./update.sh
```

Или вручную:

```bash
cd /opt/telegram_bot
git pull origin main
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
sudo systemctl restart telegram-bot
```

### База данных

```bash
# Подключиться к PostgreSQL
sudo -u postgres psql telegram_bot

# Посмотреть таблицы
\dt

# Выйти
\q
```

---

## Проверка работы

1. **Проверьте статус сервиса:**
   ```bash
   sudo systemctl status telegram-bot
   ```
   Должно быть: `Active: active (running)`

2. **Проверьте логи:**
   ```bash
   sudo journalctl -u telegram-bot -n 50
   ```
   Не должно быть ошибок

3. **Проверьте бота в Telegram:**
   - Откройте вашего бота в Telegram
   - Отправьте `/start`
   - Должно прийти приветственное сообщение

---

## Решение проблем

### Бот не запускается

```bash
# Проверьте логи
sudo journalctl -u telegram-bot -n 100

# Проверьте .env файл
cat /opt/telegram_bot/.env

# Проверьте права доступа
ls -la /opt/telegram_bot/

# Попробуйте запустить вручную для отладки
cd /opt/telegram_bot
source venv/bin/activate
python -m bot.main
```

### База данных недоступна

```bash
# Проверьте статус PostgreSQL
sudo systemctl status postgresql

# Запустите PostgreSQL
sudo systemctl start postgresql

# Проверьте подключение
sudo -u postgres psql -l
```

### Нет прав доступа

```bash
sudo chown -R $USER:$USER /opt/telegram_bot
chmod +x /opt/telegram_bot/*.sh
```

---

## Безопасность

### 1. Создайте нового пользователя (рекомендуется)

```bash
# Вместо root используйте отдельного пользователя
sudo adduser telegram_bot
sudo usermod -aG sudo telegram_bot
```

### 2. Настройте firewall

```bash
sudo ufw allow 22/tcp  # SSH
sudo ufw allow 80/tcp  # HTTP (если нужен webhook)
sudo ufw allow 443/tcp # HTTPS (если нужен webhook)
sudo ufw enable
```

### 3. Регулярные бэкапы базы данных

```bash
# Создайте скрипт бэкапа
nano /opt/telegram_bot/backup.sh
```

Содержимое:
```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
sudo -u postgres pg_dump telegram_bot > /opt/telegram_bot/backups/backup_$DATE.sql
find /opt/telegram_bot/backups -name "backup_*.sql" -mtime +7 -delete
```

Сделайте исполняемым:
```bash
chmod +x /opt/telegram_bot/backup.sh
```

Добавьте в cron (ежедневно в 3 утра):
```bash
crontab -e
```
Добавьте строку:
```
0 3 * * * /opt/telegram_bot/backup.sh
```

---

## Мониторинг

### Проверка работоспособности

Создайте простой мониторинг скрипт:

```bash
nano /opt/telegram_bot/health_check.sh
```

```bash
#!/bin/bash
if systemctl is-active --quiet telegram-bot; then
    echo "✅ Bot is running"
else
    echo "❌ Bot is down! Restarting..."
    sudo systemctl restart telegram-bot
    echo "Bot restarted at $(date)" >> /opt/telegram_bot/restart_log.txt
fi
```

Добавьте в cron (каждые 5 минут):
```bash
*/5 * * * * /opt/telegram_bot/health_check.sh
```

---

## Структура на сервере

```
/opt/telegram_bot/
├── bot/                 # Код бота
├── alembic/            # Миграции
├── venv/               # Виртуальное окружение
├── .env                # Конфигурация (СЕКРЕТНО!)
├── deploy.sh           # Скрипт деплоя
├── update.sh           # Скрипт обновления
├── requirements.txt    # Зависимости
└── backups/           # Бэкапы БД (создайте вручную)
```

---

## Контакты и поддержка

Если что-то пошло не так:
1. Проверьте логи: `sudo journalctl -u telegram-bot -f`
2. Проверьте статус: `sudo systemctl status telegram-bot`
3. Проверьте .env файл
4. Попробуйте перезапустить: `sudo systemctl restart telegram-bot`

---

**Готово! Ваш бот теперь работает на сервере 24/7** 🎉

