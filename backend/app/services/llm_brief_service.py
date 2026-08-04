"""Optional LLM research brief layered on the deterministic financial report."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

LlmStatus = Literal["available", "disabled", "failed"]

SYSTEM_PROMPT = (
    "You are a cautious financial research assistant for an educational stock forecasting app. "
    "Write a short research brief grounded ONLY in the provided deterministic report. "
    "Do not invent prices, news, metrics, or recommendations. "
    "Do not give investment advice. "
    "Use clear prose in 2-4 short paragraphs. "
    "End with one sentence reminding the reader this is educational research only."
)


@dataclass(frozen=True)
class LlmBriefResult:
    status: LlmStatus
    brief: str | None = None
    provider: str | None = None
    model: str | None = None
    message: str = ""


def resolve_llm_config(settings: Settings) -> tuple[str, str, str] | None:
    """Return (provider, api_key, model) when LLM brief generation is enabled."""
    provider = (settings.llm_provider or "").strip().lower()
    api_key = (settings.llm_api_key or "").strip()
    if provider not in {"openai", "anthropic"} or not api_key:
        return None
    model = (settings.llm_model or "").strip()
    if not model:
        model = "gpt-4o-mini" if provider == "openai" else "claude-sonnet-4-20250514"
    return provider, api_key, model


async def generate_research_brief(markdown_report: str, settings: Settings) -> LlmBriefResult:
    config = resolve_llm_config(settings)
    if config is None:
        return LlmBriefResult(
            status="disabled",
            message=(
                "Set LLM_PROVIDER (openai|anthropic) and LLM_API_KEY to enable "
                "an optional AI research brief."
            ),
        )
    provider, api_key, model = config
    user_prompt = (
        "Summarize the following deterministic financial research report for a dashboard brief:\n\n"
        f"{markdown_report}"
    )
    try:
        if provider == "openai":
            text = await _call_openai(
                api_key=api_key,
                model=model,
                user_prompt=user_prompt,
                timeout_seconds=settings.llm_timeout_seconds,
            )
        else:
            text = await _call_anthropic(
                api_key=api_key,
                model=model,
                user_prompt=user_prompt,
                timeout_seconds=settings.llm_timeout_seconds,
            )
    except Exception as exc:
        logger.warning("LLM research brief failed: %s", exc)
        return LlmBriefResult(
            status="failed",
            provider=provider,
            model=model,
            message=f"LLM brief unavailable: {exc}",
        )
    brief = text.strip()
    if not brief:
        return LlmBriefResult(
            status="failed",
            provider=provider,
            model=model,
            message="LLM returned an empty brief.",
        )
    return LlmBriefResult(
        status="available",
        brief=brief,
        provider=provider,
        model=model,
        message="AI research brief generated from the deterministic report.",
    )


async def _call_openai(
    *, api_key: str, model: str, user_prompt: str, timeout_seconds: float
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
    return str(data["choices"][0]["message"]["content"])


async def _call_anthropic(
    *, api_key: str, model: str, user_prompt: str, timeout_seconds: float
) -> str:
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 700,
        "temperature": 0.2,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
    blocks = data.get("content") or []
    texts = [block.get("text", "") for block in blocks if block.get("type") == "text"]
    return "\n".join(part for part in texts if part).strip()
