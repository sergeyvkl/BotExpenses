"""Минимальная конфигурация: читаем токен из переменной окружения или из файла .env."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "expenses.db"


def _load_env_file() -> None:
    """Простенький загрузчик .env, чтобы не тянуть лишних зависимостей."""
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()

# 10 базовых категорий (эмодзи + название). Создаются для каждого нового пользователя.
DEFAULT_CATEGORIES = [
    ("🍔", "Еда"),
    ("🛒", "Продукты"),
    ("🚕", "Транспорт"),
    ("🏠", "Дом"),
    ("💊", "Здоровье"),
    ("🎬", "Развлечения"),
    ("👕", "Одежда"),
    ("📱", "Связь"),
    ("🎁", "Подарки"),
    ("✈️", "Путешествия"),
]
