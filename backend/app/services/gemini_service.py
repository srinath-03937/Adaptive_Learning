"""Centralized Gemini API service using the official google-genai SDK.

Provides structured JSON generation, text generation, JSON repair retries,
exponential backoff for transient/rate-limit errors, and explicit errors when
GEMINI_API_KEY is not configured (never fabricating fake AI output).
"""

import json
import logging
import re
import time
from typing import Any, Dict, Optional

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


def llm_available() -> bool:
    settings = get_settings()
    return settings.gemini_configured or settings.groq_configured


def active_llm_label() -> str:
    settings = get_settings()
    if settings.gemini_configured:
        return f"Gemini ({settings.GEMINI_MODEL})"
    if settings.groq_configured:
        return f"Groq ({settings.GROQ_LLM_MODEL})"
    return "Unconfigured"


def _strip_json_fences(raw: str) -> str:
    cleaned = (raw or "").strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _call_gemini_raw(
    prompt: str,
    system_instruction: str,
    temperature: float,
    response_mime_type: Optional[str] = None,
    max_retries: int = 3,
) -> str:
    settings = get_settings()
    if not settings.gemini_configured:
        raise ExternalServiceError(
            "Gemini API",
            "GEMINI_API_KEY is not configured in backend environment variables. Please add GEMINI_API_KEY to .env and restart the backend.",
        )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    config_kwargs: Dict[str, Any] = {
        "system_instruction": system_instruction,
        "temperature": temperature,
    }
    if response_mime_type:
        config_kwargs["response_mime_type"] = response_mime_type

    config = types.GenerateContentConfig(**config_kwargs)

    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=config,
            )
            text = (response.text or "").strip()
            if not text:
                raise RuntimeError("Gemini returned an empty response.")
            return text
        except Exception as exc:
            last_exc = exc
            msg = str(exc).lower()
            is_transient = any(k in msg for k in ("429", "rate", "quota", "timeout", "503", "unavailable", "connection"))
            if attempt < max_retries and is_transient:
                delay = 2**attempt
                logger.warning("Gemini attempt %d failed (%s); retrying in %ds.", attempt, exc, delay)
                time.sleep(delay)
                continue
            break

    raise ExternalServiceError(
        "Gemini API",
        f"Failed to generate response from {settings.GEMINI_MODEL}: {last_exc}",
    )


def generate_json_strict(
    prompt: str,
    system_instruction: str = "You are an expert educational architect. Return valid JSON only.",
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """Generate and parse strict JSON via Gemini (or Groq if Gemini isn't configured), with 1 repair retry."""
    settings = get_settings()

    if settings.gemini_configured:
        raw = _call_gemini_raw(
            prompt=prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json",
        )
        try:
            return json.loads(_strip_json_fences(raw))
        except json.JSONDecodeError:
            # Repair attempt with correction instruction
            repair_prompt = (
                "The previous output was malformed JSON. Fix it and return ONLY valid JSON matching "
                "the exact requested schema, with no markdown fences or commentary:\n\n"
                + raw[:6000]
            )
            repaired = _call_gemini_raw(
                prompt=repair_prompt,
                system_instruction=system_instruction,
                temperature=0.0,
                response_mime_type="application/json",
            )
            try:
                return json.loads(_strip_json_fences(repaired))
            except json.JSONDecodeError as exc:
                raise ExternalServiceError(
                    "Gemini API",
                    "Gemini returned malformed JSON even after correction retry. Please retry.",
                ) from exc

    if settings.groq_configured:
        try:
            from groq import Groq

            client = Groq(api_key=settings.GROQ_API_KEY)
            resp = client.chat.completions.create(
                model=settings.GROQ_LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=3500,
                response_format={"type": "json_object"},
            )
            content = resp.choices[0].message.content or ""
            return json.loads(_strip_json_fences(content))
        except Exception as exc:
            raise ExternalServiceError("Groq LLM", f"JSON generation failed: {exc}") from exc

    raise ExternalServiceError(
        "AI Configuration",
        "GEMINI_API_KEY is not configured. Add GEMINI_API_KEY to .env to enable AI curriculum and notes generation.",
    )


def generate_json_with_brain(
    prompt: str,
    system_instruction: str = "You are an expert educational architect. Return valid JSON only.",
    temperature: float = 0.2,
) -> Optional[Dict[str, Any]]:
    """Optional JSON helper returning None when no LLM key is configured or on soft failure."""
    if not llm_available():
        return None
    try:
        return generate_json_strict(prompt=prompt, system_instruction=system_instruction, temperature=temperature)
    except Exception as exc:
        logger.warning("Optional LLM JSON call failed (%s).", exc)
        return None


def generate_text_with_brain(
    prompt: str,
    system_instruction: str = "You are an expert educational tutor.",
    temperature: float = 0.25,
) -> Optional[str]:
    """Call Gemini (primary) or Groq (secondary) for text/Markdown generation."""
    settings = get_settings()
    if settings.gemini_configured:
        try:
            return _call_gemini_raw(
                prompt=prompt,
                system_instruction=system_instruction,
                temperature=temperature,
                response_mime_type=None,
            )
        except Exception as exc:
            logger.warning("Gemini text generation failed (%s).", exc)
            return None

    if settings.groq_configured:
        try:
            from groq import Groq

            client = Groq(api_key=settings.GROQ_API_KEY)
            resp = client.chat.completions.create(
                model=settings.GROQ_LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=2000,
            )
            return (resp.choices[0].message.content or "").strip() or None
        except Exception as exc:
            logger.warning("Groq text generation failed (%s).", exc)
            return None

    return None
