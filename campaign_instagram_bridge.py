# -*- coding: utf-8 -*-
"""Phase 6B: Campaign -> Instagram Graph API publishing bridge.

Reuses MetaInstagramAdapter (2-step media container + media_publish), LiveHttpTransport,
CredentialResolver, CampaignOperationsStore audit receipts, and CampaignApprovalService.
No DB schema changes.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from urllib.parse import urlparse

from campaign_wordpress_draft_bridge import (
    _agent,
    _structured,
    _truthy,
    split_title,
)
from phase22_meta_instagram_adapter import MetaInstagramAdapter
from src.foundations.campaign_contracts import ApprovalType
from src.foundations.publishing_contracts import utc_now

EVENT_IG_REQUESTED = "INSTAGRAM_PUBLISH_REQUESTED"
EVENT_IG_PUBLISHED = "INSTAGRAM_PUBLISHED"
EVENT_IG_FAILED = "INSTAGRAM_PUBLISH_FAILED"
DEFAULT_IG_CREDENTIAL_REF = "credential-ref://instagram/account-publisher-primary"
_DEFINITE_IG_FAILURE_CLASSES = {"PRECONDITION", "AUTH_ERROR", "CLIENT_ERROR", "RATE_LIMIT", "PROVIDER_ERROR"}


def _build_instagram_caption(campaign, article_task, *, override_caption=None):
    if override_caption is not None and str(override_caption).strip():
        return str(override_caption).strip()[:2200]
    article = str(_structured(article_task).get("response") or "")
    title, body = split_title(article, campaign.get("title"))
    plain = re.sub(r"^#{1,6}\s+", "", body, flags=re.MULTILINE)
    plain = re.sub(r"\*\*(.+?)\*\*", r"\1", plain).strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", plain) if p.strip()]
    excerpt = paragraphs[0][:500] if paragraphs else ""
    hashtags = "#MRHOMES #BGC #Makati #MetroManilaRealEstate"
    parts = [p for p in [title, excerpt, hashtags] if p]
    return "\n\n".join(parts).strip()[:2200]


def _is_https_url(value):
    raw = str(value or "").strip()
    if not raw:
        return False
    parsed = urlparse(raw)
    return parsed.scheme.lower() == "https" and bool(parsed.netloc)


class _InstagramJsonTransport:
    """Adapts LiveHttpTransport.request() to MetaInstagramAdapter.transport.request()."""

    def __init__(self, live_transport):
        self.live_transport = live_transport

    def request(self, method, url, headers, json_body):
        req_headers = {
            **dict(headers or {}),
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }
        body_bytes = json.dumps(json_body or {}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            outcome = self.live_transport.request(str(method).upper(), str(url), headers=req_headers, body=body_bytes)
        except ValueError as exc:
            if str(exc) == "AMBIGUOUS_NETWORK":
                return {"status_code": 504, "json": {"error": {"message": "AMBIGUOUS_NETWORK"}}}
            raise
        raw = outcome.get("body") or b""
        try:
            parsed = json.loads(raw.decode("utf-8")) if isinstance(raw, (bytes, bytearray)) and raw else {}
        except Exception:
            parsed = {}
        return {
            "status_code": int(outcome.get("status_code", 0) or 0),
            "json": parsed if isinstance(parsed, dict) else {},
            "headers": dict(outcome.get("headers") or {}),
        }


class CampaignInstagramBridge:
    def __init__(self, base_store, ops_store, approval_service, *, transport=None, environ=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.approvals = approval_service
        self.environ = os.environ if environ is None else environ
        self._transport = transport

    def account_id(self):
        return str(
            self.environ.get("MARKETING_INSTAGRAM_ACCOUNT_ID")
            or self.environ.get("PH22_INSTAGRAM_ACCOUNT_ID")
            or ""
        ).strip()

    def credential_ref(self):
        return str(
            self.environ.get("MARKETING_INSTAGRAM_CREDENTIAL_REF")
            or DEFAULT_IG_CREDENTIAL_REF
        ).strip()

    def credential_metadata(self):
        expires_at = str(
            self.environ.get("MARKETING_INSTAGRAM_TOKEN_EXPIRES_AT")
            or "2099-12-31T23:59:59+00:00"
        ).strip()
        return {
            "channel": "INSTAGRAM",
            "credential_type": "IG_USER_TOKEN_REF",
            "scopes": ["instagram_content_publish"],
            "expires_at": expires_at,
            "rotation_status": "ACTIVE",
            "label": "account-publisher-primary",
        }

    def _transport_instance(self):
        if self._transport is None:
            from facebook_graph_transport import facebook_urllib_sender
            from live_http_transport import LiveHttpTransport

            self._transport = _InstagramJsonTransport(LiveHttpTransport(sender=facebook_urllib_sender))
        return self._transport

    def _resolve_secret(self):
        from credential_resolver import CredentialResolver
        from runtime_secret_provider import EnvSecretProvider

        resolver = CredentialResolver(secret_provider=EnvSecretProvider(self.environ))
        resolved = resolver.resolve("INSTAGRAM", self.credential_ref(), self.credential_metadata())
        return str((resolved or {}).get("secret") or "").strip()

    def resolve_media_url(self, campaign_id, *, override_media_url=None):
        if override_media_url is not None and str(override_media_url).strip():
            candidate = str(override_media_url).strip()
            if not _is_https_url(candidate):
                raise ValueError("INSTAGRAM_MEDIA_URL_INVALID")
            return candidate
        # Reuse existing campaign assets if an HTTPS URL is already registered.
        try:
            workflows = self.base_store.list_content_workflows(campaign_id=campaign_id, limit=50)
            for wf in workflows:
                cid = wf.get("content_id")
                if not cid:
                    continue
                with self.base_store._connect() as conn:
                    rows = conn.execute(
                        "SELECT uri, storage_url FROM marketing_assets WHERE content_id=? ORDER BY created_at DESC",
                        (str(cid),),
                    ).fetchall()
                for row in rows:
                    r = dict(row)
                    for key in ("storage_url", "uri"):
                        if _is_https_url(r.get(key)):
                            return str(r[key]).strip()
        except Exception:
            pass
        default_url = str(self.environ.get("MARKETING_INSTAGRAM_DEFAULT_MEDIA_URL") or "").strip()
        if _is_https_url(default_url):
            return default_url
        raise ValueError("INSTAGRAM_MEDIA_URL_REQUIRED")

    def receipts(self, campaign_id):
        events = [
            e for e in self.ops_store.list_audit_events(campaign_id)
            if e["event_type"] in {EVENT_IG_REQUESTED, EVENT_IG_PUBLISHED, EVENT_IG_FAILED}
        ]
        published = [e for e in events if e["event_type"] == EVENT_IG_PUBLISHED]
        requested = [e for e in events if e["event_type"] == EVENT_IG_REQUESTED]
        resolved = {
            e["payload"].get("attempt_id")
            for e in events
            if e["event_type"] in {EVENT_IG_PUBLISHED, EVENT_IG_FAILED}
        }
        unresolved = [e for e in requested if e["payload"].get("attempt_id") not in resolved]
        ambiguous = [
            e for e in events
            if e["event_type"] == EVENT_IG_FAILED
            and (
                e["payload"].get("retryable") is True
                or e["payload"].get("failure_class") == "AMBIGUOUS_NETWORK"
            )
        ]
        return {
            "published": published[-1]["payload"] if published else None,
            "unresolved": len(unresolved),
            "ambiguous": len(ambiguous),
            "attempts": len(requested),
            "events": events,
        }

    def instagram_summary(self, campaign_id, *, campaign=None):
        r = self.receipts(campaign_id)
        events = r["events"]
        published = r["published"]
        pub_event = next((e for e in reversed(events) if e["event_type"] == EVENT_IG_PUBLISHED), None)
        latest_failed = next((e for e in reversed(events) if e["event_type"] == EVENT_IG_FAILED), None)
        if published:
            state = "PUBLISHED"
        elif r["unresolved"] or r["ambiguous"]:
            state = "OUTCOME_UNKNOWN"
        elif latest_failed:
            state = "FAILED"
        else:
            state = "NOT_PUBLISHED"
        history = [
            {
                "audit_event_id": e.get("audit_event_id"),
                "event_type": e.get("event_type"),
                "actor_id": e.get("actor_id"),
                "created_at": e.get("created_at"),
                "attempt_id": (e.get("payload") or {}).get("attempt_id"),
                "creation_reference": (e.get("payload") or {}).get("creation_reference"),
                "provider_reference": (e.get("payload") or {}).get("provider_reference"),
                "safe_error_code": (e.get("payload") or {}).get("safe_error_code"),
            }
            for e in events
        ]
        return {
            "campaign_id": str(campaign_id),
            "campaign_title": str((campaign or {}).get("title") or (campaign or {}).get("name") or ""),
            "state": state,
            "provider_reference": (published or {}).get("provider_reference"),
            "creation_reference": (published or {}).get("creation_reference"),
            "account_id": (published or {}).get("account_id") or self.account_id() or None,
            "media_url": (published or {}).get("media_url"),
            "caption": (published or {}).get("caption"),
            "published_at": (published or {}).get("published_at") or (pub_event or {}).get("created_at"),
            "attempts": r["attempts"],
            "unresolved": r["unresolved"],
            "ambiguous": r["ambiguous"],
            "last_error": ((latest_failed or {}).get("payload") or {}).get("safe_error_code") if latest_failed and not published else None,
            "published": published,
            "history": history,
        }

    def list_posts(self, *, limit=100, include_empty=False):
        campaigns = self.base_store.list_campaigns(limit=limit)
        items = []
        for c in campaigns:
            cid = str(c.get("campaign_id") or "")
            if not cid:
                continue
            summary = self.instagram_summary(cid, campaign=c)
            if include_empty or summary["attempts"] > 0 or summary["published"] is not None:
                op = self.ops_store.get_campaign_operation(cid)
                summary["operation_status"] = (op or {}).get("status")
                items.append(summary)
        return items

    def evaluate(self, campaign_id):
        campaign = self.base_store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        op = self.ops_store.get_campaign_operation(campaign_id)
        if not op or op.get("status") not in {"WAITING_FINAL_APPROVAL", "PUBLISHING"}:
            raise ValueError("INSTAGRAM_PUBLISH_CAMPAIGN_NOT_READY")
        if not self.approvals.has_current_approval(campaign_id, ApprovalType.FINAL_PUBLISH_APPROVAL):
            raise ValueError("INSTAGRAM_PUBLISH_CEO_APPROVAL_REQUIRED")
        tasks = self.base_store.list_campaign_tasks(campaign_id)
        writers = [t for t in tasks if _agent(t) == "04"]
        reviewers = [t for t in tasks if _agent(t) == "09"]
        if not writers or writers[-1].get("status") != "DONE" or not str(_structured(writers[-1]).get("response") or "").strip():
            raise ValueError("INSTAGRAM_PUBLISH_AGENT04_OUTPUT_REQUIRED")
        if not reviewers or reviewers[-1].get("status") != "DONE" or str(_structured(reviewers[-1]).get("decision", "")).upper() != "PASS":
            raise ValueError("INSTAGRAM_PUBLISH_QA_PASS_REQUIRED")
        receipts = self.receipts(campaign_id)
        if receipts["published"]:
            raise ValueError("INSTAGRAM_ALREADY_PUBLISHED")
        if receipts["unresolved"] or receipts["ambiguous"]:
            raise ValueError("INSTAGRAM_PUBLISH_OUTCOME_UNKNOWN")
        if not (_truthy(self.environ.get("GLOBAL_LIVE_PUBLISHING_ENABLED")) and _truthy(self.environ.get("INSTAGRAM_LIVE_ENABLED"))):
            raise ValueError("INSTAGRAM_PUBLISH_LIVE_DISABLED")
        if not self.account_id():
            raise ValueError("INSTAGRAM_ACCOUNT_ID_REQUIRED")
        return writers[-1], reviewers[-1], campaign

    def publish_post(self, campaign_id, *, media_url=None, caption=None, actor_id="CEO"):
        article_task, qa_task, campaign = self.evaluate(campaign_id)
        resolved_media_url = self.resolve_media_url(campaign_id, override_media_url=media_url)
        ig_caption = _build_instagram_caption(campaign, article_task, override_caption=caption)
        ig_account_id = self.account_id()
        asset_id = f"ig-asset-{campaign_id}"
        content_hash = hashlib.sha256(f"{resolved_media_url}:{ig_caption}".encode("utf-8")).hexdigest()
        attempt_id = f"IGP-{campaign_id}-{content_hash[:12]}-{self.receipts(campaign_id)['attempts'] + 1}"

        adapter = MetaInstagramAdapter(
            self._transport_instance(),
            {
                "api_base": str(self.environ.get("MARKETING_FACEBOOK_GRAPH_BASE_URL") or "https://graph.facebook.com").strip(),
                "api_version": str(self.environ.get("MARKETING_FACEBOOK_GRAPH_API_VERSION") or "v21.0").strip(),
                "asset_registry": {asset_id: {"provider_asset_id": ig_account_id}},
            },
        )
        prepared = adapter.prepare_delivery({
            "provider": "META",
            "channel": "INSTAGRAM",
            "mode": "CANARY",
            "operation": "PUBLISH",
            "credential_ref": self.credential_ref(),
            "asset_id": asset_id,
            "content": {"media_url": resolved_media_url, "caption": ig_caption},
        })

        base = {
            "attempt_id": attempt_id,
            "content_hash": content_hash,
            "agent04_task_id": article_task.get("task_id"),
            "agent09_task_id": qa_task.get("task_id"),
            "delivery_mode": "PUBLISH",
            "provider": "INSTAGRAM",
            "account_id": ig_account_id,
            "media_url": resolved_media_url,
            "external_public_delivery": "YES",
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_IG_REQUESTED, "CEO", actor_id, base)
        if self.receipts(campaign_id)["unresolved"] > 1:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", "INSTAGRAM_PUBLISH_CONCURRENT_ATTEMPT", False)

        try:
            secret = self._resolve_secret()
        except ValueError as exc:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", str(exc) or "CREDENTIAL_RESOLUTION_FAILED", False)

        result = adapter.execute_delivery(prepared, secret)
        if result.get("status") != "SUCCEEDED":
            err_code = str(result.get("error_code") or "INSTAGRAM_DELIVERY_FAILED")
            retryable = bool(result.get("retryable"))
            failure_class = "AMBIGUOUS_NETWORK" if retryable else err_code
            return self._fail(campaign_id, actor_id, base, failure_class, err_code, retryable)

        receipt = {
            **base,
            "creation_reference": str(result.get("creation_reference") or ""),
            "provider_reference": str(result.get("provider_reference") or ""),
            "caption": ig_caption,
            "published_at": utc_now(),
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_IG_PUBLISHED, "CEO", actor_id, receipt)
        self.ops_store.update_campaign_operation_status(campaign_id, "PUBLISHING")
        return {"ok": True, "receipt": receipt}

    def _fail(self, campaign_id, actor_id, base, failure_class, code, retryable):
        payload = {**base, "failure_class": failure_class, "safe_error_code": code, "retryable": bool(retryable)}
        self.ops_store.append_audit_event(campaign_id, EVENT_IG_FAILED, "CEO", actor_id, payload)
        return {"ok": False, "error": code, "receipt": payload}
