"""Вся работа с SQLite. Асинхронно через aiosqlite, чтобы дружить с aiogram."""
import aiosqlite

from config import DB_PATH, DEFAULT_CATEGORIES


async def init_db() -> None:
    """Создаём таблицы, если их ещё нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id  INTEGER NOT NULL,
                emoji    TEXT NOT NULL,
                name     TEXT NOT NULL
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                amount       REAL NOT NULL,
                comment      TEXT NOT NULL,
                category_id  INTEGER NOT NULL,
                created_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
            """
        )
        await db.commit()


async def ensure_user_categories(user_id: int) -> None:
    """Первый заход пользователя — заводим ему 10 базовых категорий."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM categories WHERE user_id = ?", (user_id,)
        )
        (count,) = await cur.fetchone()
        if count == 0:
            await db.executemany(
                "INSERT INTO categories (user_id, emoji, name) VALUES (?, ?, ?)",
                [(user_id, emoji, name) for emoji, name in DEFAULT_CATEGORIES],
            )
            await db.commit()


async def get_categories(user_id: int) -> list[tuple[int, str, str]]:
    """Список категорий пользователя: (id, emoji, name)."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, emoji, name FROM categories WHERE user_id = ? ORDER BY id",
            (user_id,),
        )
        return await cur.fetchall()


async def get_category(user_id: int, category_id: int) -> tuple[int, str, str] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, emoji, name FROM categories WHERE user_id = ? AND id = ?",
            (user_id, category_id),
        )
        return await cur.fetchone()


async def add_category(user_id: int, emoji: str, name: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT INTO categories (user_id, emoji, name) VALUES (?, ?, ?)",
            (user_id, emoji, name),
        )
        await db.commit()
        return cur.lastrowid


async def delete_category(user_id: int, category_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM categories WHERE user_id = ? AND id = ?",
            (user_id, category_id),
        )
        await db.commit()


async def add_expense(user_id: int, amount: float, comment: str, category_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO expenses (user_id, amount, comment, category_id) VALUES (?, ?, ?, ?)",
            (user_id, amount, comment, category_id),
        )
        await db.commit()


async def stats_by_category(user_id: int, period: str) -> tuple[list[tuple[str, str, float, int]], float]:
    """Сумма расходов по категориям за период ('month' | 'week' | 'all').

    Возвращает: список (emoji, name, сумма, кол-во) отсортированный по сумме, и общий итог.
    """
    if period == "month":
        where = "AND e.created_at >= date('now', 'localtime', 'start of month')"
    elif period == "week":
        where = "AND e.created_at >= date('now', 'localtime', '-6 days')"
    else:  # all
        where = ""

    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            f"""
            SELECT c.emoji, c.name, SUM(e.amount) AS total, COUNT(*) AS cnt
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.user_id = ? {where}
            GROUP BY e.category_id
            ORDER BY total DESC
            """,
            (user_id,),
        )
        rows = await cur.fetchall()
    total = sum(r[2] for r in rows)
    return rows, total


async def recent_expenses(user_id: int, limit: int = 10) -> list[tuple[float, str, str, str, str]]:
    """Последние расходы: (amount, comment, emoji, name, created_at)."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            SELECT e.amount, e.comment, c.emoji, c.name, e.created_at
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.user_id = ?
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        )
        return await cur.fetchall()
