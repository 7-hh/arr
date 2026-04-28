from config import settings


def start_text(is_owner: bool = False, is_admin: bool = False) -> str:
    role_badge = ""
    if is_owner:
        role_badge = "\n👑 <b>مرحبًا يا مطوّر النظام!</b>\n"
    elif is_admin:
        role_badge = "\n🛡️ <b>مرحبًا يا مدير!</b>\n"

    return (
        f"<b>مرحبًا بك في {settings.bot_name}</b> 🤖\n"
        f"{role_badge}\n"
        "منصة <b>SaaS</b> احترافية لربط حسابك الشخصي في تيليجرام مع ردود ذكية تلقائية.\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔹 <b>اربط حسابك</b> وفعّل الردود الذكية\n"
        "🔹 <b>تحكّم بالوضع</b>: AI ذكي / ثابت / غياب\n"
        "🔹 <b>شخصية مخصصة</b>: علّم الذكاء كيف يرد عنك\n"
        "🔹 <b>ذاكرة ذكية</b>: ردود مبرمجة لكلمات معينة\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"<i>{settings.bot_tagline}</i>\n"
        "حقوق التطوير: @J2J_2"
    )


def unsubscribed_text() -> str:
    return (
        "⛔ <b>أنت غير مشترك</b>\n\n"
        "للاستفادة من خدمات SAIR AI يجب أن تمتلك اشتراكًا فعّالًا.\n\n"
        "📩 تواصل مع المطور للحصول على كود تفعيل.\n\n"
        "حقوق التطوير: @J2J_2"
    )


def account_text(user, subscription_ok: bool, days_left: int, limit: int) -> str:
    role_names = {"user": "مستخدم عادي", "vip": "VIP مميز", "admin": "مدير", "owner": "مطوّر النظام"}
    role = role_names.get(user.role.value, user.role.value)
    sub_status = f"✅ فعّال ({days_left} يوم)" if subscription_ok else "❌ منتهي"
    return (
        f"📋 <b>معلومات حسابك</b>\n\n"
        f"👤 <b>الاسم:</b> {user.full_name or 'غير محدد'}\n"
        f"🆔 <b>المعرّف:</b> <code>{user.id}</code>\n"
        f"🎖️ <b>الدور:</b> {role}\n"
        f"📅 <b>الاشتراك:</b> {sub_status}\n"
        f"💬 <b>الرسائل اليوم:</b> {user.daily_used_messages} / {limit}\n"
        f"🤖 <b>وضع الرد:</b> {user.reply_mode.value.upper()}\n"
        f"⚡ <b>الرد التلقائي:</b> {'مفعّل' if user.auto_reply_enabled else 'متوقف'}\n"
    )


def help_link_text() -> str:
    return (
        "🔗 <b>كيف تربط حسابك؟</b>\n\n"
        "١. اضغط زر «ربط حسابي بتيليجرام»\n"
        "٢. أرسل رقم هاتفك بصيغة دولية: <code>+966XXXXXXXXX</code>\n"
        "٣. أدخل كود OTP الذي وصلك\n"
        "٤. إذا كان الحساب محميًا بـ2FA أدخل كلمة السر\n"
        "٥. بعد الربط يبدأ البوت بالرد تلقائيًا عنك!\n"
    )


def help_ai_text() -> str:
    return (
        "🤖 <b>كيف يعمل الرد الذكي؟</b>\n\n"
        "البوت يراقب رسائلك الخاصة الواردة ويرد عنك باستخدام الذكاء الاصطناعي.\n\n"
        "يمكنك تعليمه شخصية معينة مثل:\n"
        "<i>«أنت سكرتير احترافي ترد باختصار وحكمة»</i>\n\n"
        "البوت يتذكر سياق المحادثة ويبني ردوده عليه.\n"
    )


def help_modes_text() -> str:
    return (
        "📦 <b>الأوضاع المتاحة</b>\n\n"
        "🤖 <b>AI:</b> يرد بذكاء اصطناعي حسب الشخصية التي حددتها\n\n"
        "📝 <b>Fixed (ثابت):</b> يرسل رسالة ثابتة لكل من يراسلك\n\n"
        "🌙 <b>Away (غياب):</b> يرسل رسالة غيابك فقط خارج ساعات العمل (قبل 8 صباحًا)\n"
    )
