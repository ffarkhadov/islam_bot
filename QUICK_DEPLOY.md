# ⚡ Быстрый деплой - Чеклист

## ✅ Шаг 1: GitHub (2 минуты)

1. Откройте: https://github.com/new
2. Название: `telegram-subscription-bot`
3. Выберите Private
4. НЕ добавляйте README/gitignore
5. Нажмите "Create repository"
6. Скопируйте URL

**Затем в PowerShell:**
```powershell
cd C:\Users\tovar\Desktop\islam_c1
git remote add origin ВАШ_URL_РЕПОЗИТОРИЯ
git branch -M main
git push -u origin main
```

---

## ✅ Шаг 2: Подключение к серверу (1 минута)

1. В Cursor нажмите `F1`
2. Введите: `Remote-SSH: Connect to Host`
3. Выберите: `telegram-bot-server`
4. Пароль: `y4i!4ggCSRAx`
5. Дождитесь подключения

---

## ✅ Шаг 3: Деплой (10 минут)

**В терминале на сервере:**

```bash
# 1. Установка Git
sudo apt update && sudo apt install -y git

# 2. Клонирование репозитория
cd /opt
sudo mkdir telegram_bot && sudo chown $USER:$USER telegram_bot
cd telegram_bot
git clone ВАШ_URL_РЕПОЗИТОРИЯ .

# 3. Автоматический деплой
chmod +x deploy.sh
./deploy.sh

# 4. Настройка .env
nano .env
# Заполните реальные данные!
# Ctrl+O, Enter, Ctrl+X для сохранения

# 5. Перезапуск
sudo systemctl restart telegram-bot

# 6. Проверка
sudo systemctl status telegram-bot
```

---

## 🔥 Важные данные для .env

```bash
BOT_TOKEN=получите от @BotFather
ADMIN_IDS=ваш_telegram_id
PRIVATE_CHANNEL_ID=-100xxxxxxxxx
LAVA_API_KEY=от lava.top
LAVA_API_SECRET=от lava.top  
LAVA_WEBHOOK_SECRET=от lava.top
```

---

## 🛠️ Частые команды

```bash
# Логи в реальном времени
sudo journalctl -u telegram-bot -f

# Перезапуск бота
sudo systemctl restart telegram-bot

# Обновление бота
cd /opt/telegram_bot && ./update.sh
```

---

## 📱 Проверка

1. Откройте бота в Telegram
2. Отправьте `/start`
3. Должно прийти приветствие ✅

**Готово!** 🎉

_Подробная инструкция: [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)_

