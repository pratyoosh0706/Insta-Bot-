import logging
from pathlib import Path
from typing import Optional

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from app.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "system_prompt.txt"


def _load_system_prompt() -> str:
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


def _is_retryable(exc: BaseException) -> bool:
    codes = (429, 500, 502, 503, 504)
    if hasattr(exc, "status_code"):
        return exc.status_code in codes
    if hasattr(exc, "code"):
        return exc.code in codes
    return False


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(_is_retryable),
)
async def generate_reply(user_message: str, history: list[dict] | None = None) -> str:
    settings = get_settings()
    provider = settings.llm_provider.lower()
    system_prompt = _load_system_prompt()

    if provider == "gemini":
        return await _gemini_reply(system_prompt, user_message, history)
    elif provider == "openai":
        return await _openai_reply(system_prompt, user_message, history)
    elif provider == "groq":
        return await _groq_reply(system_prompt, user_message, history)
    else:
        logger.warning("Unknown LLM provider '%s', falling back to Gemini", provider)
        return await _gemini_reply(system_prompt, user_message, history)


async def _gemini_reply(system_prompt: str, user_message: str, history: list[dict] | None) -> str:
    settings = get_settings()
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        system_instruction=system_prompt,
    )

    chat = model.start_chat(history=[])
    if history:
        for h in history:
            chat.send_message(h["incoming"])

    response = await chat.send_message_async(user_message)
    return response.text.strip()


async def _openai_reply(system_prompt: str, user_message: str, history: list[dict] | None) -> str:
    import openai

    settings = get_settings()
    client = openai.AsyncOpenAI(api_key=settings.openai_api_key)

    messages = [{"role": "system", "content": system_prompt}]
    if history:
        for h in history:
            messages.append({"role": "user", "content": h["incoming"]})
            messages.append({"role": "assistant", "content": h["reply"]})
    messages.append({"role": "user", "content": user_message})

    resp = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        max_tokens=500,
    )
    return resp.choices[0].message.content.strip()


async def _groq_reply(system_prompt: str, user_message: str, history: list[dict] | None) -> str:
    import openai as groq_client

    settings = get_settings()
    client = groq_client.AsyncOpenAI(
        api_key=settings.groq_api_key,
        base_url="https://api.groq.com/openai/v1",
    )

    messages = [{"role": "system", "content": system_prompt}]
    if history:
        for h in history:
            messages.append({"role": "user", "content": h["incoming"]})
            messages.append({"role": "assistant", "content": h["reply"]})
    messages.append({"role": "user", "content": user_message})

    resp = await client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=500,
    )
    return resp.choices[0].message.content.strip()
