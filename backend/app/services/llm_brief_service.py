"""Optional LLM helpers grounded in deterministic app data only."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Literal

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)

LlmStatus = Literal["available", "disabled", "failed", "skipped"]
SupportedProvider = Literal["openai", "anthropic", "groq", "gemini", "openrouter"]

SUPPORTED_PROVIDERS = frozenset({"openai", "anthropic", "groq", "gemini", "openrouter"})

DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-20250514",
    "groq": "llama-3.3-70b-versatile",
    "gemini": "gemini-2.0-flash",
    "openrouter": "meta-llama/llama-3.3-70b-instruct:free",
}

OPENAI_COMPAT_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}

BASE_RULES = (
    "You are a cautious financial research assistant for an educational stock forecasting app. "
    "Ground answers ONLY in the provided structured context. "
    "Do not invent prices, news, metrics, rankings, or recommendations. "
    "Do not give investment advice. "
    "Always remind the reader this is educational research only when writing prose."
)

BRIEF_SYSTEM = (
    f"{BASE_RULES} "
    "Write a short research brief in 2-4 short paragraphs summarizing the deterministic report."
)

RANK_SYSTEM = (
    f"{BASE_RULES} "
    "Write exactly one short paragraph explaining the watchlist ranking order using only "
    "rank, score, signal_status, and reason for each symbol. Do not invent metrics."
)

RISK_SYSTEM = (
    f"{BASE_RULES} "
    "Rewrite the provided metrics into plain-English risk notes in 2-4 short sentences. "
    "End with one sentence stating this is educational research only and not investment advice."
)

NEWS_SYSTEM = (
    f"{BASE_RULES} "
    "Write exactly three bullet lines summarizing only the provided headlines and how they "
    "relate to the provided forecast snapshot. If a headline is unrelated, say so briefly. "
    "Do not invent headlines."
)

NEWS_PANEL_SYSTEM = (
    f"{BASE_RULES} "
    "Write a short AI news summary for a stock dashboard. Use 3-4 short bullet lines grounded "
    "ONLY in the provided headlines (title, source, sentiment). Do not invent headlines, "
    "prices, or recommendations. Mention overall tone only if supported by the labels."
)

ASK_SYSTEM = (
    f"{BASE_RULES} "
    "Answer the user question using ONLY the provided report markdown and forecast JSON. "
    "If the question cannot be answered from that context, refuse politely in one or two "
    "sentences and say you can only discuss the current report and forecast."
)

DISABLED_MESSAGE = (
    "Set LLM_PROVIDER (groq|gemini|openrouter|openai|anthropic) and LLM_API_KEY "
    "to enable optional AI features. Groq and Gemini free tiers work without paid OpenAI credits."
)


@dataclass(frozen=True)
class LlmBriefResult:
    status: LlmStatus
    brief: str | None = None
    provider: str | None = None
    model: str | None = None
    message: str = ""


@dataclass(frozen=True)
class LlmTextResult:
    status: LlmStatus
    text: str | None = None
    provider: str | None = None
    model: str | None = None
    message: str = ""
    refused: bool = False


def resolve_llm_config(settings: Settings) -> tuple[str, str, str] | None:
    """Return (provider, api_key, model) when LLM generation is enabled."""
    provider = (settings.llm_provider or "").strip().lower()
    api_key = (settings.llm_api_key or "").strip()
    if provider not in SUPPORTED_PROVIDERS or not api_key:
        return None
    model = (settings.llm_model or "").strip() or DEFAULT_MODELS[provider]
    return provider, api_key, model


def format_llm_failure(exc: BaseException, *, provider: str) -> str:
    """Map provider HTTP/quota failures to actionable dashboard copy."""
    status_code: int | None = None
    body = ""
    if isinstance(exc, httpx.HTTPStatusError):
        status_code = exc.response.status_code
        try:
            body = exc.response.text[:400]
        except Exception:
            body = ""
    text = f"{exc} {body}".lower()

    if status_code == 429 or "too many requests" in text or "rate limit" in text:
        if provider in {"openai", "anthropic"}:
            return (
                "LLM rate limit or quota hit. Add provider credits, wait and retry, "
                "or switch LLM_PROVIDER to groq or gemini (free tiers)."
            )
        return (
            "LLM rate limit hit on the free tier. Wait a minute and retry, "
            "or switch LLM_PROVIDER / LLM_MODEL."
        )
    if status_code in {401, 403} or "invalid api key" in text or "incorrect api key" in text:
        return "LLM API key was rejected. Check LLM_API_KEY for the selected provider."
    if status_code == 402 or "insufficient_quota" in text or (
        "credit" in text and ("billing" in text or "quota" in text or "balance" in text)
    ):
        return (
            "LLM provider has no usable credits/quota. Add credits, or switch "
            "LLM_PROVIDER to groq or gemini."
        )
    return "LLM feature unavailable. Check provider status, LLM_MODEL, and try again."


async def generate_research_brief(markdown_report: str, settings: Settings) -> LlmBriefResult:
    result = await complete_llm(
        system_prompt=BRIEF_SYSTEM,
        user_prompt=(
            "Summarize the following deterministic financial research report "
            f"for a dashboard brief:\n\n{markdown_report}"
        ),
        settings=settings,
        success_message="AI research brief generated from the deterministic report.",
    )
    return LlmBriefResult(
        status=result.status,
        brief=result.text,
        provider=result.provider,
        model=result.model,
        message=result.message,
    )


async def explain_ranking(rows: list[dict[str, Any]], settings: Settings) -> LlmTextResult:
    if not rows:
        return LlmTextResult(
            status="skipped",
            message="Rank at least one symbol before requesting an explanation.",
        )
    payload = [
        {
            "symbol": row.get("symbol"),
            "rank": row.get("rank"),
            "score": row.get("score"),
            "signal_status": row.get("signal_status"),
            "reason": row.get("reason"),
        }
        for row in rows
    ]
    return await complete_llm(
        system_prompt=RANK_SYSTEM,
        user_prompt=(
            "Explain this watchlist ranking in one paragraph using only these fields:\n"
            f"{json.dumps(payload, indent=2)}"
        ),
        settings=settings,
        success_message="Ranking explanation generated from score/signal/reason fields only.",
    )


async def rewrite_risk_notes(context: dict[str, Any], settings: Settings) -> LlmTextResult:
    return await complete_llm(
        system_prompt=RISK_SYSTEM,
        user_prompt=(
            "Rewrite these forecast metrics into plain-English risk notes:\n"
            f"{json.dumps(context, indent=2, default=str)}"
        ),
        settings=settings,
        success_message="Risk notes rewritten from forecast metrics.",
    )


async def digest_news(
    *,
    headlines: list[dict[str, Any]],
    forecast_snapshot: dict[str, Any],
    settings: Settings,
) -> LlmTextResult:
    if not headlines:
        return LlmTextResult(
            status="skipped",
            message="No news headlines available to digest for this symbol.",
        )
    return await complete_llm(
        system_prompt=NEWS_SYSTEM,
        user_prompt=(
            "Create a 3-bullet news digest from these headlines and forecast snapshot.\n"
            f"Forecast snapshot:\n{json.dumps(forecast_snapshot, indent=2, default=str)}\n\n"
            f"Headlines:\n{json.dumps(headlines, indent=2, default=str)}"
        ),
        settings=settings,
        success_message="News digest generated from fetched headlines only.",
    )


async def summarize_ticker_news(
    *,
    symbol: str,
    headlines: list[dict[str, Any]],
    settings: Settings,
) -> LlmTextResult:
    if not headlines:
        return LlmTextResult(
            status="skipped",
            message="No news headlines available to summarize for this symbol.",
        )
    return await complete_llm(
        system_prompt=NEWS_PANEL_SYSTEM,
        user_prompt=(
            f"Summarize recent news for {symbol} from these headlines only:\n"
            f"{json.dumps(headlines, indent=2, default=str)}"
        ),
        settings=settings,
        success_message="AI news summary generated from fetched headlines only.",
    )


async def answer_report_question(
    *,
    question: str,
    report_markdown: str,
    forecast_context: dict[str, Any],
    settings: Settings,
) -> LlmTextResult:
    cleaned = question.strip()
    if len(cleaned) < 3:
        return LlmTextResult(
            status="failed",
            message="Ask a longer question about the current report or forecast.",
        )
    result = await complete_llm(
        system_prompt=ASK_SYSTEM,
        user_prompt=(
            f"Question: {cleaned}\n\n"
            f"Report markdown:\n{report_markdown}\n\n"
            f"Forecast JSON:\n{json.dumps(forecast_context, indent=2, default=str)}"
        ),
        settings=settings,
        success_message="Answer grounded in the current report and forecast.",
    )
    if result.status == "available" and result.text:
        refused = _looks_like_refusal(result.text)
        return LlmTextResult(
            status=result.status,
            text=result.text,
            provider=result.provider,
            model=result.model,
            message=result.message,
            refused=refused,
        )
    return result


def _looks_like_refusal(text: str) -> bool:
    lowered = text.lower()
    markers = (
        "cannot be answered",
        "can't be answered",
        "only discuss the current report",
        "not in the provided",
        "outside that context",
        "do not have that information",
        "refuse",
    )
    return any(marker in lowered for marker in markers)


async def complete_llm(
    *,
    system_prompt: str,
    user_prompt: str,
    settings: Settings,
    success_message: str,
) -> LlmTextResult:
    config = resolve_llm_config(settings)
    if config is None:
        return LlmTextResult(status="disabled", message=DISABLED_MESSAGE)
    provider, api_key, model = config
    try:
        if provider == "anthropic":
            text = await _call_anthropic(
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                timeout_seconds=settings.llm_timeout_seconds,
            )
        elif provider == "gemini":
            text = await _call_gemini(
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                timeout_seconds=settings.llm_timeout_seconds,
            )
        else:
            text = await _call_openai_compatible(
                url=OPENAI_COMPAT_URLS[provider],
                api_key=api_key,
                model=model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                timeout_seconds=settings.llm_timeout_seconds,
                provider=provider,
            )
    except Exception as exc:
        logger.warning("LLM call failed (%s): %s", provider, exc)
        return LlmTextResult(
            status="failed",
            provider=provider,
            model=model,
            message=format_llm_failure(exc, provider=provider),
        )
    cleaned = text.strip()
    if not cleaned:
        return LlmTextResult(
            status="failed",
            provider=provider,
            model=model,
            message="LLM returned an empty response.",
        )
    return LlmTextResult(
        status="available",
        text=cleaned,
        provider=provider,
        model=model,
        message=success_message,
    )


async def _call_openai_compatible(
    *,
    url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_seconds: float,
    provider: str,
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if provider == "openrouter":
        headers["HTTP-Referer"] = "https://github.com/stock-agent-ops"
        headers["X-Title"] = "Stock Agent Ops"
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    return str(data["choices"][0]["message"]["content"])


async def _call_anthropic(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_seconds: float,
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
        "system": system_prompt,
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


async def _call_gemini(
    *,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout_seconds: float,
) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 700},
    }
    async with httpx.AsyncClient(timeout=timeout_seconds) as client:
        response = await client.post(url, params={"key": api_key}, json=payload)
        response.raise_for_status()
        data = response.json()
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    return "\n".join(str(part.get("text", "")) for part in parts if part.get("text")).strip()
