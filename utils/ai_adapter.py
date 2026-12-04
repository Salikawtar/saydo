"""
utils/ai_adapter.py
Single wrapper for all OpenRouter/AI calls used by the checks.

Exposes:
    ask(system_prompt, user_prompt) -> str
        Sends a chat completion request and returns the assistant reply as a
        plain string.  Raises RuntimeError with a human-readable message if the
        key is missing or the call fails.

A one-time Streamlit notice is shown before the first call in a session.
When this module is imported outside Streamlit (e.g. in a CLI smoke-test or
pytest), the notice is simply printed to stdout instead.
"""

import os

from dotenv import load_dotenv

load_dotenv()

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
_MAX_TOKENS = 2048
_TIMEOUT_SECONDS = 60

# Fallback flag used outside Streamlit (CLI / pytest).
_notice_shown_fallback = False

_NOTICE_TEXT = (
    "ℹ️  Your form answers, description and code will be sent to an outside AI "
    "service (Claude, via OpenRouter) to run the checks. "
    "Do not upload real personal data or secrets."
)

_SESSION_KEY = "_ai_adapter_notice_shown"


def _show_notice() -> None:
    """Display the data-sharing notice once per session."""
    global _notice_shown_fallback
    try:
        import streamlit as st  # noqa: PLC0415

        # Use session_state so each browser session sees it exactly once.
        if not st.session_state.get(_SESSION_KEY, False):
            st.session_state[_SESSION_KEY] = True
            st.info(_NOTICE_TEXT)
    except Exception:  # noqa: BLE001  # not running inside Streamlit
        if not _notice_shown_fallback:
            _notice_shown_fallback = True
            print(_NOTICE_TEXT)


def ask(system_prompt: str, user_prompt: str, max_tokens: int = _MAX_TOKENS) -> str:
    """
    Send a chat completion request and return the assistant's reply as a string.

    Args:
        system_prompt: Instructions / persona for the AI.
        user_prompt:   The actual question or content to analyse.
        max_tokens:    Maximum tokens in the response (default: 2048).

    Returns:
        The assistant reply text.

    Raises:
        RuntimeError: If the API key is missing or the request fails.
    """
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    model = os.getenv("MODEL_NAME", "anthropic/claude-sonnet-4-5").strip()

    _show_notice()

    try:
        from openai import OpenAI  # noqa: PLC0415

        client = OpenAI(
            api_key=api_key,
            base_url=_OPENROUTER_BASE_URL,
            timeout=_TIMEOUT_SECONDS,
        )
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""
    except RuntimeError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            f"AI call failed: {exc}. "
            "Check your OPENROUTER_API_KEY and network connection."
        ) from exc
