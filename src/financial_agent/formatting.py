"""Formatting, prompt-injection sanitization, and bilingual financial disclaimers."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping

from .schemas import AgentResult, AssetQuote

_PERSIAN_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

DISCLAIMER_EN = (
    "Disclaimer: This output is for informational and educational purposes only "
    "and does not constitute financial, investment, tax, or legal advice."
)
DISCLAIMER_FA = "سلب مسئولیت: این تحلیل صرفاً جنبه اطلاع‌رسانی و آموزشی دارد و توصیه مالی یا سرمایه‌گذاری محسوب نمی‌شود."


def is_persian_text(text: str) -> bool:
    """Return True if the input contains Persian/Arabic script characters."""
    return bool(_PERSIAN_CHAR_RE.search(text))


def get_disclaimer(question: str) -> str:
    """Return a language-appropriate financial disclaimer."""
    return DISCLAIMER_FA if is_persian_text(question) else DISCLAIMER_EN


def sanitize_untrusted_text(text: str, *, max_length: int = 2000) -> str:
    """Strip control characters and bound length for untrusted user or upstream text."""
    cleaned = _CONTROL_CHARS_RE.sub(" ", text).strip()
    if len(cleaned) > max_length:
        return cleaned[:max_length]
    return cleaned


def format_quote_line(quote: AssetQuote, *, persian: bool = False) -> str:
    """Render a single AssetQuote as a concise human-readable line."""
    label_map_fa = {"gold": "طلا (انس جهانی)", "usd": "دلار", "btc": "بیت‌کوین"}
    label_map_en = {"gold": "Gold (XAU/USD troy oz)", "usd": "USD", "btc": "Bitcoin (BTC/USD)"}
    label = label_map_fa[quote.asset] if persian else label_map_en[quote.asset]

    if quote.price is None:
        if persian:
            return f"{label}: در دسترس نیست ({quote.status})"
        return f"{label}: unavailable ({quote.status})"

    demo_tag = " [DEMO FIXTURE]" if quote.is_demo else ""
    fallback_tag = " [fallback]" if quote.status == "fallback" else ""
    if persian:
        currency_fa = {"USD": "دلار", "IRR": "ریال", "TOMAN": "تومان"}.get(
            quote.currency, quote.currency
        )
        return f"قیمت {label}: {quote.price:,.2f} {currency_fa}{fallback_tag}{demo_tag}"
    return f"{label}: {quote.price:,.2f} {quote.currency}{fallback_tag}{demo_tag}"


def serialize_quotes_for_prompt(quotes: Mapping[str, AssetQuote]) -> str:
    """Serialize normalized quotes as strict JSON to minimize prompt-injection surface."""
    payload = [
        {
            "asset": q.asset,
            "symbol": q.symbol,
            "price": q.price,
            "currency": q.currency,
            "unit": q.unit,
            "source": sanitize_untrusted_text(q.source, max_length=64),
            "status": q.status,
            "fetched_at_utc": q.fetched_at.isoformat(),
            "is_demo": q.is_demo,
            "error": sanitize_untrusted_text(q.error, max_length=160) if q.error else None,
        }
        for q in quotes.values()
    ]
    return json.dumps(payload, ensure_ascii=False, indent=2)


def format_cli_report(result: AgentResult) -> str:
    """Render a clean terminal report for CLI execution."""
    persian = is_persian_text(result.question)
    lines: list[str] = []
    if result.is_demo:
        banner = (
            "[DEMO MODE — داده‌های نمونه آفلاین، نه قیمت زنده بازار]"
            if persian
            else "[DEMO MODE — Offline fixture quotes, not live market data]"
        )
        lines.append(banner)
        lines.append("")

    if result.quotes:
        header = "داده‌های بازار:" if persian else "Market Snapshot:"
        lines.append(header)
        for quote in result.quotes.values():
            lines.append(f"  - {format_quote_line(quote, persian=persian)}")
        lines.append("")

    lines.append(result.analysis.strip())

    if result.disclaimer not in result.analysis:
        lines.append("")
        lines.append(result.disclaimer)

    return "\n".join(lines)
