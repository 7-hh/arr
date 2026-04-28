"""
User-facing handlers — fully button-driven, no slash commands needed.
Covers: start, main menu, settings, modes, persona, away, fixed reply,
        advanced settings, forward group, trigger word, account info,
        AI chat (owner direct chat), help pages, activate key.
"""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import settings
from database.connection import SessionLocal
from database.models import ReplyModeEnum, RoleEnum
from database.repositories import (
    AIConversationRepository,
    ExceptionRepository,
    KeyRepository,
    MemoryRepository,
    PreferenceRepository,
    UserRepository,
)
from services import runtime_settings
from subscription import subscription_service
from utils import (
    account_menu,
    account_text,
    advanced_menu,
    ai_chat_menu,
    back_keyboard,
    cancel_keyboard,
    help_menu,
    main_menu,
    memory_menu,
    mode_menu,
    settings_menu,
    start_text,
    unsubscribed_menu,
    unsubscribed_text,
    help_link_text,
    help_ai_text,
    help_modes_text,
)
from ai_engine import ai_engine

router = Router()


# ─────────────────────────── FSM States ──────────────────────────────────────

class UserStates(StatesGroup):
    # Settings inputs
    waiting_persona = State()
    waiting_away = State()
    waiting_fixed = State()
    waiting_trigger = State()
    waiting_forward_group = State()
    waiting_activate_key = State()
    # Memory
    waiting_memory_trigger = State()
    waiting_memory_response = State()
    waiting_memory_del_id = State()
    # Exception
    waiting_exception_peer = State()
    # AI Chat
    in_ai_chat = State()


# ─────────────────────────── Helpers ─────────────────────────────────────────

async def _check_force_subscribe(message: Message) -> bool:
    force_channel = await runtime_settings.get_force_channel(settings.force_subscribe_channel)
    try:
        member = await message.bot.get_chat_member(force_channel, message.from_user.id)
        return member.status in {"member", "administrator", "creator"}
    except Exception:
        return False


def _is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


def _is_owner(user_id: int) -> bool:
    return user_id == settings.owner_id


async def _show_main_menu(target, user_id: int, state: FSMContext = None) -> None:
    """Send main menu to a message or callback."""
    is_admin = _is_admin(user_id)
    is_owner = _is_owner(user_id)
    text = start_text(is_owner=is_owner, is_admin=is_admin)
    kb = main_menu(is_admin=is_admin)
    if state:
        await state.clear()
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
        await target.answer()
    else:
        await target.answer(text, reply_markup=kb, parse_mode="HTML")


# ─────────────────────────── /start ──────────────────────────────────────────

@router.message(F.text == "/start")
async def start_cmd(message: Message, state: FSMContext) -> None:
    await state.clear()
    if not await runtime_settings.is_system_enabled():
        await message.answer(
            "⛔ <b>النظام متوقف مؤقتًا من الإدارة.</b>\nحقوق التطوير: @J2J_2",
            parse_mode="HTML",
        )
        return

    # Force subscribe check
    force_channel = await runtime_settings.get_force_channel(settings.force_subscribe_channel)
    if not await _check_force_subscribe(message):
        await message.answer(
            f"📢 يجب الاشتراك في <b>{force_channel}</b> أولًا ثم أعد الضغط على /start\n{settings.bot_tagline}",
            parse_mode="HTML",
        )
        return

    user_id = message.from_user.id
    async with SessionLocal() as session:
        user = await UserRepository(session).get(user_id)
        has_sub = user and subscription_service.has_subscription(user)

    if not has_sub and not _is_admin(user_id):
        await message.answer(
            unsubscribed_text(),
            reply_markup=unsubscribed_menu("J2J_2"),
            parse_mode="HTML",
        )
        return

    await _show_main_menu(message, user_id)


# ─────────────────────────── Main Menu callback ───────────────────────────────

@router.callback_query(F.data == "main_menu")
async def cb_main_menu(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    user_id = call.from_user.id
    async with SessionLocal() as session:
        user = await UserRepository(session).get(user_id)
        has_sub = user and subscription_service.has_subscription(user)

    if not has_sub and not _is_admin(user_id):
        await call.message.edit_text(
            unsubscribed_text(),
            reply_markup=unsubscribed_menu("J2J_2"),
            parse_mode="HTML",
        )
        await call.answer()
        return

    await _show_main_menu(call, user_id)


# ─────────────────────────── Account Info ────────────────────────────────────

@router.callback_query(F.data == "my_account")
async def cb_my_account(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get(call.from_user.id)
        if not user:
            await call.answer("لم يتم العثور على حسابك.", show_alert=True)
            return
        has_sub = subscription_service.has_subscription(user)
        limit = subscription_service.daily_limit(user)
        from datetime import datetime
        days_left = max((user.subscription_expires_at - datetime.utcnow()).days, 0)
    await call.message.edit_text(
        account_text(user, has_sub, days_left, limit),
        reply_markup=account_menu(),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Settings Menu ───────────────────────────────────

@router.callback_query(F.data.in_({"settings_menu", "settings_menu_back"}))
async def cb_settings(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    async with SessionLocal() as session:
        user = await UserRepository(session).get(call.from_user.id)
    if not user:
        await call.answer("خطأ.", show_alert=True)
        return
    await call.message.edit_text(
        "⚙️ <b>الإعدادات</b>\n\nاختر ما تريد تعديله:",
        reply_markup=settings_menu(user.auto_reply_enabled, user.reply_mode.value),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Toggle Reply ────────────────────────────────────

@router.callback_query(F.data == "toggle_reply")
async def cb_toggle(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        repo = UserRepository(session)
        user = await repo.get(call.from_user.id)
        user.auto_reply_enabled = not user.auto_reply_enabled
        await session.commit()
        enabled = user.auto_reply_enabled
        mode = user.reply_mode.value
    await call.message.edit_text(
        f"{'✅ تم تفعيل الرد التلقائي!' if enabled else '❌ تم إيقاف الرد التلقائي.'}",
        reply_markup=settings_menu(enabled, mode),
        parse_mode="HTML",
    )
    await call.answer("✅ تم التحديث")


# ─────────────────────────── Mode Menu ───────────────────────────────────────

@router.callback_query(F.data == "show_modes")
async def cb_modes(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "🤖 <b>اختر وضع الرد التلقائي:</b>\n\n"
        "🤖 <b>AI</b> — يرد بذكاء اصطناعي\n"
        "📝 <b>Fixed</b> — رسالة ثابتة لكل من يراسل\n"
        "🌙 <b>Away</b> — رسالة غياب خارج أوقات العمل",
        reply_markup=mode_menu(),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data.startswith("mode_"))
async def cb_mode_set(call: CallbackQuery) -> None:
    mode = call.data.replace("mode_", "")
    async with SessionLocal() as session:
        repo = UserRepository(session)
        user = await repo.get(call.from_user.id)
        user.reply_mode = ReplyModeEnum(mode)
        await session.commit()
        enabled = user.auto_reply_enabled
    mode_names = {"ai": "🤖 AI ذكاء اصطناعي", "fixed": "📝 ثابت", "away": "🌙 غياب"}
    await call.message.edit_text(
        f"✅ تم التبديل إلى وضع: <b>{mode_names.get(mode, mode)}</b>",
        reply_markup=settings_menu(enabled, mode),
        parse_mode="HTML",
    )
    await call.answer("✅ تم")


# ─────────────────────────── Persona ─────────────────────────────────────────

@router.callback_query(F.data == "set_persona")
async def cb_set_persona(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_persona)
    await call.message.edit_text(
        "🎭 <b>تعديل شخصية الرد</b>\n\n"
        "أرسل وصفًا للشخصية التي تريد أن يتبناها الذكاء الاصطناعي عند الرد عنك.\n\n"
        "<i>مثال: «أنت سكرتير محترف يرد باختصار وأدب»</i>",
        reply_markup=cancel_keyboard("settings_menu_back"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_persona)
async def handle_persona_input(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get(message.from_user.id)
        user.persona_prompt = f"سائر... {message.text.strip()}"
        await session.commit()
        enabled = user.auto_reply_enabled
        mode = user.reply_mode.value
    await state.clear()
    await message.answer(
        "✅ <b>تم تحديث شخصية الرد بنجاح!</b>",
        reply_markup=settings_menu(enabled, mode),
        parse_mode="HTML",
    )


# ─────────────────────────── Away Message ────────────────────────────────────

@router.callback_query(F.data == "set_away")
async def cb_set_away(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_away)
    await call.message.edit_text(
        "🌙 <b>رسالة الغياب</b>\n\nأرسل الرسالة التي تريد إرسالها عند غيابك:",
        reply_markup=cancel_keyboard("settings_menu_back"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_away)
async def handle_away_input(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get(message.from_user.id)
        user.away_message = message.text.strip()
        await session.commit()
        enabled = user.auto_reply_enabled
        mode = user.reply_mode.value
    await state.clear()
    await message.answer(
        "✅ <b>تم تحديث رسالة الغياب!</b>",
        reply_markup=settings_menu(enabled, mode),
        parse_mode="HTML",
    )


# ─────────────────────────── Fixed Reply ─────────────────────────────────────

@router.callback_query(F.data == "set_fixed")
async def cb_set_fixed(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_fixed)
    await call.message.edit_text(
        "📌 <b>الرسالة الثابتة</b>\n\nأرسل الرسالة الثابتة التي سترد على الجميع:",
        reply_markup=cancel_keyboard("settings_menu_back"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_fixed)
async def handle_fixed_input(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get(message.from_user.id)
        user.fixed_reply = message.text.strip()
        await session.commit()
        enabled = user.auto_reply_enabled
        mode = user.reply_mode.value
    await state.clear()
    await message.answer(
        "✅ <b>تم تحديث الرسالة الثابتة!</b>",
        reply_markup=settings_menu(enabled, mode),
        parse_mode="HTML",
    )


# ─────────────────────────── Advanced Settings ───────────────────────────────

@router.callback_query(F.data == "advanced_settings")
async def cb_advanced(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        pref = await PreferenceRepository(session).get_or_create(call.from_user.id)
        has_group = bool(pref.forward_group_id)
        has_trigger = bool(pref.trigger_word and pref.trigger_word.strip())
    await call.message.edit_text(
        "⚡ <b>الإعدادات المتقدمة</b>\n\nإعدادات إضافية للتحكم الكامل في الرد التلقائي:",
        reply_markup=advanced_menu(has_group, has_trigger),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Forward Group ───────────────────────────────────

@router.callback_query(F.data == "set_forward_group")
async def cb_set_group(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_forward_group)
    await call.message.edit_text(
        "📤 <b>كروب التحويل</b>\n\n"
        "أرسل معرّف الكروب (Chat ID) الذي تريد تحويل الرسائل الواردة إليه.\n\n"
        "<i>مثال: <code>-1001234567890</code></i>\n\n"
        "لإلغاء التحويل أرسل: <code>0</code>",
        reply_markup=cancel_keyboard("advanced_settings"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_forward_group)
async def handle_group_input(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if not text.lstrip("-").isdigit():
        await message.answer(
            "❌ يجب أن يكون المعرّف رقمًا.\n<i>مثال: <code>-1001234567890</code></i>",
            reply_markup=cancel_keyboard("advanced_settings"),
            parse_mode="HTML",
        )
        return
    group_id = int(text)
    async with SessionLocal() as session:
        await PreferenceRepository(session).set_forward_group(
            message.from_user.id, group_id if group_id != 0 else None
        )
    await state.clear()
    msg = "✅ <b>تم حفظ كروب التحويل!</b>" if group_id != 0 else "✅ <b>تم إلغاء كروب التحويل!</b>"
    await message.answer(msg, reply_markup=back_keyboard("advanced_settings"), parse_mode="HTML")


# ─────────────────────────── Trigger Word ────────────────────────────────────

@router.callback_query(F.data == "set_trigger_word")
async def cb_set_trigger(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_trigger)
    await call.message.edit_text(
        "🔑 <b>كلمة التشغيل</b>\n\n"
        "أرسل الكلمة التي يجب أن تحتوي عليها الرسائل لكي يرد البوت عنك.\n\n"
        "لإلغاء الفلتر وجعل البوت يرد على الجميع أرسل: <code>-</code>",
        reply_markup=cancel_keyboard("advanced_settings"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_trigger)
async def handle_trigger_input(message: Message, state: FSMContext) -> None:
    word = message.text.strip()
    if word == "-":
        word = ""
    async with SessionLocal() as session:
        await PreferenceRepository(session).set_trigger_word(message.from_user.id, word)
    await state.clear()
    msg = (
        f"✅ <b>تم تعيين كلمة التشغيل:</b> <code>{word}</code>"
        if word
        else "✅ <b>تم إلغاء فلتر الكلمة — البوت سيرد على الجميع.</b>"
    )
    await message.answer(msg, reply_markup=back_keyboard("advanced_settings"), parse_mode="HTML")


# ─────────────────────────── Exceptions ──────────────────────────────────────

@router.callback_query(F.data == "manage_exceptions")
async def cb_exceptions(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        rows = await ExceptionRepository(session).list_for_user(call.from_user.id)
    text = "🚫 <b>قائمة الاستثناءات</b>\n\n"
    if rows:
        text += "\n".join(f"• <code>{r.peer_id}</code>" for r in rows[:20])
    else:
        text += "<i>لا يوجد استثناءات حتى الآن.</i>"
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ إضافة استثناء", callback_data="add_exception")],
        [InlineKeyboardButton(text="🗑️ حذف استثناء", callback_data="del_exception")],
        [InlineKeyboardButton(text="🔙 رجوع", callback_data="advanced_settings")],
    ])
    await call.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "add_exception")
async def cb_add_exception(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_exception_peer)
    await call.message.edit_text(
        "أرسل معرّف المستخدم أو الكروب الذي تريد استثناءه:",
        reply_markup=cancel_keyboard("manage_exceptions"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_exception_peer)
async def handle_exception_input(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if not text.lstrip("-").isdigit():
        await message.answer("❌ المعرّف يجب أن يكون رقمًا.")
        return
    async with SessionLocal() as session:
        await ExceptionRepository(session).add(message.from_user.id, int(text))
    await state.clear()
    await message.answer(
        f"✅ تم إضافة الاستثناء: <code>{text}</code>",
        reply_markup=back_keyboard("manage_exceptions"),
        parse_mode="HTML",
    )


# ─────────────────────────── Memory Rules ────────────────────────────────────

@router.callback_query(F.data == "manage_memory")
async def cb_memory(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "🧠 <b>قواعد الذاكرة</b>\n\n"
        "أضف ردودًا تلقائية لكلمات أو جمل معينة.\n"
        "مثال: عند كتابة «السعر» يرد البوت بسعر خدمتك تلقائيًا.",
        reply_markup=memory_menu(),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "list_memory")
async def cb_list_memory(call: CallbackQuery) -> None:
    async with SessionLocal() as session:
        rows = await MemoryRepository(session).list_for_user(call.from_user.id)
    if not rows:
        await call.answer("لا توجد قواعد بعد.", show_alert=True)
        return
    lines = [f"<b>{r.id})</b> <code>{r.trigger}</code> ← {r.response[:50]}" for r in rows[:20]]
    await call.message.edit_text(
        "📋 <b>قواعد الذاكرة:</b>\n\n" + "\n".join(lines),
        reply_markup=back_keyboard("manage_memory"),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "add_memory")
async def cb_add_memory(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_memory_trigger)
    await state.update_data(step="trigger")
    await call.message.edit_text(
        "🧠 <b>إضافة قاعدة ذاكرة</b>\n\nأرسل الكلمة أو الجملة المشغّلة:",
        reply_markup=cancel_keyboard("manage_memory"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_memory_trigger)
async def handle_memory_trigger(message: Message, state: FSMContext) -> None:
    await state.update_data(trigger=message.text.strip())
    await state.set_state(UserStates.waiting_memory_response)
    await message.answer(
        "✅ الكلمة المشغّلة محفوظة.\n\nالآن أرسل الرد التلقائي الذي سيُرسَل عند اكتشافها:",
        reply_markup=cancel_keyboard("manage_memory"),
        parse_mode="HTML",
    )


@router.message(UserStates.waiting_memory_response)
async def handle_memory_response(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as session:
        row = await MemoryRepository(session).add(
            message.from_user.id, data["trigger"], message.text.strip()
        )
    await state.clear()
    await message.answer(
        f"✅ <b>تمت إضافة القاعدة رقم {row.id}</b>",
        reply_markup=back_keyboard("manage_memory"),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "del_memory")
async def cb_del_memory(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_memory_del_id)
    await call.message.edit_text(
        "🗑️ أرسل رقم القاعدة التي تريد حذفها:",
        reply_markup=cancel_keyboard("manage_memory"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_memory_del_id)
async def handle_memory_del(message: Message, state: FSMContext) -> None:
    if not message.text.strip().isdigit():
        await message.answer("❌ أرسل رقمًا صحيحًا.")
        return
    async with SessionLocal() as session:
        ok = await MemoryRepository(session).remove(int(message.text.strip()), message.from_user.id)
    await state.clear()
    await message.answer(
        "✅ تم الحذف." if ok else "❌ القاعدة غير موجودة.",
        reply_markup=back_keyboard("manage_memory"),
        parse_mode="HTML",
    )


# ─────────────────────────── Activate Key ────────────────────────────────────

@router.callback_query(F.data == "activate_key")
async def cb_activate(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.waiting_activate_key)
    await call.message.edit_text(
        "🔑 <b>تفعيل كود الاشتراك</b>\n\nأرسل كود التفعيل الذي حصلت عليه من المطور:",
        reply_markup=cancel_keyboard("main_menu"),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.waiting_activate_key)
async def handle_activate_key(message: Message, state: FSMContext) -> None:
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        key_repo = KeyRepository(session)
        user = await user_repo.get(message.from_user.id)
        ok = await key_repo.activate(message.text.strip(), user)
    await state.clear()
    if ok:
        await message.answer(
            "🎉 <b>تم تفعيل الاشتراك بنجاح!</b>\n\nيمكنك الآن الاستمتاع بكامل مميزات SAIR AI.",
            reply_markup=main_menu(is_admin=_is_admin(message.from_user.id)),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            "❌ <b>الكود غير صالح أو مستخدم مسبقًا.</b>\nتواصل مع المطور @J2J_2",
            reply_markup=cancel_keyboard("main_menu"),
            parse_mode="HTML",
        )


# ─────────────────────────── AI Chat (Owner direct) ──────────────────────────

@router.callback_query(F.data == "start_ai_chat")
async def cb_start_ai_chat(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserStates.in_ai_chat)
    await call.message.edit_text(
        "🤖 <b>محادثة مع سائر AI</b>\n\n"
        "أنت الآن في وضع المحادثة المباشرة مع الذكاء الاصطناعي.\n"
        "يمكنك تعليمه كيف يرد عنك، أو أن تجرب ردوده.\n\n"
        "<i>البوت يتذكر المحادثة السابقة معك.</i>",
        reply_markup=ai_chat_menu(),
        parse_mode="HTML",
    )
    await call.answer()


@router.message(UserStates.in_ai_chat)
async def handle_ai_chat(message: Message, state: FSMContext) -> None:
    user_id = message.from_user.id
    user_text = message.text or ""

    # Show typing...
    await message.bot.send_chat_action(message.chat.id, "typing")

    async with SessionLocal() as session:
        user = await UserRepository(session).get(user_id)
        ai_repo = AIConversationRepository(session)
        history = await ai_repo.get_history(user_id)
        persona = user.persona_prompt if user else ""

    reply = await ai_engine.chat_with_owner(
        owner_id=user_id,
        user_message=user_text,
        history=history,
        system_override=persona if persona else None,
    )

    # Save to history
    async with SessionLocal() as session:
        ai_repo = AIConversationRepository(session)
        await ai_repo.add_turn(user_id, "user", user_text)
        await ai_repo.add_turn(user_id, "model", reply)

    await message.answer(reply, reply_markup=ai_chat_menu(), parse_mode="HTML")


@router.callback_query(F.data == "clear_ai_history")
async def cb_clear_ai(call: CallbackQuery, state: FSMContext) -> None:
    async with SessionLocal() as session:
        await AIConversationRepository(session).clear_history(call.from_user.id)
    await call.answer("✅ تم مسح تاريخ المحادثة", show_alert=True)
    await call.message.edit_text(
        "🤖 <b>محادثة مع سائر AI</b>\n\nتم مسح المحادثة. ابدأ من جديد:",
        reply_markup=ai_chat_menu(),
        parse_mode="HTML",
    )


# ─────────────────────────── Help ────────────────────────────────────────────

@router.callback_query(F.data == "help_menu")
async def cb_help(call: CallbackQuery) -> None:
    await call.message.edit_text(
        "❓ <b>المساعدة</b>\n\nاختر الموضوع الذي تريد معرفة المزيد عنه:",
        reply_markup=help_menu(),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "help_link")
async def cb_help_link(call: CallbackQuery) -> None:
    await call.message.edit_text(
        help_link_text(),
        reply_markup=back_keyboard("help_menu"),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "help_ai")
async def cb_help_ai(call: CallbackQuery) -> None:
    await call.message.edit_text(
        help_ai_text(),
        reply_markup=back_keyboard("help_menu"),
        parse_mode="HTML",
    )
    await call.answer()


@router.callback_query(F.data == "help_modes")
async def cb_help_modes(call: CallbackQuery) -> None:
    await call.message.edit_text(
        help_modes_text(),
        reply_markup=back_keyboard("help_menu"),
        parse_mode="HTML",
    )
    await call.answer()


# ─────────────────────────── Go Link ─────────────────────────────────────────

@router.callback_query(F.data == "go_link")
async def cb_link(call: CallbackQuery) -> None:
    await call.message.answer(
        "🔗 <b>ربط الحساب</b>\n\nأرسل الأمر /link لبدء عملية الربط.",
        parse_mode="HTML",
    )
    await call.answer()
