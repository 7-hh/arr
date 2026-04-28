"""
All inline keyboards for SAIR AI bot.
Every feature is accessible via buttons — no slash commands needed for users.
"""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


# ─────────────────────────── Unsubscribed ────────────────────────────────────

def unsubscribed_menu(developer_username: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 تواصل مع المطور", url=f"https://t.me/{developer_username.lstrip('@')}")],
            [InlineKeyboardButton(text="🔑 تفعيل كود الاشتراك", callback_data="activate_key")],
        ]
    )


# ─────────────────────────── Main Menu ───────────────────────────────────────

def main_menu(is_admin: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="🔗 ربط حسابي بتيليجرام", callback_data="go_link")],
        [
            InlineKeyboardButton(text="⚙️ الإعدادات", callback_data="settings_menu"),
            InlineKeyboardButton(text="📊 حسابي", callback_data="my_account"),
        ],
        [InlineKeyboardButton(text="🤖 محادثة مع سائر AI", callback_data="start_ai_chat")],
        [InlineKeyboardButton(text="🔑 تفعيل اشتراك", callback_data="activate_key")],
        [InlineKeyboardButton(text="❓ المساعدة", callback_data="help_menu")],
    ]
    if is_admin:
        rows.append([InlineKeyboardButton(text="🛡️ لوحة الإدارة", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ─────────────────────────── Settings Menu ───────────────────────────────────

def settings_menu(auto_reply_on: bool, reply_mode: str) -> InlineKeyboardMarkup:
    toggle_icon = "✅" if auto_reply_on else "❌"
    mode_icons = {"ai": "🤖", "fixed": "📝", "away": "🌙"}
    mode_icon = mode_icons.get(reply_mode, "🤖")
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text=f"{toggle_icon} الرد التلقائي: {'مفعّل' if auto_reply_on else 'متوقف'}",
                callback_data="toggle_reply",
            )],
            [InlineKeyboardButton(
                text=f"{mode_icon} وضع الرد: {reply_mode.upper()}",
                callback_data="show_modes",
            )],
            [InlineKeyboardButton(text="🎭 شخصية الرد", callback_data="set_persona")],
            [InlineKeyboardButton(text="💬 رسالة الغياب", callback_data="set_away")],
            [InlineKeyboardButton(text="📌 رسالة ثابتة", callback_data="set_fixed")],
            [InlineKeyboardButton(text="⚡ إعدادات متقدمة", callback_data="advanced_settings")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]
    )


# ─────────────────────────── Mode Menu ───────────────────────────────────────

def mode_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🤖 AI ذكاء اصطناعي", callback_data="mode_ai"),
            ],
            [
                InlineKeyboardButton(text="📝 ثابت Fixed", callback_data="mode_fixed"),
            ],
            [
                InlineKeyboardButton(text="🌙 غياب Away", callback_data="mode_away"),
            ],
            [InlineKeyboardButton(text="🔙 رجوع", callback_data="settings_menu_back")],
        ]
    )


# ─────────────────────────── Advanced Settings ───────────────────────────────

def advanced_menu(has_group: bool, has_trigger: bool) -> InlineKeyboardMarkup:
    group_text = "✅ كروب التحويل: مضبوط" if has_group else "📤 كروب التحويل: غير مضبوط"
    trigger_text = "✅ كلمة التشغيل: مضبوطة" if has_trigger else "🔑 كلمة التشغيل: غير مضبوطة"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=group_text, callback_data="set_forward_group")],
            [InlineKeyboardButton(text=trigger_text, callback_data="set_trigger_word")],
            [InlineKeyboardButton(text="🚫 إدارة الاستثناءات", callback_data="manage_exceptions")],
            [InlineKeyboardButton(text="🧠 قواعد الذاكرة", callback_data="manage_memory")],
            [InlineKeyboardButton(text="🔙 رجوع للإعدادات", callback_data="settings_menu_back")],
        ]
    )


# ─────────────────────────── Memory Menu ─────────────────────────────────────

def memory_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ إضافة قاعدة ذاكرة", callback_data="add_memory")],
            [InlineKeyboardButton(text="📋 عرض القواعد", callback_data="list_memory")],
            [InlineKeyboardButton(text="🗑️ حذف قاعدة", callback_data="del_memory")],
            [InlineKeyboardButton(text="🔙 رجوع", callback_data="advanced_settings")],
        ]
    )


# ─────────────────────────── AI Chat Menu ────────────────────────────────────

def ai_chat_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑️ مسح المحادثة", callback_data="clear_ai_history")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]
    )


# ─────────────────────────── Account Menu ────────────────────────────────────

def account_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔑 تفعيل كود اشتراك", callback_data="activate_key")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]
    )


# ─────────────────────────── Admin Panel ─────────────────────────────────────

def admin_panel_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 الإحصائيات", callback_data="admin_stats"),
                InlineKeyboardButton(text="💻 الجلسات", callback_data="admin_sessions"),
            ],
            [InlineKeyboardButton(text="📢 بث رسالة", callback_data="admin_broadcast")],
            [
                InlineKeyboardButton(text="🔑 إنشاء مفتاح", callback_data="admin_addkey"),
                InlineKeyboardButton(text="🗑️ حذف مفتاح", callback_data="admin_delkey"),
            ],
            [
                InlineKeyboardButton(text="🚫 حظر مستخدم", callback_data="admin_ban"),
                InlineKeyboardButton(text="✅ رفع حظر", callback_data="admin_unban"),
            ],
            [
                InlineKeyboardButton(text="✅ تشغيل البوت", callback_data="admin_boton"),
                InlineKeyboardButton(text="⛔ إيقاف البوت", callback_data="admin_botoff"),
            ],
            [InlineKeyboardButton(text="📡 تغيير قناة الاشتراك", callback_data="admin_setchannel")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]
    )


# ─────────────────────────── Help Menu ───────────────────────────────────────

def help_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔗 كيف أربط حسابي؟", callback_data="help_link")],
            [InlineKeyboardButton(text="🤖 كيف يعمل الرد الذكي؟", callback_data="help_ai")],
            [InlineKeyboardButton(text="📦 الأوضاع المتاحة", callback_data="help_modes")],
            [InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="main_menu")],
        ]
    )


# ─────────────────────────── Cancel ──────────────────────────────────────────

def cancel_keyboard(back_cb: str = "main_menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="❌ إلغاء", callback_data=back_cb)]]
    )


def back_keyboard(cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🔙 رجوع", callback_data=cb)]]
    )
