"""
Auto-reply engine — handles incoming private messages for the userbot.
"""

from datetime import datetime

from pyrogram import Client
from pyrogram.types import Message

from ai_engine import ai_engine
from database.connection import SessionLocal
from database.models import ReplyModeEnum
from database.repositories import (
    AIConversationRepository,
    ExceptionRepository,
    MemoryRepository,
    PreferenceRepository,
    UserRepository,
)
from subscription import subscription_service


class AutoReplyEngine:
    async def build_reply(self, owner_id: int, incoming_text: str) -> str | None:
        async with SessionLocal() as session:
            user_repo = UserRepository(session)
            memory_repo = MemoryRepository(session)
            pref_repo = PreferenceRepository(session)
            ai_repo = AIConversationRepository(session)

            owner = await user_repo.get(owner_id)
            if not owner or not owner.auto_reply_enabled or owner.is_banned:
                return None

            if not subscription_service.has_subscription(owner):
                return None

            if not subscription_service.can_send(owner):
                return "سائر... وصلت لحد الرسائل اليومي. تواصل مع المطور لترقية اشتراكك. Powered by SAIR AI"

            # Memory rules check (highest priority)
            memory_rules = await memory_repo.list_for_user(owner_id)
            for rule in memory_rules:
                if rule.trigger.lower() in incoming_text.lower():
                    owner.daily_used_messages += 1
                    await session.commit()
                    return rule.response

            # Trigger word check
            pref = await pref_repo.get_or_create(owner_id)
            trigger = (pref.trigger_word or "").strip().lower()
            if trigger and trigger not in incoming_text.lower():
                return None

            # Fixed mode
            if owner.reply_mode == ReplyModeEnum.FIXED:
                owner.daily_used_messages += 1
                await session.commit()
                return owner.fixed_reply  # ← uses fixed_reply field now

            # Away mode
            if owner.reply_mode == ReplyModeEnum.AWAY:
                if datetime.utcnow().hour < 8:
                    owner.daily_used_messages += 1
                    await session.commit()
                    return owner.away_message
                return None

            # AI mode — get conversation history for context
            history = await ai_repo.get_history(owner_id)
            owner.daily_used_messages += 1
            await session.commit()
            persona = owner.persona_prompt
            reply = await ai_engine.generate_reply(persona, incoming_text, history=history)

        # Save AI turn to history (outside the previous session)
        async with SessionLocal() as session:
            ai_repo = AIConversationRepository(session)
            await ai_repo.add_turn(owner_id, "user", incoming_text)
            await ai_repo.add_turn(owner_id, "model", reply)

        return reply

    async def on_private_message(self, app: Client, owner_id: int, message: Message) -> None:
        if not message.text or message.outgoing or message.from_user is None:
            return
        if message.chat.id == owner_id:
            return
        if message.chat.type.value != "private":
            return

        # Check exceptions and forward
        async with SessionLocal() as session:
            exc_repo = ExceptionRepository(session)
            pref_repo = PreferenceRepository(session)
            blocked_peers = await exc_repo.list_for_user(owner_id)
            if any(exc.peer_id == message.chat.id for exc in blocked_peers):
                return
            pref = await pref_repo.get_or_create(owner_id)
            if pref.forward_group_id:
                try:
                    await app.forward_messages(
                        chat_id=pref.forward_group_id,
                        from_chat_id=message.chat.id,
                        message_ids=message.id,
                    )
                except Exception:
                    pass

        reply_text = await self.build_reply(owner_id, message.text)
        if reply_text:
            await message.reply(reply_text)


auto_reply_engine = AutoReplyEngine()
