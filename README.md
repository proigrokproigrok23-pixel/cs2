# 🎮 CS2 Tournament Manager Bot

Telegram-бот для управления турнирами по CS2.  
Поддерживает форматы **BO1** и **BO3**, систему **Veto**, монетку и счёт матчей.

---

## ⚙️ Функционал

- `/start` — главная панель управления (только для админа)
- `/addmatch Team1 Team2 BO3` — создать матч
- Veto через inline-кнопки (ban / pick / decider)
- 🎲 Монетка — кто пикает первым (из главного меню)
- 🎲 Монетка T/CT — во время матча
- Счёт матча вручную
- Сохранение данных в `cs2_tournament.json`

---

## 🚀 Деплой на Railway

### 1. GitHub

```bash
git init
git add .
git commit -m "init: CS2 tournament bot"
git branch -M main
git remote add origin https://github.com/ВАШ_ЮЗЕРНЕЙМ/cs2-tournament-bot.git
git push -u origin main
```

### 2. Railway

1. Зайди на [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**
2. Выбери репозиторий `cs2-tournament-bot`
3. Перейди в **Variables** и добавь:

| Variable   | Value                        |
|------------|------------------------------|
| `BOT_TOKEN` | токен от @BotFather          |
| `ADMIN_ID`  | твой числовой Telegram ID    |

4. Railway сам запустит бота — никаких дополнительных настроек не нужно.

---

## 💻 Локальный запуск

```bash
pip install -r requirements.txt

# Windows
set BOT_TOKEN=ваш_токен
set ADMIN_ID=ваш_id
python bot.py

# Linux / Mac
BOT_TOKEN=ваш_токен ADMIN_ID=ваш_id python bot.py
```

---

## 📦 Структура

```
cs2-tournament-bot/
├── bot.py               # основной код бота
├── requirements.txt     # зависимости
├── Procfile             # Railway worker
├── railway.toml         # конфиг Railway
├── .gitignore
└── README.md
```

---

## 🗺️ Маппул (Active Duty)

Mirage · Inferno · Nuke · Dust2 · Anubis · Ancient · Overpass
