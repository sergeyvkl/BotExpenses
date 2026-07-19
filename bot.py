"""Telegram-бот для учёта расходов. Пишешь «кофе 300» — выбираешь категорию — записано.

Запуск:  python bot.py
Токен берётся из переменной окружения BOT_TOKEN или из файла .env (см. .env.example).
"""
import asyncio
import logging
import re

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import database as db
from config import BOT_TOKEN

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()

# Ожидающие подтверждения расходы: user_id -> (amount, comment).
# Храним в памяти — просто и легковесно. При перезапуске бота теряются только
# ещё не подтверждённые записи (доли секунды между вводом и нажатием кнопки).
pending: dict[int, tuple[float, str]] = {}

# Регулярка вытаскивает все числа (целые и дробные, точка или запятая).
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")


class NewCategory(StatesGroup):
    waiting_input = State()


# ─────────────────────────── Клавиатуры ───────────────────────────


def categories_keyboard(categories: list[tuple[int, str, str]]) -> InlineKeyboardMarkup:
    """Кнопки категорий по 2 в ряд + кнопка «Своя категория»."""
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for cid, emoji, name in categories:
        row.append(
            InlineKeyboardButton(text=f"{emoji} {name}", callback_data=f"pick:{cid}")
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="➕ Своя категория", callback_data="newcat")])
    rows.append([InlineKeyboardButton(text="✖️ Отмена", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def stats_period_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📅 Месяц", callback_data="stats:month"),
                InlineKeyboardButton(text="🗓 Неделя", callback_data="stats:week"),
                InlineKeyboardButton(text="∞ Всё время", callback_data="stats:all"),
            ]
        ]
    )


def categories_manage_keyboard(categories: list[tuple[int, str, str]]) -> InlineKeyboardMarkup:
    """Управление категориями: каждая кнопка удаляет категорию, снизу — добавить."""
    rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 {emoji} {name}", callback_data=f"delcat:{cid}"
            )
        ]
        for cid, emoji, name in categories
    ]
    rows.append([InlineKeyboardButton(text="➕ Добавить категорию", callback_data="newcat")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────────── Утилиты ───────────────────────────


def parse_expense(text: str) -> tuple[float, str] | None:
    """«кофе 300» -> (300.0, 'кофе'). Сумма — последнее число в строке."""
    numbers = list(NUMBER_RE.finditer(text))
    if not numbers:
        return None
    last = numbers[-1]
    amount = float(last.group().replace(",", "."))
    if amount <= 0:
        return None
    # Комментарий — вся строка без найденной суммы.
    comment = (text[: last.start()] + text[last.end():]).strip()
    if not comment:
        comment = "Без названия"
    return amount, comment


def fmt_money(value: float) -> str:
    """1234.5 -> '1 234.5', 1000.0 -> '1 000'."""
    text = f"{value:,.2f}".replace(",", " ")
    text = text.rstrip("0").rstrip(".")  # убираем лишние нули после точки
    return text


# ─────────────────────────── Команды ───────────────────────────


@dp.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await db.ensure_user_categories(message.from_user.id)
    await message.answer(
        "Привет! Я считаю твои расходы 💸\n\n"
        "Просто напиши <b>что и сколько</b>, например:\n"
        "• <code>кофе 300</code>\n"
        "• <code>такси 1000</code>\n"
        "• <code>продукты в пятёрочке 2500</code>\n\n"
        "Я предложу категорию — выбери её кнопкой, и расход запишется.\n\n"
        "Команды:\n"
        "/stats — статистика по расходам\n"
        "/last — последние записи\n"
        "/categories — управление категориями",
        parse_mode="HTML",
    )


@dp.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    await db.ensure_user_categories(message.from_user.id)
    await message.answer("За какой период показать статистику?", reply_markup=stats_period_keyboard())


@dp.message(Command("last"))
async def cmd_last(message: Message) -> None:
    rows = await db.recent_expenses(message.from_user.id)
    if not rows:
        await message.answer("Пока нет ни одной записи. Напиши, например, <code>кофе 300</code>", parse_mode="HTML")
        return
    lines = ["<b>Последние расходы:</b>\n"]
    for amount, comment, emoji, name, created_at in rows:
        date = created_at[5:16]  # 'MM-DD HH:MM'
        lines.append(f"{emoji} {fmt_money(amount)} ₽ — {comment} <i>({date})</i>")
    await message.answer("\n".join(lines), parse_mode="HTML")


@dp.message(Command("categories"))
async def cmd_categories(message: Message) -> None:
    await db.ensure_user_categories(message.from_user.id)
    categories = await db.get_categories(message.from_user.id)
    await message.answer(
        "<b>Твои категории.</b>\nНажми на категорию, чтобы удалить её, или добавь новую:",
        reply_markup=categories_manage_keyboard(categories),
        parse_mode="HTML",
    )


# ─────────────────────────── Ввод расхода ───────────────────────────


@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text(message: Message, state: FSMContext) -> None:
    # Если ждём ввод новой категории — обрабатываем отдельно.
    current = await state.get_state()
    if current == NewCategory.waiting_input.state:
        await process_new_category(message, state)
        return

    parsed = parse_expense(message.text)
    if parsed is None:
        await message.answer(
            "Не нашёл сумму 🤔 Напиши название и число, например: <code>кофе 300</code>",
            parse_mode="HTML",
        )
        return

    amount, comment = parsed
    await db.ensure_user_categories(message.from_user.id)
    pending[message.from_user.id] = (amount, comment)
    categories = await db.get_categories(message.from_user.id)
    await message.answer(
        f"💰 <b>{fmt_money(amount)} ₽</b> — {comment}\nВыбери категорию:",
        reply_markup=categories_keyboard(categories),
        parse_mode="HTML",
    )


# ─────────────────────────── Callback-и ───────────────────────────


@dp.callback_query(F.data.startswith("pick:"))
async def on_pick_category(callback: CallbackQuery) -> None:
    user_id = callback.from_user.id
    if user_id not in pending:
        await callback.message.edit_text("⌛️ Запись устарела. Введи расход заново.")
        await callback.answer()
        return

    category_id = int(callback.data.split(":", 1)[1])
    category = await db.get_category(user_id, category_id)
    if category is None:
        await callback.answer("Категория не найдена", show_alert=True)
        return

    amount, comment = pending.pop(user_id)
    await db.add_expense(user_id, amount, comment, category_id)
    _, emoji, name = category
    await callback.message.edit_text(
        f"✅ Записал: {emoji} <b>{name}</b>\n{fmt_money(amount)} ₽ — {comment}",
        parse_mode="HTML",
    )
    await callback.answer("Готово!")


@dp.callback_query(F.data == "cancel")
async def on_cancel(callback: CallbackQuery) -> None:
    pending.pop(callback.from_user.id, None)
    await callback.message.edit_text("❌ Отменено")
    await callback.answer()


@dp.callback_query(F.data == "newcat")
async def on_new_category(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(NewCategory.waiting_input)
    await callback.message.answer(
        "Введи новую категорию: <b>эмодзи и название</b>, например:\n"
        "<code>🍺 Бары</code>  или  <code>⛽️ Бензин</code>",
        parse_mode="HTML",
    )
    await callback.answer()


async def process_new_category(message: Message, state: FSMContext) -> None:
    await state.clear()
    parts = message.text.strip().split(maxsplit=1)
    if len(parts) == 2:
        emoji, name = parts[0], parts[1]
    else:
        # Не разделили на эмодзи+текст — используем как есть с дефолтным значком.
        emoji, name = "🏷", message.text.strip()

    user_id = message.from_user.id
    new_id = await db.add_category(user_id, emoji, name)

    # Если в этот момент был незаписанный расход — сразу привяжем его к новой категории.
    if user_id in pending:
        amount, comment = pending.pop(user_id)
        await db.add_expense(user_id, amount, comment, new_id)
        await message.answer(
            f"✅ Создал категорию {emoji} <b>{name}</b> и записал в неё:\n"
            f"{fmt_money(amount)} ₽ — {comment}",
            parse_mode="HTML",
        )
    else:
        await message.answer(
            f"✅ Добавил категорию {emoji} <b>{name}</b>", parse_mode="HTML"
        )


@dp.callback_query(F.data.startswith("delcat:"))
async def on_delete_category(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split(":", 1)[1])
    await db.delete_category(callback.from_user.id, category_id)
    categories = await db.get_categories(callback.from_user.id)
    if categories:
        await callback.message.edit_text(
            "<b>Твои категории.</b>\nНажми на категорию, чтобы удалить её, или добавь новую:",
            reply_markup=categories_manage_keyboard(categories),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            "Категорий не осталось. Добавь новую:",
            reply_markup=categories_manage_keyboard([]),
        )
    await callback.answer("Удалено")


@dp.callback_query(F.data.startswith("stats:"))
async def on_stats(callback: CallbackQuery) -> None:
    period = callback.data.split(":", 1)[1]
    rows, total = await db.stats_by_category(callback.from_user.id, period)
    titles = {"month": "за этот месяц", "week": "за неделю", "all": "за всё время"}
    title = titles.get(period, "")

    if not rows:
        await callback.message.edit_text(
            f"Расходов {title} нет 🤷", reply_markup=stats_period_keyboard()
        )
        await callback.answer()
        return

    lines = [f"<b>Расходы {title}:</b>\n"]
    for emoji, name, cat_total, cnt in rows:
        share = cat_total / total * 100 if total else 0
        lines.append(f"{emoji} {name}: <b>{fmt_money(cat_total)} ₽</b> ({share:.0f}%, {cnt})")
    lines.append(f"\n💰 <b>Итого: {fmt_money(total)} ₽</b>")
    await callback.message.edit_text(
        "\n".join(lines), reply_markup=stats_period_keyboard(), parse_mode="HTML"
    )
    await callback.answer()


# ─────────────────────────── Запуск ───────────────────────────


async def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit(
            "Не задан BOT_TOKEN. Создай файл .env с строкой BOT_TOKEN=твой_токен "
            "(токен берётся у @BotFather)."
        )
    await db.init_db()
    bot = Bot(BOT_TOKEN)
    logging.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
