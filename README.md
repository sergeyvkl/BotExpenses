# 💸 BotExpenses

[Русский](#русский) | [English](#english)

---

## Русский

**BotExpenses** — простой Telegram-бот для учёта расходов.

Пишешь `кофе 300` → выбираешь категорию кнопкой → расход записан. Всё внутри Telegram, никаких сайтов и приложений.

### Возможности

- Ввод расхода одной строкой: последнее число — сумма, остальное — комментарий (`такси 1000`, `продукты в пятёрочке 2500`).
- Inline-кнопки с категориями (эмодзи + название).
- 10 базовых категорий создаются автоматически при первом `/start`.
- Своя категория в один тап (кнопка «➕ Своя категория»).
- Статистика по категориям за месяц / неделю / всё время (`/stats`).
- Последние записи (`/last`), управление категориями (`/categories`).
- У каждого пользователя свои категории и свои расходы.
- Хранилище — один файл `expenses.db` (SQLite).

### Установка и запуск

1. Получи токен у [@BotFather](https://t.me/BotFather) (команда `/newbot`).

2. Установи зависимости:

   ```bash
   pip install -r requirements.txt
   ```

   Рекомендуется в виртуальном окружении:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Создай файл `.env` рядом с `bot.py`:

   ```
   BOT_TOKEN=сюда_твой_токен
   ```

   (можно скопировать из `.env.example`). Либо задай переменную окружения `BOT_TOKEN`.

4. Запусти:

   ```bash
   python bot.py
   ```

Готово. Открывай бота в Telegram и пиши `кофе 300`.

### Как пользоваться

| Действие | Что делать |
|----------|-----------|
| Записать расход | Написать `название сумма`, например `кофе 300` |
| Выбрать категорию | Нажать inline-кнопку под сообщением |
| Своя категория | Кнопка «➕ Своя категория», затем прислать `🍺 Бары` |
| Статистика | `/stats` |
| Последние записи | `/last` |
| Категории (добавить/удалить) | `/categories` |

### Файлы

- `bot.py` — логика бота и обработчики.
- `database.py` — работа с SQLite.
- `config.py` — токен, путь к БД, базовые категории.
- `expenses.db` — база данных (создаётся сама при первом запуске).

---

## English

**BotExpenses** is a simple Telegram bot for tracking personal expenses.

Type `coffee 300` → pick a category with a button → the expense is logged. Everything happens inside Telegram — no websites, no separate apps.

### Features

- One-line expense input: the last number in the message is the amount, everything else is the note (`taxi 1000`, `groceries at the store 2500`).
- Inline buttons for categories (emoji + name).
- 10 default categories are created automatically on first `/start`.
- Add a custom category in one tap (the "➕ Custom category" button).
- Spending stats by category for month / week / all time (`/stats`).
- Recent entries (`/last`), category management (`/categories`).
- Each user has their own categories and their own expenses.
- Storage is a single `expenses.db` file (SQLite).

### Setup and run

1. Get a token from [@BotFather](https://t.me/BotFather) (the `/newbot` command).

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

   A virtual environment is recommended:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Create a `.env` file next to `bot.py`:

   ```
   BOT_TOKEN=your_token_here
   ```

   (you can copy it from `.env.example`), or set the `BOT_TOKEN` environment variable directly.

4. Run it:

   ```bash
   python bot.py
   ```

Done. Open the bot in Telegram and type `coffee 300`.

### How to use

| Action | What to do |
|--------|-----------|
| Log an expense | Type `name amount`, e.g. `coffee 300` |
| Pick a category | Tap the inline button under the message |
| Custom category | Tap "➕ Custom category", then send `🍺 Bars` |
| Stats | `/stats` |
| Recent entries | `/last` |
| Manage categories (add/delete) | `/categories` |

### Files

- `bot.py` — bot logic and handlers.
- `database.py` — SQLite access layer.
- `config.py` — token, DB path, default categories.
- `expenses.db` — the database (created automatically on first run).


---

Автор — Сергей Клюйков · портфолио: [sergkl.ru](https://sergkl.ru/ru/)
