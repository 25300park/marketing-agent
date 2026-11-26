# -*- coding: utf-8 -*-
"""Phase 6A: Campaign -> Facebook Page publishing bridge.

Reuses FacebookRealPublisherAdapter, FacebookGraphTransport, FacebookLiveHttpClient,
CredentialResolver, CampaignOperationsStore audit receipts, and CampaignApprovalService.
No DB schema changes.
"""
from __future__ import annotations

import hashlib
import os
import re

from campaign_wordpress_draft_bridge import (
    CampaignWordPressDraftBridge,
    _agent,
    _structured,
    _truthy,
    split_title,
)
from src.foundations.campaign_contracts import ApprovalType
from src.foundations.publishing_contracts import EXECUTION_MODE_LIVE, sha256_json

EVENT_FB_REQUESTED = "FACEBOOK_PUBLISH_REQUESTED"
EVENT_FB_PUBLISHED = "FACEBOOK_PUBLISHED"
EVENT_FB_FAILED = "FACEBOOK_PUBLISH_FAILED"
DEFAULT_FB_CREDENTIAL_REF = "credential-ref://facebook/page-publisher-primary"
_DEFINITE_FB_FAILURE_CLASSES = {"PRECONDITION", "AUTHORIZATION_INVALID", "RATE_LIMIT", "PROVIDER_ERROR"}


def _build_facebook_message(campaign, article_task, *, wp_link="", override_message=None):
    if override_message is not None and str(override_message).strip():
        return str(override_message).strip()[:2000]
    article = str(_structured(article_task).get("response") or "")
    title, body = split_title(article, campaign.get("title"))
    plain = re.sub(r"^#{1,6}\s+", "", body, flags=re.MULTILINE)
    plain = re.sub(r"\*\*(.+?)\*\*", r"\1", plain).strip()
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", plain) if p.strip()]
    excerpt = paragraphs[0][:400] if paragraphs else ""
    parts = [p for p in [title, excerpt, wp_link] if p]
    return "\n\n".join(parts).strip()[:2000]


class CampaignFacebookBridge:
    def __init__(self, base_store, ops_store, approval_service, *, adapter=None, environ=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.approvals = approval_service
        self.environ = os.environ if environ is None else environ
        self._adapter = adapter

    def page_id(self):
        return str(
            self.environ.get("MARKETING_FACEBOOK_PAGE_ID")
            or self.environ.get("PH22_FACEBOOK_PAGE_ID")
            or ""
        ).strip()

    def credential_ref(self):
        return str(
            self.environ.get("MARKETING_FACEBOOK_CREDENTIAL_REF")
            or DEFAULT_FB_CREDENTIAL_REF
        ).strip()

    def credential_metadata(self):
        expires_at = str(
            self.environ.get("MARKETING_FACEBOOK_TOKEN_EXPIRES_AT")
            or "2099-12-31T23:59:59+00:00"
        ).strip()
        return {
            "channel": "FACEBOOK",
            "credential_type": "PAGE_ACCESS_TOKEN_REF",
            "scopes": ["pages_manage_posts"],
            "expires_at": expires_at,
            "rotation_status": "ACTIVE",
            "label": "page-publisher-primary",
        }

    def adapter(self):
        if self._adapter is None:
            from credential_resolver import CredentialResolver
            from facebook_graph_transport import (
                FacebookGraphTransport,
                FacebookLiveHttpClient,
                facebook_urllib_sender,
            )
            from facebook_real_publisher_adapter import FacebookRealPublisherAdapter
            from live_http_transport import LiveHttpTransport
            from runtime_secret_provider import EnvSecretProvider

            live_transport = LiveHttpTransport(sender=facebook_urllib_sender)
            graph_transport = FacebookGraphTransport(
                http_client=FacebookLiveHttpClient(live_transport),
                graph_base_url=str(self.environ.get("MARKETING_FACEBOOK_GRAPH_BASE_URL") or "https://graph.facebook.com").strip(),
                graph_api_version=str(self.environ.get("MARKETING_FACEBOOK_GRAPH_API_VERSION") or "v21.0").strip(),
            )
            self._adapter = FacebookRealPublisherAdapter(
                transport=graph_transport,
                credential_resolver=CredentialResolver(secret_provider=EnvSecretProvider(self.environ)),
            )
        return self._adapter

    def receipts(self, campaign_id):
        events = [
            e for e in self.ops_store.list_audit_events(campaign_id)
            if e["event_type"] in {EVENT_FB_REQUESTED, EVENT_FB_PUBLISHED, EVENT_FB_FAILED}
        ]
        published = [e for e in events if e["event_type"] == EVENT_FB_PUBLISHED]
        requested = [e for e in events if e["event_type"] == EVENT_FB_REQUESTED]
        resolved = {
            e["payload"].get("attempt_id")
            for e in events
            if e["event_type"] in {EVENT_FB_PUBLISHED, EVENT_FB_FAILED}
        }
        unresolved = [e for e in requested if e["payload"].get("attempt_id") not in resolved]
        ambiguous = [
            e for e in events
            if e["event_type"] == EVENT_FB_FAILED
            and (
                e["payload"].get("safe_error_code") == "TIMEOUT"
                or e["payload"].get("failure_class") not in _DEFINITE_FB_FAILURE_CLASSES
            )
        ]
        return {
            "published": published[-1]["payload"] if published else None,
            "unresolved": len(unresolved),
            "ambiguous": len(ambiguous),
            "attempts": len(requested),
            "events": events,
        }

    def facebook_summary(self, campaign_id, *, campaign=None):
        r = self.receipts(campaign_id)
        events = r["events"]
        published = r["published"]
        pub_event = next((e for e in reversed(events) if e["event_type"] == EVENT_FB_PUBLISHED), None)
        latest_failed = next((e for e in reversed(events) if e["event_type"] == EVENT_FB_FAILED), None)
        if published:
            state = "PUBLISHED"
        elif r["unresolved"] or r["ambiguous"]:
            state = "OUTCOME_UNKNOWN"
        elif latest_failed:
            state = "FAILED"
        else:
            state = "NOT_PUBLISHED"
        post_id = str((published or {}).get("post_id") or "").strip()
        history = [
            {
                "audit_event_id": e.get("audit_event_id"),
                "event_type": e.get("event_type"),
                "actor_id": e.get("actor_id"),
                "created_at": e.get("created_at"),
                "attempt_id": (e.get("payload") or {}).get("attempt_id"),
                "post_id": (e.get("payload") or {}).get("post_id"),
                "safe_error_code": (e.get("payload") or {}).get("safe_error_code"),
            }
            for e in events
        ]
        return {
            "campaign_id": str(campaign_id),
            "campaign_title": str((campaign or {}).get("title") or (campaign or {}).get("name") or ""),
            "state": state,
            "post_id": post_id or None,
            "provider_reference": (published or {}).get("provider_reference"),
            "page_id": (published or {}).get("page_id") or self.page_id() or None,
            "link": (published or {}).get("link") or (f"https://www.facebook.com/{post_id}" if post_id else None),
            "message": (published or {}).get("message"),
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
            summary = self.facebook_summary(cid, campaign=c)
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
            raise ValueError("FACEBOOK_PUBLISH_CAMPAIGN_NOT_READY")
        if not self.approvals.has_current_approval(campaign_id, ApprovalType.FINAL_PUBLISH_APPROVAL):
            raise ValueError("FACEBOOK_PUBLISH_CEO_APPROVAL_REQUIRED")
        tasks = self.base_store.list_campaign_tasks(campaign_id)
        writers = [t for t in tasks if _agent(t) == "04"]
        reviewers = [t for t in tasks if _agent(t) == "09"]
        if not writers or writers[-1].get("status") != "DONE" or not str(_structured(writers[-1]).get("response") or "").strip():
            raise ValueError("FACEBOOK_PUBLISH_AGENT04_OUTPUT_REQUIRED")
        if not reviewers or reviewers[-1].get("status") != "DONE" or str(_structured(reviewers[-1]).get("decision", "")).upper() != "PASS":
            raise ValueError("FACEBOOK_PUBLISH_QA_PASS_REQUIRED")
        receipts = self.receipts(campaign_id)
        if receipts["published"]:
            raise ValueError("FACEBOOK_ALREADY_PUBLISHED")
        if receipts["unresolved"] or receipts["ambiguous"]:
            raise ValueError("FACEBOOK_PUBLISH_OUTCOME_UNKNOWN")
        if not (_truthy(self.environ.get("GLOBAL_LIVE_PUBLISHING_ENABLED")) and _truthy(self.environ.get("FACEBOOK_LIVE_ENABLED"))):
            raise ValueError("FACEBOOK_PUBLISH_LIVE_DISABLED")
        if not self.page_id():
            raise ValueError("FACEBOOK_PAGE_ID_REQUIRED")
        return writers[-1], reviewers[-1], campaign

    def publish_page_post(self, campaign_id, *, message=None, actor_id="CEO"):
        article_task, qa_task, campaign = self.evaluate(campaign_id)
        page_id = self.page_id()
        wp_pub = CampaignWordPressDraftBridge(self.base_store, self.ops_store, self.approvals, environ=self.environ).publish_summary(campaign_id)
        wp_link = str(wp_pub.get("link") or "") if wp_pub.get("state") == "PUBLISHED" else ""
        fb_message = _build_facebook_message(campaign, article_task, wp_link=wp_link, override_message=message)
        if not fb_message:
            raise ValueError("FACEBOOK_MESSAGE_REQUIRED")

        preview_payload = {
            "adapter": "META_FACEBOOK",
            "target_ref": page_id,
            "method": "POST",
            "resource": "/{page-id}/feed",
            "body": {"message": fb_message, "published": False},
            "asset_ids": [],
            "execute": False,
        }
        preview_hash = sha256_json(preview_payload)
        attempt_n = self.receipts(campaign_id)["attempts"] + 1
        attempt_id = f"FBP-{campaign_id}-{preview_hash[:12]}-{attempt_n}"
        content_hash = hashlib.sha256(fb_message.encode("utf-8")).hexdigest()
        request = {
            "request_id": attempt_id,
            "execution_mode": EXECUTION_MODE_LIVE,
            "channel": "FACEBOOK",
            "job_id": f"P6A-JOB-{campaign_id}",
            "campaign_id": campaign_id,
            "content_id": f"P6A-CONTENT-{campaign_id}",
            "content_version": 1,
            "content_hash": content_hash,
            "approval_id": f"P6A-FINAL-{campaign_id}",
            "target_ref": page_id,
            "preview_payload": preview_payload,
            "preview_payload_hash": preview_hash,
            "idempotency_key": hashlib.sha256(f"{campaign_id}:FACEBOOK:{page_id}:{preview_hash}".encode()).hexdigest(),
            "publisher_agent_id": "10",
            "metadata": {},
            "credential_context": {},
            "credential_ref": self.credential_ref(),
        }
        base = {
            "attempt_id": attempt_id,
            "content_hash": content_hash,
            "agent04_task_id": article_task.get("task_id"),
            "agent09_task_id": qa_task.get("task_id"),
            "delivery_mode": "PUBLISH",
            "provider": "FACEBOOK",
            "page_id": page_id,
            "external_public_delivery": "YES",
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_FB_REQUESTED, "CEO", actor_id, base)
        if self.receipts(campaign_id)["unresolved"] > 1:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", "FACEBOOK_PUBLISH_CONCURRENT_ATTEMPT")

        adapter = self.adapter()
        try:
            result = adapter.execute_live(
                request,
                credential_ref=self.credential_ref(),
                credential_metadata=self.credential_metadata(),
            )
        except ValueError as exc:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", str(exc) or "FACEBOOK_PRECONDITION_FAILED")

        if result.get("status") != "SUCCESS":
            err_code = str(result.get("error_code") or "PROVIDER_ERROR")
            if err_code == "RATE_LIMIT":
                failure_class = "RATE_LIMIT"
            elif err_code == "TIMEOUT" or result.get("retryable"):
                failure_class = "AMBIGUOUS_NETWORK"
            else:
                failure_class = err_code
            return self._fail(campaign_id, actor_id, base, failure_class, err_code)

        provider_ref = str(result.get("provider_reference") or "")
        post_id = provider_ref.removeprefix("facebook://").strip()
        receipt = {
            **base,
            "post_id": post_id,
            "provider_reference": provider_ref,
            "link": f"https://www.facebook.com/{post_id}" if post_id else "",
            "message": fb_message,
            "published_at": str(result.get("executed_at") or ""),
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_FB_PUBLISHED, "CEO", actor_id, receipt)
        self.ops_store.update_campaign_operation_status(campaign_id, "PUBLISHING")
        return {"ok": True, "receipt": receipt}

    def _fail(self, campaign_id, actor_id, base, failure_class, code):
        payload = {**base, "failure_class": failure_class, "safe_error_code": code}
        self.ops_store.append_audit_event(campaign_id, EVENT_FB_FAILED, "CEO", actor_id, payload)
        return {"ok": False, "error": code, "receipt": payload}
