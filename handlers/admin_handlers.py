"""
Admin handlers — fully button-driven admin panel.
"""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import settings
from database.connection import SessionLocal
from database.models import ReplyModeEnum
from database.repositories import KeyRepository, MemoryRepository, SessionRepository, UserRepository
from services import runtime_settings
from utils import admin_panel_menu, back_keyboard, cancel_keyboard

router = Router()


def _is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


class AdminStates(StatesGroup):
    waiting_broadcast = State()
    waiting_addkey_days = State()
    waiting_addkey_count = State()
    waiting_delkey = State()
    waiting_ban_id = State()
    waiting_unban_id = State()
    waiting_channel = State()


# ─────────────────────────── Admin panel entry ───────────────────────────────

@router.callback_query(F.data == "admin_panel")
async def cb_admin_panel(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        await call.answer("⛔ غير مصرح.", show_alert=True)
        return
    await call.message.edit_text(
        "🛡️ <b>لوحة الإدارة</b>\n\nمرحبًا بك في لوحة التحكم الإدارية:",
        reply_markup=admin_panel_menu(),
        parse_mode="HTML",
    )
    await call.answer()


# Also accessible via /admin command
@router.message(F.text == "/admin")
async def cmd_admin(message: Message) -> None:
    if not _is_admin(message.from_user.id):
        return
    await message.answer(
        "🛡️ <b>لوحة الإدارة</b>",
        reply_markup=admin_panel_menu(),
        parse_mode="HTML",
    )


# ─────────────────────────── Stats ───────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def cb_stats(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        return
    async with SessionLocal() as session:
        users = await UserRepository(session).list_all()
    active = [u for u in users if not u.is_banned]
    vip = [u for u in users if u.role.value in ("vip", "admin", "owner")]
    await call.message.edit_text(
        f"📊 <b>الإحصائيات</b>\n\n"
        f"👥 إجمالي المستخدمين: <b>{len(users)}</b>\n"
        f"✅ المستخدمون النشطون: <b>{len(active)}</b>\n"
        f"⭐ VIP وفوق: <b>{len(vip)}</b>\n"
        f"🚫 محظورون: <b>{len(users) - len(active)}</b>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Sessions ────────────────────────────────────────

@router.callback_query(F.data == "admin_sessions")
async def cb_sessions(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        return
    async with SessionLocal() as session:
        rows = await SessionRepository(session).get_active()
    await call.message.edit_text(
        f"💻 <b>الجلسات النشطة</b>\n\n"
        f"عدد الجلسات: <b>{len(rows)}</b>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Broadcast ───────────────────────────────────────

@router.callback_query(F.data == "admin_broadcast")
async def cb_broadcast(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_broadcast)
    await call.message.edit_text(
        "📢 <b>البث للجميع</b>\n\nأرسل نص الرسالة التي تريد إرسالها لجميع المستخدمين:",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_broadcast)
async def handle_broadcast(message: Message, state: FSMContext) -> None:
    if not _is_admin(message.from_user.id):
        return
    payload = message.text
    async with SessionLocal() as session:
        users = await UserRepository(session).list_all()
    delivered = 0
    failed = 0
    for user in users:
        try:
            await message.bot.send_message(
                user.id,
                f"📢 <b>رسالة من الإدارة:</b>\n\n{payload}\n\n<i>{settings.bot_tagline}</i>",
                parse_mode="HTML",
            )
            delivered += 1
        except Exception:
            failed += 1
    await state.clear()
    await message.answer(
        f"✅ <b>تم الإرسال</b>\n\n✅ وصل: {delivered}\n❌ فشل: {failed}",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


# ─────────────────────────── Add Key ─────────────────────────────────────────

@router.callback_query(F.data == "admin_addkey")
async def cb_addkey(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_addkey_days)
    await call.message.edit_text(
        "🔑 <b>إنشاء مفتاح اشتراك</b>\n\nأرسل عدد أيام الاشتراك:",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_addkey_days)
async def handle_addkey_days(message: Message, state: FSMContext) -> None:
    if not message.text.isdigit():
        await message.answer("❌ أرسل رقمًا صحيحًا.")
        return
    await state.update_data(days=int(message.text))
    await state.set_state(AdminStates.waiting_addkey_count)
    await message.answer(
        "كم مفتاحًا تريد إنشاء؟ (أرسل 1 لمفتاح واحد):",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )


@router.message(AdminStates.waiting_addkey_count)
async def handle_addkey_count(message: Message, state: FSMContext) -> None:
    if not message.text.isdigit():
        await message.answer("❌ أرسل رقمًا صحيحًا.")
        return
    data = await state.get_data()
    count = int(message.text)
    async with SessionLocal() as session:
        keys = await KeyRepository(session).create(data["days"], count)
    await state.clear()
    keys_text = "\n".join(f"<code>{k.key}</code>" for k in keys)
    await message.answer(
        f"✅ <b>تم إنشاء {len(keys)} مفتاح:</b>\n\n{keys_text}",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


# ─────────────────────────── Delete Key ──────────────────────────────────────

@router.callback_query(F.data == "admin_delkey")
async def cb_delkey(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_delkey)
    await call.message.edit_text(
        "🗑️ أرسل المفتاح الذي تريد حذفه:",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_delkey)
async def handle_delkey(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        ok = await KeyRepository(session).delete(message.text.strip())
    await state.clear()
    await message.answer(
        "✅ تم الحذف." if ok else "❌ المفتاح غير موجود.",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


# ─────────────────────────── Ban / Unban ─────────────────────────────────────

@router.callback_query(F.data == "admin_ban")
async def cb_ban(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_ban_id)
    await call.message.edit_text(
        "🚫 أرسل معرّف المستخدم الذي تريد حظره:",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_ban_id)
async def handle_ban(message: Message, state: FSMContext) -> None:
    if not message.text.strip().lstrip("-").isdigit():
        await message.answer("❌ أرسل رقمًا صحيحًا.")
        return
    uid = int(message.text.strip())
    async with SessionLocal() as session:
        user = await UserRepository(session).get(uid)
        if user:
            user.is_banned = True
            await session.commit()
    await state.clear()
    await message.answer(
        f"✅ تم حظر المستخدم <code>{uid}</code>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_unban")
async def cb_unban(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_unban_id)
    await call.message.edit_text(
        "✅ أرسل معرّف المستخدم الذي تريد رفع حظره:",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_unban_id)
async def handle_unban(message: Message, state: FSMContext) -> None:
    if not message.text.strip().lstrip("-").isdigit():
        await message.answer("❌ أرسل رقمًا صحيحًا.")
        return
    uid = int(message.text.strip())
    async with SessionLocal() as session:
        user = await UserRepository(session).get(uid)
        if user:
            user.is_banned = False
            await session.commit()
    await state.clear()
    await message.answer(
        f"✅ تم رفع الحظر عن <code>{uid}</code>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


# ─────────────────────────── Bot On/Off ──────────────────────────────────────

@router.callback_query(F.data == "admin_boton")
async def cb_boton(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        return
    await runtime_settings.set_system_enabled(True)
    await call.answer("✅ تم تشغيل النظام", show_alert=True)
    await call.message.edit_text(
        "✅ <b>النظام يعمل الآن.</b>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_botoff")
async def cb_botoff(call: CallbackQuery) -> None:
    if not _is_admin(call.from_user.id):
        return
    await runtime_settings.set_system_enabled(False)
    await call.answer("⛔ تم إيقاف النظام", show_alert=True)
    await call.message.edit_text(
        "⛔ <b>النظام متوقف الآن.</b>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )


# ─────────────────────────── Set Channel ─────────────────────────────────────

@router.callback_query(F.data == "admin_setchannel")
async def cb_setchannel(call: CallbackQuery, state: FSMContext) -> None:
    if not _is_admin(call.from_user.id):
        return
    await state.set_state(AdminStates.waiting_channel)
    await call.message.edit_text(
        "📡 أرسل معرّف قناة الاشتراك الإجباري:\n<i>مثال: @mychannel</i>",
        reply_markup=cancel_keyboard("admin_panel"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(AdminStates.waiting_channel)
async def handle_channel(message: Message, state: FSMContext) -> None:
    channel = message.text.strip()
    await runtime_settings.set_force_channel(channel)
    await state.clear()
    await message.answer(
        f"✅ تم تعيين قناة الاشتراك الإجباري: <b>{channel}</b>",
        reply_markup=back_keyboard("admin_panel"),
        parse_mode="HTML",
    )
