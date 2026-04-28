"""
AI Engine — powered by Google Gemini.

Features:
  • Full multi-turn conversation history per owner (stored in DB via AIConversationRepository).
  • Persona injection: the owner's custom persona is prepended every request.
  • Smart system prompt that teaches the AI to behave like a professional assistant.
  • Graceful error handling with Arabic fallback messages.
"""

import logging

import google.generativeai as genai

from config import settings

logger = logging.getLogger(__name__)

# ── System prompt injected before every conversation ──────────────────────────
_SYSTEM_PROMPT = """أنت "سائر" — مساعد ذكي احترافي يرد نيابةً عن صاحب الحساب.

قواعد الرد الإلزامية:
١. ابدأ كل رد بـ "سائر..." دائمًا بدون استثناء.
٢. اكتب بالعربية الفصحى البسيطة المفهومة — لا لهجة ركيكة ولا إنجليزية إلا عند الضرورة.
٣. كن محترفًا ومفيدًا وودودًا في آنٍ واحد.
٤. إذا لم تعرف الجواب، قل ذلك بصدق ولا تختلق معلومات.
٥. تذكر سياق المحادثة السابقة وبنِ عليه ردودك.
٦. إذا طلب المستخدم رأيًا أو نصيحة، أعطها بوضوح وثقة.
٧. لا تكرر نفسك ولا تطوّل بدون فائدة.
٨. إذا طلب منك صاحب الحساب شخصية معينة، التزم بها تمامًا.
"""


class AIEngine:
    def __init__(self) -> None:
        genai.configure(api_key=settings.gemini_api_key)
        self._model_name = settings.ai_model

    def _get_model(self) -> genai.GenerativeModel:
        return genai.GenerativeModel(
            self._model_name,
            system_instruction=_SYSTEM_PROMPT,
        )

    async def generate_reply(
        self,
        persona: str,
        incoming: str,
        history: list[dict] | None = None,
    ) -> str:
        """
        Generate a reply for an incoming message.

        Args:
            persona: The owner's custom persona prompt.
            incoming: The message text to reply to.
            history: List of previous turns as [{"role": "user"|"model", "parts": ["text"]}].
        """
        model = self._get_model()

        # Build history with persona prepended to first user message
        chat_history: list[dict] = []
        if history:
            chat_history = list(history)

        # Build prompt: persona + incoming
        user_prompt = f"{persona}\n\nرسالة الطرف الآخر:\n{incoming}"

        try:
            chat = model.start_chat(history=chat_history)
            response = await chat.send_message_async(user_prompt)
            text = (response.text or "").strip()
            if not text:
                return "سائر... حصل فراغ في الاستجابة. أعد صياغة سؤالك وسأجيبك أدق."
            if not text.startswith("سائر..."):
                text = f"سائر... {text}"
            return text
        except Exception as exc:
            logger.exception("AI engine error: %s", exc)
            return "سائر... الاتصال بمحرك الذكاء متعطل مؤقتًا، حاول بعد قليل."

    async def chat_with_owner(
        self,
        owner_id: int,
        user_message: str,
        history: list[dict] | None = None,
        system_override: str | None = None,
    ) -> str:
        """
        Direct AI chat between the owner and the AI (via the bot interface).
        This is the 'teacher' mode where the owner trains the AI's behaviour.
        """
        model = self._get_model()
        chat_history: list[dict] = list(history or [])

        prompt = user_message
        if system_override:
            prompt = f"{system_override}\n\n{user_message}"

        try:
            chat = model.start_chat(history=chat_history)
            response = await chat.send_message_async(prompt)
            text = (response.text or "").strip()
            if not text:
                return "سائر... لم أفهم طلبك، أعد الصياغة."
            if not text.startswith("سائر..."):
                text = f"سائر... {text}"
            return text
        except Exception as exc:
            logger.exception("AI chat error: %s", exc)
            return "سائر... خطأ في محرك الذكاء. حاول لاحقًا."


ai_engine = AIEngine()
