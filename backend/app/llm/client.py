"""Opt in with LLM_ENABLED=true and an organizer-approved chat completions URL.

LLM_PROVIDER=openai_compatible requires LLM_API_KEY. For a keyless local
server use LLM_PROVIDER=local with a loopback LLM_BASE_URL ending in /v1.
Set LLM_MODEL explicitly. LLM_TIMEOUT_SECONDS defaults to 20.
"""
import math
import os

import httpx

from .fallback import fallback
from .prompts import messages
from .validator import validate


def explain(choices):
    if os.getenv("LLM_ENABLED", "false").strip().lower() != "true":
        return fallback(choices, "disabled")
    provider = os.getenv("LLM_PROVIDER", "").strip().lower().replace("-", "_")
    model = os.getenv("LLM_MODEL", "").strip()
    key = os.getenv("LLM_API_KEY", "").strip()
    base = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
    if not base or not model or provider not in ("local", "openai_compatible"):
        return fallback(choices, "unconfigured")
    if provider == "openai_compatible" and not key:
        return fallback(choices, "missing_api_key")
    try:
        timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
        url = httpx.URL(base)
        loopback = url.host in ("127.0.0.1", "localhost", "::1")
        if (not math.isfinite(timeout) or timeout <= 0 or not url.host or url.userinfo
                or url.query or url.fragment or (provider == "local" and not loopback)
                or not (url.scheme == "https" or (loopback and url.scheme == "http"))):
            return fallback(choices, "invalid_configuration")
        headers = {"Authorization": f"Bearer {key}"} if provider == "openai_compatible" else {}
        response = httpx.post(
            f"{base}/chat/completions", headers=headers, timeout=timeout,
            follow_redirects=False, trust_env=False,
            json={"model": model, "messages": messages(choices),
                  "response_format": {"type": "json_object"}},
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return {"explanations": validate(content, choices),
                "explanation_source": "configured_llm", "fallback_reason": None}
    except httpx.TimeoutException:
        return fallback(choices, "timeout")
    except (httpx.HTTPError, OSError):
        return fallback(choices, "provider_unavailable")
    except (KeyError, IndexError, TypeError, ValueError, httpx.InvalidURL, OverflowError, RecursionError):
        return fallback(choices, "invalid_response")
