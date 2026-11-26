# -*- coding: utf-8 -*-
"""Phase 7: Publishing Scheduler (scheduled publishing, execution state, failure handling).

Reuses CampaignWordPressDraftBridge (Phase 5), CampaignFacebookBridge (Phase 6A),
CampaignInstagramBridge (Phase 6B), CampaignScheduleService, CampaignApprovalService,
and CampaignOperationsStore audit events. No DB schema changes.
"""
from __future__ import annotations

from datetime import datetime
import os

from campaign_facebook_bridge import CampaignFacebookBridge
from campaign_instagram_bridge import CampaignInstagramBridge
from campaign_schedule_service import TZ
from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
from src.foundations.campaign_contracts import ApprovalType

EVENT_SCHEDULED = "PUBLISH_SCHEDULED"
EVENT_STARTED = "PUBLISH_SCHEDULE_STARTED"
EVENT_SUCCEEDED = "PUBLISH_SCHEDULE_SUCCEEDED"
EVENT_FAILED = "PUBLISH_SCHEDULE_FAILED"
EVENT_CANCELLED = "PUBLISH_SCHEDULE_CANCELLED"

ALLOWED_CHANNELS = {"WORDPRESS", "FACEBOOK", "INSTAGRAM"}
_NON_RETRYABLE_CLASSES = {"AMBIGUOUS_NETWORK", "AMBIGUOUS_RESPONSE", "PRECONDITION", "AUTH_FAILURE", "AUTHORIZATION_INVALID"}


class CampaignPublishingScheduler:
    def __init__(self, base_store, ops_store, approval_service, *, environ=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.approvals = approval_service
        self.environ = os.environ if environ is None else environ

    @staticmethod
    def _parse_dt(value):
        raw = str(value or "").strip()
        if not raw:
            raise ValueError("SCHEDULE_TIME_INVALID")
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("SCHEDULE_TIME_INVALID") from exc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=TZ)
        return dt.astimezone(TZ)

    def _dispatch_channel(self, campaign_id, channel, *, options, actor_id):
        ch = str(channel or "").strip().upper()
        opts = dict(options or {})
        dispatch = {
            "WORDPRESS": lambda: CampaignWordPressDraftBridge(
                self.base_store, self.ops_store, self.approvals, environ=self.environ
            ).publish_draft(campaign_id, actor_id=actor_id),
            "FACEBOOK": lambda: CampaignFacebookBridge(
                self.base_store, self.ops_store, self.approvals, environ=self.environ
            ).publish_page_post(campaign_id, message=opts.get("message"), actor_id=actor_id),
            "INSTAGRAM": lambda: CampaignInstagramBridge(
                self.base_store, self.ops_store, self.approvals, environ=self.environ
            ).publish_post(
                campaign_id, media_url=opts.get("media_url"), caption=opts.get("caption"), actor_id=actor_id
            ),
        }
        fn = dispatch.get(ch)
        if fn is None:
            raise ValueError("SCHEDULE_CHANNEL_INVALID")
        return fn()

    def _project_campaign_schedules(self, campaign_id, *, campaign_title=""):
        events = [
            e for e in self.ops_store.list_audit_events(campaign_id)
            if e["event_type"] in {EVENT_SCHEDULED, EVENT_STARTED, EVENT_SUCCEEDED, EVENT_FAILED, EVENT_CANCELLED}
        ]
        jobs = {}
        order = []
        for e in events:
            p = e.get("payload") or {}
            sid = str(p.get("schedule_id") or "").strip()
            if not sid:
                continue
            et = e["event_type"]
            if et == EVENT_SCHEDULED:
                jobs[sid] = {
                    "schedule_id": sid,
                    "campaign_id": str(campaign_id),
                    "campaign_title": campaign_title,
                    "channel": p.get("channel"),
                    "scheduled_at": p.get("scheduled_at"),
                    "options": dict(p.get("options") or {}),
                    "status": "SCHEDULED",
                    "attempts": 0,
                    "last_error": None,
                    "failure_class": None,
                    "retryable": False,
                    "receipt": None,
                    "created_at": e.get("created_at"),
                    "updated_at": e.get("created_at"),
                    "executed_at": None,
                }
                order.append(sid)
            elif sid in jobs:
                job = jobs[sid]
                job["updated_at"] = e.get("created_at")
                if et == EVENT_STARTED:
                    job["status"] = "RUNNING"
                    job["attempts"] += 1
                elif et == EVENT_SUCCEEDED:
                    job["status"] = "SUCCEEDED"
                    job["last_error"] = None
                    job["failure_class"] = None
                    job["retryable"] = False
                    job["receipt"] = p.get("receipt")
                    job["executed_at"] = e.get("created_at")
                elif et == EVENT_FAILED:
                    job["status"] = "FAILED"
                    job["last_error"] = p.get("safe_error_code")
                    job["failure_class"] = p.get("failure_class")
                    job["retryable"] = bool(p.get("retryable"))
                    job["executed_at"] = e.get("created_at")
                elif et == EVENT_CANCELLED:
                    job["status"] = "CANCELLED"
                    job["last_error"] = p.get("reason") or job.get("last_error")
        return [jobs[sid] for sid in order]

    def list_schedules(self, *, campaign_id=None, limit=100):
        if campaign_id:
            c = self.base_store.get_campaign(campaign_id)
            title = str((c or {}).get("title") or (c or {}).get("name") or "")
            return self._project_campaign_schedules(campaign_id, campaign_title=title)
        out = []
        for c in self.base_store.list_campaigns(limit=limit):
            cid = str(c.get("campaign_id") or "")
            if not cid:
                continue
            title = str(c.get("title") or c.get("name") or "")
            out.extend(self._project_campaign_schedules(cid, campaign_title=title))
        out.sort(key=lambda x: str(x.get("scheduled_at") or ""))
        return out

    def schedule_publish(self, campaign_id, *, channel, scheduled_at, options=None, actor_id="CEO"):
        ch = str(channel or "").strip().upper()
        if ch not in ALLOWED_CHANNELS:
            raise ValueError("SCHEDULE_CHANNEL_INVALID")
        dt = self._parse_dt(scheduled_at)
        campaign = self.base_store.get_campaign(campaign_id)
        if campaign is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        op = self.ops_store.get_campaign_operation(campaign_id)
        if not op or op.get("status") not in {"WAITING_FINAL_APPROVAL", "PUBLISHING"}:
            raise ValueError("SCHEDULE_CAMPAIGN_NOT_READY")
        if not self.approvals.has_current_approval(campaign_id, ApprovalType.FINAL_PUBLISH_APPROVAL):
            raise ValueError("SCHEDULE_CEO_APPROVAL_REQUIRED")

        existing = self._project_campaign_schedules(campaign_id)
        if any(j["channel"] == ch and j["status"] in {"SCHEDULED", "RUNNING"} for j in existing):
            raise ValueError("SCHEDULE_ALREADY_EXISTS")

        schedule_id = f"SCH-{campaign_id}-{ch}-{len(existing) + 1}"
        payload = {
            "schedule_id": schedule_id,
            "channel": ch,
            "scheduled_at": dt.isoformat(),
            "options": dict(options or {}),
        }
        self.ops_store.append_audit_event(campaign_id, EVENT_SCHEDULED, "CEO", actor_id, payload)
        return self._project_campaign_schedules(
            campaign_id, campaign_title=str(campaign.get("title") or "")
        )[-1]

    def cancel_schedule(self, campaign_id, schedule_id, *, actor_id="CEO", reason="CANCELLED_BY_CEO"):
        jobs = self._project_campaign_schedules(campaign_id)
        target = next((j for j in jobs if j["schedule_id"] == schedule_id), None)
        if target is None:
            raise ValueError("SCHEDULE_NOT_FOUND")
        if target["status"] not in {"SCHEDULED", "FAILED"}:
            raise ValueError("SCHEDULE_NOT_CANCELLABLE")
        self.ops_store.append_audit_event(
            campaign_id, EVENT_CANCELLED, "CEO", actor_id,
            {"schedule_id": schedule_id, "channel": target["channel"], "reason": str(reason or "CANCELLED_BY_CEO")},
        )
        return next(j for j in self._project_campaign_schedules(campaign_id) if j["schedule_id"] == schedule_id)

    def _execute_job(self, job, *, actor_id):
        cid = job["campaign_id"]
        sid = job["schedule_id"]
        ch = job["channel"]
        self.ops_store.append_audit_event(
            cid, EVENT_STARTED, "SYSTEM", actor_id,
            {"schedule_id": sid, "channel": ch},
        )
        try:
            res = self._dispatch_channel(cid, ch, options=job.get("options"), actor_id=actor_id)
        except ValueError as exc:
            code = str(exc) or "SCHEDULE_EXECUTION_PRECONDITION"
            self.ops_store.append_audit_event(
                cid, EVENT_FAILED, "SYSTEM", actor_id,
                {"schedule_id": sid, "channel": ch, "failure_class": "PRECONDITION",
                 "safe_error_code": code, "retryable": False},
            )
            return {"schedule_id": sid, "campaign_id": cid, "channel": ch, "ok": False, "error": code}

        if not res.get("ok"):
            receipt = res.get("receipt") or {}
            err_code = str(res.get("error") or receipt.get("safe_error_code") or "PUBLISH_FAILED")
            failure_class = str(receipt.get("failure_class") or "PROVIDER_ERROR")
            # Never auto-retry ambiguous network/response or precondition failures
            retryable = bool(
                failure_class not in _NON_RETRYABLE_CLASSES
                and "AMBIGUOUS" not in failure_class
                and "OUTCOME_UNKNOWN" not in err_code
            )
            self.ops_store.append_audit_event(
                cid, EVENT_FAILED, "SYSTEM", actor_id,
                {"schedule_id": sid, "channel": ch, "failure_class": failure_class,
                 "safe_error_code": err_code, "retryable": retryable},
            )
            return {"schedule_id": sid, "campaign_id": cid, "channel": ch, "ok": False, "error": err_code}

        self.ops_store.append_audit_event(
            cid, EVENT_SUCCEEDED, "SYSTEM", actor_id,
            {"schedule_id": sid, "channel": ch, "receipt": res.get("receipt")},
        )
        return {"schedule_id": sid, "campaign_id": cid, "channel": ch, "ok": True, "receipt": res.get("receipt")}

    def run_due_schedules(self, *, now=None, campaign_id=None, actor_id="SCHEDULER"):
        current = self._parse_dt(now) if now else datetime.now(TZ)
        jobs = self.list_schedules(campaign_id=campaign_id)
        due = [j for j in jobs if j["status"] == "SCHEDULED" and self._parse_dt(j["scheduled_at"]) <= current]
        results = [self._execute_job(job, actor_id=actor_id) for job in due]
        succeeded = sum(1 for r in results if r["ok"])
        return {
            "ok": True,
            "processed": len(results),
            "succeeded": succeeded,
            "failed": len(results) - succeeded,
            "results": results,
        }

    def retry_schedule(self, campaign_id, schedule_id, *, actor_id="CEO"):
        jobs = self._project_campaign_schedules(campaign_id)
        target = next((j for j in jobs if j["schedule_id"] == schedule_id), None)
        if target is None:
            raise ValueError("SCHEDULE_NOT_FOUND")
        if target["status"] != "FAILED":
            raise ValueError("SCHEDULE_NOT_FAILED")
        if not target.get("retryable"):
            raise ValueError("SCHEDULE_RETRY_FORBIDDEN")
        return self._execute_job(target, actor_id=actor_id)
