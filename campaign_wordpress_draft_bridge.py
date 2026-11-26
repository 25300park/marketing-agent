# -*- coding: utf-8 -*-
"""MVP-4A: Phase 4-A campaign -> WordPress.com DRAFT bridge.

Creates at most ONE WordPress.com draft per campaign from the Agent 04 article that Agent 09 passed and the
CEO finally approved. Reuses WordPressComRealAdapter only for endpoint, OAuth header, credential resolution
and HTTP failure normalization; never calls its execute_live (which may send status=publish).
The outgoing status is always "draft", whatever the provider activation_state is.
Receipts are campaign audit events (no schema change); any CREATED receipt or unresolved attempt blocks
a second draft.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
from urllib.parse import urlparse

from src.foundations.campaign_contracts import ApprovalType

DRAFT_STATUS = "draft"
PUBLISH_STATUS = "publish"
EVENT_REQUESTED = "WORDPRESS_DRAFT_REQUESTED"
EVENT_CREATED = "WORDPRESS_DRAFT_CREATED"
EVENT_FAILED = "WORDPRESS_DRAFT_FAILED"
EVENT_PUBLISH_REQUESTED = "WORDPRESS_PUBLISH_REQUESTED"
EVENT_PUBLISHED = "WORDPRESS_PUBLISHED"
EVENT_PUBLISH_FAILED = "WORDPRESS_PUBLISH_FAILED"
WORDPRESS_CREDENTIAL_REF = "credential-ref://wordpress/production-main"
WORDPRESS_CREDENTIAL_METADATA = {
    "channel": "WORDPRESS",
    "credential_type": "OAUTH_ACCESS_TOKEN_REF",
    "scopes": ["posts:write"],
    "rotation_status": "ACTIVE",
    "label": "production-main",
}
# A failed attempt may have created a post anyway (timeout / provider 5xx): treat as unresolved, never retry.
_DEFINITE_FAILURE_CLASSES = {"AUTH_FAILURE", "PROVIDER_REJECTED", "RATE_LIMITED", "PRECONDITION"}


def _truthy(value):
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _agent(task):
    return str(task.get("assigned_agent_id", "")).zfill(2)


def _structured(task):
    out = task.get("output") or {}
    result = out.get("structured_result") if isinstance(out, dict) else None
    return result if isinstance(result, dict) else {}


def _inline(text):
    text = html.escape(text, quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def markdown_to_html(markdown):
    """Minimal Markdown -> HTML for the article body (headings, lists, bold, paragraphs). Input is escaped."""
    blocks, para, items, list_tag = [], [], [], None

    def flush():
        nonlocal para, items, list_tag
        if para:
            blocks.append("<p>" + " ".join(_inline(x) for x in para) + "</p>")
        if items:
            blocks.append(f"<{list_tag}>" + "".join(f"<li>{_inline(x)}</li>" for x in items) + f"</{list_tag}>")
        para, items, list_tag = [], [], None

    for raw in str(markdown or "").splitlines():
        line = raw.strip()
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        bullet = re.match(r"^[-*]\s+(.*)$", line)
        number = re.match(r"^\d+[.)]\s+(.*)$", line)
        if not line:
            flush()
        elif heading:
            flush()
            level = max(len(heading.group(1)), 2)          # the post title is the only H1
            blocks.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
        elif bullet or number:
            tag = "ul" if bullet else "ol"
            if para or (list_tag and list_tag != tag):
                flush()
            list_tag = tag
            items.append((bullet or number).group(1))
        else:
            if items:
                flush()
            para.append(line)
    flush()
    return "\n".join(blocks)


def split_title(article, fallback_title):
    """First Markdown H1 becomes the post title and is removed from the body; otherwise the campaign title."""
    lines = str(article or "").strip().splitlines()
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        match = re.match(r"^#\s+(.+)$", line.strip())
        if match:
            return match.group(1).strip(), "\n".join(lines[index + 1:]).strip()
        break
    return str(fallback_title or "").strip(), "\n".join(lines).strip()


class CampaignWordPressDraftBridge:
    def __init__(self, base_store, ops_store, approval_service, *, adapter=None, environ=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.approvals = approval_service
        self.environ = os.environ if environ is None else environ
        self._adapter = adapter

    # ---- adapter (lazy: default wiring only when a real draft is attempted) -------------------------
    def adapter(self):
        if self._adapter is None:
            from credential_resolver import CredentialResolver
            from live_http_transport import LiveHttpTransport
            from runtime_secret_provider import EnvSecretProvider
            from wordpress_com_real_adapter import WordPressComRealAdapter
            from wordpress_real_adapter import wordpress_urllib_sender
            self._adapter = WordPressComRealAdapter(
                credential_resolver=CredentialResolver(secret_provider=EnvSecretProvider(self.environ)),
                transport=LiveHttpTransport(sender=wordpress_urllib_sender),
                site_id=str(self.environ.get("PH22_WORDPRESS_SITE_ID", "") or "").strip(),
            )
        return self._adapter

    # ---- receipts ------------------------------------------------------------------------------------
    def _receipts_for(self, campaign_id, *, requested_event, success_event, failed_event, success_key):
        events = [e for e in self.ops_store.list_audit_events(campaign_id)
                  if e["event_type"] in {requested_event, success_event, failed_event}]
        succeeded = [e for e in events if e["event_type"] == success_event]
        requested = [e for e in events if e["event_type"] == requested_event]
        resolved = {e["payload"].get("attempt_id") for e in events if e["event_type"] in {success_event, failed_event}}
        unresolved = [e for e in requested if e["payload"].get("attempt_id") not in resolved]
        ambiguous = [e for e in events if e["event_type"] == failed_event
                     and e["payload"].get("failure_class") not in _DEFINITE_FAILURE_CLASSES]
        return {success_key: succeeded[-1]["payload"] if succeeded else None, "unresolved": len(unresolved),
                "ambiguous": len(ambiguous), "attempts": len(requested), "events": events}

    def receipts(self, campaign_id):
        return self._receipts_for(
            campaign_id,
            requested_event=EVENT_REQUESTED,
            success_event=EVENT_CREATED,
            failed_event=EVENT_FAILED,
            success_key="created",
        )

    def publish_receipts(self, campaign_id):
        return self._receipts_for(
            campaign_id,
            requested_event=EVENT_PUBLISH_REQUESTED,
            success_event=EVENT_PUBLISHED,
            failed_event=EVENT_PUBLISH_FAILED,
            success_key="published",
        )

    @staticmethod
    def _admin_urls(site_id, post_id="", link=""):
        sid = str(site_id or "").strip()
        pid = str(post_id or "").strip()
        raw_link = str(link or "").strip()
        admin_url = ""
        if sid and pid:
            admin_url = f"https://wordpress.com/post/{sid}/{pid}"
        elif sid:
            admin_url = f"https://wordpress.com/posts/{sid}"
        wp_admin_url = ""
        if raw_link:
            parsed = urlparse(raw_link)
            if parsed.scheme in {"http", "https"} and parsed.netloc:
                base = f"{parsed.scheme}://{parsed.netloc}"
                wp_admin_url = (
                    f"{base}/wp-admin/post.php?post={pid}&action=edit"
                    if pid
                    else f"{base}/wp-admin/edit.php"
                )
        return admin_url, wp_admin_url

    def draft_summary(self, campaign_id, *, campaign=None):
        """Read-only Phase 4B summary built purely from existing campaign audit receipts."""
        r = self.receipts(campaign_id)
        events = r["events"]
        created = r["created"]
        created_event = next((e for e in reversed(events) if e["event_type"] == EVENT_CREATED), None)
        latest_failed = next((e for e in reversed(events) if e["event_type"] == EVENT_FAILED), None)
        if created:
            state = "CREATED"
        elif r["unresolved"] or r["ambiguous"]:
            state = "OUTCOME_UNKNOWN"
        elif latest_failed:
            state = "FAILED"
        else:
            state = "NOT_CREATED"
        last_payload = (events[-1].get("payload") or {}) if events else {}
        site_id = str((created or {}).get("site_id") or last_payload.get("site_id") or self.environ.get("PH22_WORDPRESS_SITE_ID", "") or "").strip()
        post_id = str((created or {}).get("post_id") or "").strip()
        wp_status = str((created or {}).get("wordpress_status") or (DRAFT_STATUS if created else "")).strip()
        title = str((created or {}).get("title_returned") or (created or {}).get("title") or (campaign or {}).get("title") or "").strip()
        link = str((created or {}).get("link") or "").strip()
        admin_url, wp_admin_url = self._admin_urls(site_id, post_id, link)
        history = [
            {
                "audit_event_id": e.get("audit_event_id"),
                "event_type": e.get("event_type"),
                "actor_id": e.get("actor_id"),
                "created_at": e.get("created_at"),
                "attempt_id": (e.get("payload") or {}).get("attempt_id"),
                "post_id": (e.get("payload") or {}).get("post_id"),
                "wordpress_status": (e.get("payload") or {}).get("wordpress_status"),
                "safe_error_code": (e.get("payload") or {}).get("safe_error_code"),
                "failure_class": (e.get("payload") or {}).get("failure_class"),
                "http_status": (e.get("payload") or {}).get("http_status"),
            }
            for e in events
        ]
        return {
            "campaign_id": str(campaign_id),
            "campaign_title": str((campaign or {}).get("title") or (campaign or {}).get("name") or ""),
            "state": state,
            "post_id": post_id or None,
            "wordpress_status": wp_status or None,
            "title": title or None,
            "link": link or None,
            "site_id": site_id or None,
            "admin_url": admin_url or None,
            "wp_admin_url": wp_admin_url or None,
            "created_at": (created_event or {}).get("created_at"),
            "attempts": r["attempts"],
            "unresolved": r["unresolved"],
            "ambiguous": r["ambiguous"],
            "last_error": ((latest_failed or {}).get("payload") or {}).get("safe_error_code") if latest_failed and not created else None,
            "created": created,
            "history": history,
            "publish": self.publish_summary(campaign_id),
        }

    def publish_summary(self, campaign_id):
        """Read-only Phase 5 publish status built from campaign audit receipts."""
        r = self.publish_receipts(campaign_id)
        events = r["events"]
        published = r["published"]
        pub_event = next((e for e in reversed(events) if e["event_type"] == EVENT_PUBLISHED), None)
        latest_failed = next((e for e in reversed(events) if e["event_type"] == EVENT_PUBLISH_FAILED), None)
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
                "post_id": (e.get("payload") or {}).get("post_id"),
                "wordpress_status": (e.get("payload") or {}).get("wordpress_status"),
                "safe_error_code": (e.get("payload") or {}).get("safe_error_code"),
                "failure_class": (e.get("payload") or {}).get("failure_class"),
                "http_status": (e.get("payload") or {}).get("http_status"),
            }
            for e in events
        ]
        return {
            "campaign_id": str(campaign_id),
            "state": state,
            "post_id": str((published or {}).get("post_id") or "") or None,
            "wordpress_status": str((published or {}).get("wordpress_status") or (PUBLISH_STATUS if published else "")) or None,
            "link": str((published or {}).get("link") or "") or None,
            "published_at": str((published or {}).get("published_at") or (pub_event or {}).get("created_at") or "") or None,
            "attempts": r["attempts"],
            "unresolved": r["unresolved"],
            "ambiguous": r["ambiguous"],
            "last_error": ((latest_failed or {}).get("payload") or {}).get("safe_error_code") if latest_failed and not published else None,
            "published": published,
            "history": history,
        }

    def list_drafts(self, *, limit=100, include_empty=False):
        """List per-campaign WordPress draft summaries from existing campaigns & receipts."""
        campaigns = self.base_store.list_campaigns(limit=limit)
        items = []
        for c in campaigns:
            cid = str(c.get("campaign_id") or "")
            if not cid:
                continue
            summary = self.draft_summary(cid, campaign=c)
            if include_empty or summary["attempts"] > 0 or summary["created"] is not None:
                op = self.ops_store.get_campaign_operation(cid)
                summary["operation_status"] = (op or {}).get("status")
                items.append(summary)
        return items

    # ---- gate ----------------------------------------------------------------------------------------
    def _evaluate_campaign_gate(self, campaign_id, *, prefix, allowed_op_statuses):
        campaign = self.base_store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        op = self.ops_store.get_campaign_operation(campaign_id)
        if not op or op.get("status") not in allowed_op_statuses:
            raise ValueError(f"{prefix}_CAMPAIGN_NOT_READY")
        if not self.approvals.has_current_approval(campaign_id, ApprovalType.FINAL_PUBLISH_APPROVAL):
            raise ValueError(f"{prefix}_CEO_APPROVAL_REQUIRED")
        tasks = self.base_store.list_campaign_tasks(campaign_id)
        writers = [t for t in tasks if _agent(t) == "04"]
        reviewers = [t for t in tasks if _agent(t) == "09"]
        if not writers or writers[-1].get("status") != "DONE" or not str(_structured(writers[-1]).get("response") or "").strip():
            raise ValueError(f"{prefix}_AGENT04_OUTPUT_REQUIRED")
        if not reviewers or reviewers[-1].get("status") != "DONE" or str(_structured(reviewers[-1]).get("decision", "")).upper() != "PASS":
            raise ValueError(f"{prefix}_QA_PASS_REQUIRED")
        if not (_truthy(self.environ.get("GLOBAL_LIVE_PUBLISHING_ENABLED")) and _truthy(self.environ.get("WORDPRESS_LIVE_ENABLED"))):
            raise ValueError(f"{prefix}_LIVE_DISABLED")
        return writers[-1], reviewers[-1], campaign

    def evaluate(self, campaign_id):
        """Read-only draft gate. Returns (article_task, qa_task, campaign) or raises ValueError(code)."""
        article_task, qa_task, campaign = self._evaluate_campaign_gate(
            campaign_id, prefix="WORDPRESS_DRAFT", allowed_op_statuses={"WAITING_FINAL_APPROVAL"},
        )
        receipts = self.receipts(campaign_id)
        if receipts["created"]:
            raise ValueError("WORDPRESS_DRAFT_ALREADY_EXISTS")
        if receipts["unresolved"] or receipts["ambiguous"]:
            raise ValueError("WORDPRESS_DRAFT_OUTCOME_UNKNOWN")
        return article_task, qa_task, campaign

    def evaluate_publish(self, campaign_id):
        """Read-only Phase 5 publish gate. Returns (draft_created, article_task, qa_task, campaign)."""
        article_task, qa_task, campaign = self._evaluate_campaign_gate(
            campaign_id, prefix="WORDPRESS_PUBLISH", allowed_op_statuses={"WAITING_FINAL_APPROVAL", "PUBLISHING"},
        )
        draft_created = self.receipts(campaign_id)["created"]
        if not draft_created or not str(draft_created.get("post_id") or "").strip():
            raise ValueError("WORDPRESS_PUBLISH_DRAFT_REQUIRED")
        pub_receipts = self.publish_receipts(campaign_id)
        if pub_receipts["published"]:
            raise ValueError("WORDPRESS_ALREADY_PUBLISHED")
        if pub_receipts["unresolved"] or pub_receipts["ambiguous"]:
            raise ValueError("WORDPRESS_PUBLISH_OUTCOME_UNKNOWN")
        return draft_created, article_task, qa_task, campaign

    def build_payload(self, campaign, article_task):
        article = str(_structured(article_task)["response"])
        title, body = split_title(article, campaign.get("title"))
        if not title or not body:
            raise ValueError("WORDPRESS_DRAFT_CONTENT_REQUIRED")
        return {"title": title, "content": markdown_to_html(body), "status": DRAFT_STATUS}, hashlib.sha256(article.encode("utf-8")).hexdigest()

    # ---- shared network write ------------------------------------------------------------------------
    def _post_to_wordpress(self, campaign_id, actor_id, *, adapter, url, payload, base, expected_status,
                           requested_event, failed_event, receipts_fn, concurrent_code, wrong_status_code,
                           expected_post_id=""):
        self.ops_store.append_audit_event(campaign_id, requested_event, "CEO", actor_id, base)
        if receipts_fn(campaign_id)["unresolved"] > 1:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", concurrent_code, failed_event=failed_event), None
        try:
            credentials = adapter._credentials(WORDPRESS_CREDENTIAL_REF, dict(WORDPRESS_CREDENTIAL_METADATA))
            headers = adapter._headers(credentials)
        except ValueError:
            return self._fail(campaign_id, actor_id, base, "PRECONDITION", "WORDPRESS_CREDENTIAL_UNAVAILABLE", failed_event=failed_event), None
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        try:
            outcome = adapter.transport.request("POST", url, headers=headers, body=body)
        except ValueError as exc:
            code = "WORDPRESS_AMBIGUOUS_NETWORK" if str(exc) == "AMBIGUOUS_NETWORK" else "WORDPRESS_TRANSPORT_ERROR"
            return self._fail(campaign_id, actor_id, base, "AMBIGUOUS_NETWORK", code, failed_event=failed_event), None
        status = int(outcome.get("status_code", 0) or 0)
        if not 200 <= status < 300:
            failure = adapter._normalize_http_failure({"request_id": base["attempt_id"], "idempotency_key": base["attempt_id"]}, outcome)
            return self._fail(campaign_id, actor_id, base, failure["failure_class"], failure["safe_error_code"], status, failed_event=failed_event), None
        data = adapter._json_body(outcome.get("body"))
        post_id = str(data.get("id", "") or "").strip()
        wp_status = str(data.get("status", "") or "").strip().lower()
        if not post_id:
            return self._fail(campaign_id, actor_id, base, "AMBIGUOUS_RESPONSE", "WORDPRESS_POST_ID_REQUIRED", status, failed_event=failed_event), None
        if expected_post_id and post_id != str(expected_post_id):
            return self._fail(campaign_id, actor_id, {**base, "post_id": post_id, "wordpress_status": wp_status},
                              "AMBIGUOUS_RESPONSE", "WORDPRESS_POST_ID_MISMATCH", status, failed_event=failed_event), None
        if wp_status != expected_status:
            return self._fail(campaign_id, actor_id, {**base, "post_id": post_id, "wordpress_status": wp_status},
                              "AMBIGUOUS_RESPONSE", wrong_status_code, status, failed_event=failed_event), None
        return None, (data, post_id, wp_status, status)

    def create_draft(self, campaign_id, *, actor_id="CEO"):
        article_task, qa_task, campaign = self.evaluate(campaign_id)
        payload, content_hash = self.build_payload(campaign, article_task)
        if payload.get("status") != DRAFT_STATUS:                   # defensive: never anything but a draft
            raise ValueError("WORDPRESS_DRAFT_STATUS_INVARIANT")
        adapter = self.adapter()
        url = adapter.posts_url()                                  # validates PH22_WORDPRESS_SITE_ID
        attempt_id = f"WPD-{campaign_id}-{content_hash[:12]}-{self.receipts(campaign_id)['attempts'] + 1}"
        base = {"attempt_id": attempt_id, "content_hash": content_hash, "agent04_task_id": article_task.get("task_id"),
                "agent09_task_id": qa_task.get("task_id"), "delivery_mode": "DRAFT", "provider": "WORDPRESS_COM",
                "site_id": adapter.site_id, "external_public_delivery": "NO"}
        err, ok_data = self._post_to_wordpress(
            campaign_id, actor_id, adapter=adapter, url=url, payload=payload, base=base,
            expected_status=DRAFT_STATUS, requested_event=EVENT_REQUESTED, failed_event=EVENT_FAILED,
            receipts_fn=self.receipts, concurrent_code="WORDPRESS_DRAFT_CONCURRENT_ATTEMPT",
            wrong_status_code="WORDPRESS_NOT_DRAFT",
        )
        if err is not None:
            return err
        data, post_id, wp_status, status = ok_data
        title_obj = data.get("title")
        receipt = {**base, "post_id": post_id, "wordpress_status": wp_status, "http_status": status,
                   "title": payload["title"],
                   "title_returned": (title_obj.get("raw") or title_obj.get("rendered")) if isinstance(title_obj, dict) else title_obj,
                   "link": str(data.get("link", "") or "")}
        self.ops_store.append_audit_event(campaign_id, EVENT_CREATED, "CEO", actor_id, receipt)
        return {"ok": True, "receipt": receipt}

    def publish_draft(self, campaign_id, *, actor_id="CEO"):
        """Phase 5: Promote an approved WordPress.com draft to public status=publish and store receipt."""
        draft_created, article_task, qa_task, campaign = self.evaluate_publish(campaign_id)
        target_post_id = str(draft_created["post_id"]).strip()
        adapter = self.adapter()
        url = adapter.post_url(target_post_id)                     # validates site_id & numeric post_id
        attempt_id = f"WPP-{campaign_id}-{target_post_id}-{self.publish_receipts(campaign_id)['attempts'] + 1}"
        base = {"attempt_id": attempt_id, "post_id": target_post_id, "content_hash": draft_created.get("content_hash"),
                "agent04_task_id": article_task.get("task_id"), "agent09_task_id": qa_task.get("task_id"),
                "delivery_mode": "PUBLISH", "provider": "WORDPRESS_COM",
                "site_id": adapter.site_id, "external_public_delivery": "YES"}
        payload = {"status": PUBLISH_STATUS}
        err, ok_data = self._post_to_wordpress(
            campaign_id, actor_id, adapter=adapter, url=url, payload=payload, base=base,
            expected_status=PUBLISH_STATUS, requested_event=EVENT_PUBLISH_REQUESTED, failed_event=EVENT_PUBLISH_FAILED,
            receipts_fn=self.publish_receipts, concurrent_code="WORDPRESS_PUBLISH_CONCURRENT_ATTEMPT",
            wrong_status_code="WORDPRESS_NOT_PUBLISHED", expected_post_id=target_post_id,
        )
        if err is not None:
            return err
        data, post_id, wp_status, status = ok_data
        title_obj = data.get("title")
        receipt = {
            **base,
            "post_id": post_id,
            "wordpress_status": wp_status,
            "http_status": status,
            "title": draft_created.get("title") or campaign.get("title") or "",
            "title_returned": (title_obj.get("raw") or title_obj.get("rendered")) if isinstance(title_obj, dict) else title_obj,
            "link": str(data.get("link", "") or draft_created.get("link") or ""),
            "published_at": str(data.get("date_gmt", "") or data.get("date", "") or ""),
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_PUBLISHED, "CEO", actor_id, receipt)
        self.ops_store.update_campaign_operation_status(campaign_id, "PUBLISHING")
        return {"ok": True, "receipt": receipt}

    def _fail(self, campaign_id, actor_id, base, failure_class, code, http_status=None, *, failed_event=EVENT_FAILED):
        payload = {**base, "failure_class": failure_class, "safe_error_code": code, "http_status": http_status}
        self.ops_store.append_audit_event(campaign_id, failed_event, "CEO", actor_id, payload)
        return {"ok": False, "error": code, "receipt": payload}
