# -*- coding: utf-8 -*-
"""
MVP-2D: provider-neutral generation contract + Gemini / OpenAI adapters.

Business logic (agents, memory, Phase 4-A) never sees provider specifics. An adapter turns
(system prompt, user prompt, temperature, max output tokens, optional JSON schema) into text and
reports finish reason / usage / identity / latency, or raises ProviderError with a normalized code.

No secrets are ever logged or placed into error messages.
"""
from __future__ import annotations

import copy
import os
import re
import time
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable, Optional

# ---------------------------------------------------------------------------
# Contract
# ---------------------------------------------------------------------------
FINISH_STOP = "STOP"
FINISH_MAX_TOKENS = "MAX_TOKENS"
FINISH_SAFETY = "SAFETY"
FINISH_OTHER = "OTHER"

ERROR_CODES = (
    "AUTH", "INVALID", "MODEL_NOT_FOUND", "RATE_LIMITED", "UNAVAILABLE", "TIMEOUT", "NETWORK",
)

SUPPORTED_PROVIDERS = ("gemini", "openai")
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._\-/]{0,127}")


def normalize_finish_reason(value: Any) -> str:
    text = str(value or "").upper()
    if "MAX_TOKENS" in text or "LENGTH" in text or "MAX_OUTPUT" in text:
        return FINISH_MAX_TOKENS
    if "SAFETY" in text or "CONTENT_FILTER" in text or "REFUSAL" in text or "BLOCK" in text:
        return FINISH_SAFETY
    if "STOP" in text or "END_TURN" in text or "COMPLETE" in text:
        return FINISH_STOP
    return FINISH_OTHER


@dataclass
class ProviderResult:
    ok: bool
    text: str
    finish_reason: str          # STOP | MAX_TOKENS | SAFETY | OTHER
    usage: dict                 # {"input": int|None, "output": int|None, "reasoning": int|None}
    provider: str
    model: str
    latency_s: float
    native_finish_reason: str = ""   # provider's own wording, for logs/compat only
    raw: Any = field(default=None, repr=False)


class ProviderError(Exception):
    def __init__(self, code, *, retryable, availability=None, http_status=None,
                 provider="", model="", message="", failure=None):
        super().__init__(message or code)
        self.code = code
        self.retryable = bool(retryable)
        # availability = "the provider/model could not serve us right now" (503, capacity 429).
        self.availability = (
            bool(availability) if availability is not None
            else (code == "UNAVAILABLE" or (code == "RATE_LIMITED" and bool(retryable)))
        )
        self.http_status = http_status
        self.provider = provider
        self.model = model
        self.message = message or code
        self.failure = failure      # legacy failure object when the adapter already produced one


class ProviderChainError(ValueError):
    pass


def parse_provider_chain(raw):
    """
    MARKETING_PROVIDER_CHAIN -> [(provider, model), ...] or None when unset/blank.
    Accepted: "gemini:<model>"  or  "gemini:<model>,openai:<model>".  Anything else is malformed
    (the caller fails closed: no provider is called).
    """
    if raw is None or not str(raw).strip():
        return None
    entries = [part.strip() for part in str(raw).split(",")]
    if len(entries) not in (1, 2) or any(not entry for entry in entries):
        raise ProviderChainError("CHAIN_SHAPE_INVALID")
    chain = []
    for entry in entries:
        provider, sep, model = entry.partition(":")
        provider = provider.strip().lower()
        model = model.strip()
        if not sep or provider not in SUPPORTED_PROVIDERS or _MODEL_NAME.fullmatch(model) is None:
            raise ProviderChainError("CHAIN_ENTRY_INVALID")
        chain.append((provider, model))
    if chain[0][0] != "gemini":
        raise ProviderChainError("CHAIN_PRIMARY_MUST_BE_GEMINI")
    if len(chain) == 2 and chain[1][0] != "openai":
        raise ProviderChainError("CHAIN_FALLBACK_MUST_BE_OPENAI")
    return chain


# ---------------------------------------------------------------------------
# Gemini
# ---------------------------------------------------------------------------
_GEMINI_CODE_MAP = {
    "GEMINI_AUTH_ERROR": "AUTH",
    "GEMINI_INVALID_REQUEST": "INVALID",
    "GEMINI_MODEL_NOT_FOUND": "MODEL_NOT_FOUND",
    "GEMINI_RATE_LIMITED": "RATE_LIMITED",
    "GEMINI_SERVICE_UNAVAILABLE": "UNAVAILABLE",
    "GEMINI_TIMEOUT": "TIMEOUT",
    "GEMINI_NETWORK_ERROR": "NETWORK",
}


class GeminiAdapter:
    """Thin wrapper over the existing google-genai call; behaviour is unchanged."""
    name = "gemini"

    def __init__(self, client=None, api_key=None, classify: Optional[Callable] = None):
        self.client = client
        self.api_key = api_key
        self.classify = classify

    def is_configured(self):
        return self.client is not None or bool(str(self.api_key or os.environ.get("GEMINI_API_KEY", "")).strip())

    def _client(self):
        if self.client is None:
            from google import genai
            self.client = genai.Client(api_key=self.api_key or os.environ.get("GEMINI_API_KEY"))
        return self.client

    def generate(self, model, system_prompt, user_prompt, temperature, max_output_tokens,
                 response_schema=None, timeout_s=None):
        from google.genai import types

        kwargs = {
            "system_instruction": system_prompt,
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        }
        if response_schema is not None:
            kwargs["response_mime_type"] = "application/json"
            kwargs["response_json_schema"] = response_schema
        if timeout_s:
            kwargs["http_options"] = types.HttpOptions(timeout=int(float(timeout_s) * 1000))
        config = types.GenerateContentConfig(**kwargs)

        started = time.time()
        try:
            response = self._client().models.generate_content(
                model=model, contents=user_prompt, config=config)
        except Exception as exc:
            raise self._to_error(exc, model) from None

        text = getattr(response, "text", None)
        native = ""
        try:
            native = str(response.candidates[0].finish_reason)
        except Exception:
            native = ""
        usage_meta = getattr(response, "usage_metadata", None)
        usage = {
            "input": getattr(usage_meta, "prompt_token_count", None),
            "output": getattr(usage_meta, "candidates_token_count", None),
            "reasoning": getattr(usage_meta, "thoughts_token_count", None),
        }
        return ProviderResult(
            ok=True, text="" if text is None else text, finish_reason=normalize_finish_reason(native),
            usage=usage, provider=self.name, model=model, latency_s=time.time() - started,
            native_finish_reason=native, raw=response)

    def _to_error(self, exc, model):
        if self.classify is None:
            return ProviderError("UNAVAILABLE" if "503" in str(exc) else "INVALID", retryable=False,
                                 provider=self.name, model=model, message=str(exc)[:200])
        failure = self.classify(exc)
        error = failure["error"]
        code = _GEMINI_CODE_MAP.get(error.get("code"), "INVALID")
        context = error.get("context") or {}
        return ProviderError(
            code, retryable=bool(error.get("retryable")), http_status=context.get("status_code"),
            provider=self.name, model=model, message=str(error.get("message", ""))[:300], failure=failure)


# ---------------------------------------------------------------------------
# OpenAI (REST over `requests`; no official SDK dependency)
# ---------------------------------------------------------------------------
OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"
OPENAI_DEFAULT_TIMEOUT_S = 90.0
# Extra request fields for specific models only (exact name or its dated snapshot "<name>-...").
# gpt-6-luna: reasoning disabled so the agents' temperature contracts (0.3 / 0.7 / 0.1) apply.
OPENAI_MODEL_REQUEST_OPTIONS = {
    "gpt-6-luna": {"reasoning_effort": "none"},
}


def _model_request_options(model):
    name = str(model or "")
    for base, options in OPENAI_MODEL_REQUEST_OPTIONS.items():
        if name == base or name.startswith(base + "-"):
            return dict(options)
    return {}
_KEY_PATTERN = re.compile(r"(sk-[A-Za-z0-9_\-]{4})[A-Za-z0-9_\-]*")


def _redact(text):
    return _KEY_PATTERN.sub(r"\1***", str(text or ""))


def to_openai_strict_schema(schema):
    """
    JSON Schema -> OpenAI Structured Outputs (strict) form: every object gets additionalProperties:false.
    Fails closed if an object has optional properties (strict mode needs all properties required),
    so semantics are never silently changed.
    """
    def walk(node):
        if isinstance(node, dict):
            out = {key: walk(value) for key, value in node.items()}
            if out.get("type") == "object" or "properties" in out:
                props = out.get("properties", {})
                if set(out.get("required", [])) != set(props):
                    raise ValueError("SCHEMA_NOT_STRICT_COMPATIBLE")
                out["additionalProperties"] = False
            return out
        if isinstance(node, list):
            return [walk(item) for item in node]
        return node

    return walk(copy.deepcopy(schema))


class OpenAIAdapter:
    name = "openai"

    def __init__(self, api_key=None, http_post: Optional[Callable] = None):
        self.api_key = api_key
        self.http_post = http_post

    def _key(self):
        return str(self.api_key or os.environ.get("OPENAI_API_KEY", "")).strip()

    def is_configured(self):
        return bool(self._key())

    def _post(self):
        if self.http_post is not None:
            return self.http_post
        import requests
        return requests.post

    def build_payload(self, model, system_prompt, user_prompt, temperature, max_output_tokens, response_schema):
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": str(system_prompt)})
        messages.append({"role": "user", "content": str(user_prompt)})
        payload = {"model": model, "messages": messages}
        payload.update(_model_request_options(model))
        if temperature is not None:
            payload["temperature"] = temperature
        if max_output_tokens is not None:
            payload["max_completion_tokens"] = int(max_output_tokens)
        if response_schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "marketing_agent_response",
                    "strict": True,
                    "schema": to_openai_strict_schema(response_schema),
                },
            }
        return payload

    def generate(self, model, system_prompt, user_prompt, temperature, max_output_tokens,
                 response_schema=None, timeout_s=None):
        key = self._key()
        if not key:
            raise ProviderError("AUTH", retryable=False, provider=self.name, model=model,
                                message="OPENAI_API_KEY_MISSING")
        try:
            payload = self.build_payload(model, system_prompt, user_prompt, temperature,
                                         max_output_tokens, response_schema)
        except ValueError as exc:
            raise ProviderError("INVALID", retryable=False, provider=self.name, model=model,
                                message=str(exc)) from None

        started = time.time()
        try:
            response = self._post()(
                OPENAI_CHAT_COMPLETIONS_URL,
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                json=payload,
                timeout=float(timeout_s or OPENAI_DEFAULT_TIMEOUT_S),
                allow_redirects=False,
            )
        except Exception as exc:
            name = type(exc).__name__
            if "Timeout" in name:
                raise ProviderError("TIMEOUT", retryable=True, provider=self.name, model=model,
                                    message="OPENAI_TIMEOUT") from None
            raise ProviderError("NETWORK", retryable=True, provider=self.name, model=model,
                                message="OPENAI_NETWORK_ERROR:" + name) from None

        status = int(getattr(response, "status_code", 0) or 0)
        if status != 200:
            raise self._http_error(response, status, model)

        try:
            body = response.json()
            choice = body["choices"][0]
            message = choice.get("message") or {}
        except Exception:
            raise ProviderError("UNAVAILABLE", retryable=False, availability=False, provider=self.name,
                                model=model, http_status=status, message="OPENAI_RESPONSE_UNREADABLE") from None

        content = message.get("content")
        native = str(choice.get("finish_reason") or "")
        finish = normalize_finish_reason(native)
        if message.get("refusal"):
            finish = FINISH_SAFETY
        usage_raw = body.get("usage") or {}
        details = usage_raw.get("completion_tokens_details") or {}
        usage = {
            "input": usage_raw.get("prompt_tokens"),
            "output": usage_raw.get("completion_tokens"),
            "reasoning": details.get("reasoning_tokens"),
        }
        return ProviderResult(
            ok=True, text=content if isinstance(content, str) else "", finish_reason=finish,
            usage=usage, provider=self.name, model=str(body.get("model") or model),
            latency_s=time.time() - started, native_finish_reason=native, raw=None)

    def _http_error(self, response, status, model):
        error_code = ""
        try:
            error_code = str((response.json().get("error") or {}).get("code") or "")
        except Exception:
            error_code = ""
        base = dict(provider=self.name, model=model, http_status=status)
        if status in (401, 403):
            return ProviderError("AUTH", retryable=False, message="OPENAI_AUTH_ERROR", **base)
        if status == 404:
            return ProviderError("MODEL_NOT_FOUND", retryable=False, message="OPENAI_MODEL_NOT_FOUND", **base)
        if status == 408:
            return ProviderError("TIMEOUT", retryable=True, message="OPENAI_TIMEOUT", **base)
        if status == 429:
            if "quota" in error_code.lower():
                return ProviderError("RATE_LIMITED", retryable=False, availability=False,
                                     message="OPENAI_QUOTA_EXHAUSTED", **base)
            return ProviderError("RATE_LIMITED", retryable=True, message="OPENAI_RATE_LIMITED", **base)
        if status in (500, 502, 503, 504):
            return ProviderError("UNAVAILABLE", retryable=True, message="OPENAI_SERVICE_UNAVAILABLE", **base)
        if 400 <= status < 500:
            return ProviderError("INVALID", retryable=False,
                                 message="OPENAI_INVALID_REQUEST:" + _redact(error_code)[:60], **base)
        return ProviderError("UNAVAILABLE", retryable=False, availability=False,
                             message="OPENAI_UNEXPECTED_STATUS", **base)
