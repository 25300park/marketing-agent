from __future__ import annotations

import copy
import hashlib
import json
import re
from typing import Any, Dict, Iterable, List

CHANNEL_CONTENT_ADAPTER_VERSION = "OPS002/v1"
SUPPORTED_CHANNELS = (
    "FACEBOOK",
    "INSTAGRAM",
    "TIKTOK",
    "YOUTUBE",
    "THREADS",
    "X",
)

# Internal safety defaults. These are product-policy limits, not claims about
# provider maximums. They can be changed later without changing the contract.
DEFAULT_POLICY_LIMITS = {
    "FACEBOOK": {"text": 5000, "title": 180},
    "INSTAGRAM": {"text": 2200, "title": 0},
    "TIKTOK": {"text": 2200, "title": 0},
    "YOUTUBE": {"text": 5000, "title": 100},
    "THREADS": {"text": 500, "title": 0},
    "X": {"text": 280, "title": 0},
}


def _stable_hash(value: Any) -> str:
    raw = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _clean_text(value: Any) -> str:
    text = str(value or "").strip()
    return re.sub(r"[ \t]+", " ", text)


def _clean_multiline(value: Any) -> str:
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def _normalize_hashtags(values: Any) -> List[str]:
    if values is None:
        return []

    if isinstance(values, str):
        parts = re.split(r"[,\s]+", values.strip())
    elif isinstance(values, Iterable) and not isinstance(values, (bytes, dict)):
        parts = list(values)
    else:
        parts = [values]

    out: List[str] = []
    seen = set()

    for item in parts:
        token = str(item or "").strip()
        if not token:
            continue

        token = token.lstrip("#")
        token = re.sub(r"[^\w가-힣]+", "", token, flags=re.UNICODE)
        if not token:
            continue

        normalized = "#" + token
        key = normalized.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(normalized)

    return out


def _truncate(text: str, limit: int) -> str:
    if not limit or limit <= 0 or len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    return text[: limit - 1].rstrip() + "…"


def _join_nonempty(parts: Iterable[str], separator: str = "\n\n") -> str:
    return separator.join([part for part in parts if part])


class ChannelContentAdapterService:
    """
    Deterministic, provider-write-free content transformation layer.

    This service does not publish, activate providers, change approvals,
    or mutate the supplied master content. It only derives channel payloads.
    """

    def __init__(self, policy_limits: Dict[str, Dict[str, int]] | None = None):
        self.policy_limits = copy.deepcopy(DEFAULT_POLICY_LIMITS)
        if policy_limits:
            for channel, limits in policy_limits.items():
                normalized = str(channel or "").upper()
                if normalized not in self.policy_limits:
                    continue
                self.policy_limits[normalized].update(
                    {
                        key: int(value)
                        for key, value in (limits or {}).items()
                        if key in {"text", "title"} and value is not None
                    }
                )

    @staticmethod
    def supported_channels() -> List[str]:
        return list(SUPPORTED_CHANNELS)

    def adapt_all(self, master_content: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        return {
            channel: self.adapt(master_content, channel)
            for channel in SUPPORTED_CHANNELS
        }

    def adapt(self, master_content: Dict[str, Any], channel: str) -> Dict[str, Any]:
        if not isinstance(master_content, dict):
            raise ValueError("MASTER_CONTENT_REQUIRED")

        channel = str(channel or "").strip().upper()
        if channel not in SUPPORTED_CHANNELS:
            raise ValueError("UNSUPPORTED_CHANNEL")

        source = copy.deepcopy(master_content)
        source_hash = _stable_hash(source)

        content_id = _clean_text(
            source.get("content_id")
            or source.get("id")
            or source.get("content_ref")
            or ""
        )
        version = _clean_text(source.get("version") or "v1")
        title = _clean_text(source.get("title") or source.get("headline") or "")
        body = _clean_multiline(
            source.get("body")
            or source.get("caption")
            or source.get("content_body")
            or source.get("text")
            or ""
        )
        cta = _clean_text(source.get("cta") or source.get("call_to_action") or "")
        url = _clean_text(source.get("url") or source.get("link") or "")
        hashtags = _normalize_hashtags(source.get("hashtags") or [])

        payload = self._build_channel_payload(
            channel=channel,
            title=title,
            body=body,
            cta=cta,
            url=url,
            hashtags=hashtags,
        )

        result: Dict[str, Any] = {
            "adapter_version": CHANNEL_CONTENT_ADAPTER_VERSION,
            "channel": channel,
            "source_content_id": content_id,
            "source_version": version,
            "source_hash": source_hash,
            "payload": payload,
            "governance": {
                "requires_qa": True,
                "requires_ceo_approval": True,
                "publisher_gate_required": True,
                "publication_authority": False,
                "provider_write_allowed": False,
                "provider_activation_allowed": False,
            },
        }
        result["derived_hash"] = _stable_hash(result)
        return result

    def _build_channel_payload(
        self,
        *,
        channel: str,
        title: str,
        body: str,
        cta: str,
        url: str,
        hashtags: List[str],
    ) -> Dict[str, Any]:
        limits = self.policy_limits[channel]
        hashtag_text = " ".join(hashtags)

        if channel == "FACEBOOK":
            text = _join_nonempty([body, cta, url, hashtag_text])
            return {
                "message": _truncate(text, limits["text"]),
                "title": _truncate(title, limits["title"]),
                "link": url,
                "hashtags": hashtags,
            }

        if channel == "INSTAGRAM":
            caption = _join_nonempty([body, cta, hashtag_text, url])
            return {
                "caption": _truncate(caption, limits["text"]),
                "hashtags": hashtags,
                "link": url,
            }

        if channel == "TIKTOK":
            caption = _join_nonempty([title, body, cta, hashtag_text], "\n")
            return {
                "caption": _truncate(caption, limits["text"]),
                "hashtags": hashtags,
                "link": url,
            }

        if channel == "YOUTUBE":
            description = _join_nonempty([body, cta, url, hashtag_text])
            return {
                "title": _truncate(title or body[:100], limits["title"]),
                "description": _truncate(description, limits["text"]),
                "hashtags": hashtags,
                "link": url,
            }

        if channel == "THREADS":
            text = _join_nonempty([body, cta, url, hashtag_text], "\n")
            return {
                "text": _truncate(text, limits["text"]),
                "hashtags": hashtags,
                "link": url,
            }

        if channel == "X":
            # Preserve the most important business message first. URL and CTA
            # are appended only while remaining inside the internal safe limit.
            parts = [body or title, cta, url, hashtag_text]
            text = _join_nonempty(parts, " ")
            return {
                "text": _truncate(text, limits["text"]),
                "hashtags": hashtags,
                "link": url,
            }

        raise ValueError("UNSUPPORTED_CHANNEL")
