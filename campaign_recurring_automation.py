# -*- coding: utf-8 -*-
"""Phase 9: Campaign Automation (periodic campaign planning, content generation, QA automation).

Reuses CampaignWorkflowOrchestrator, CampaignQaService, CampaignApprovalService,
CampaignPublishingScheduler, and CampaignOperationsStore.
Never bypasses CEO FINAL_PUBLISH_APPROVAL.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import json
import os
from uuid import uuid4

from campaign_publishing_scheduler import CampaignPublishingScheduler
from campaign_qa_service import CampaignQaService
from campaign_schedule_service import TZ

ALLOWED_CADENCES = {"DAILY": 1, "WEEKLY": 7, "MONTHLY": 30}


class CampaignRecurringAutomation:
    def __init__(self, base_store, ops_store, approval_service, orchestrator=None, *, environ=None):
        self.base_store = base_store
        self.ops_store = ops_store
        self.approvals = approval_service
        self.orch = orchestrator
        self.environ = os.environ if environ is None else environ
        self._init_schema()

    def _init_schema(self):
        with self.base_store._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_automation_rules (
                    rule_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    cadence TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    objective TEXT NOT NULL,
                    target_channels_json TEXT NOT NULL DEFAULT '["WORDPRESS"]',
                    auto_approve_brief INTEGER NOT NULL DEFAULT 1,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    next_run_at TEXT NOT NULL,
                    last_run_at TEXT,
                    last_campaign_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _parse_dt(value):
        raw = str(value or "").strip()
        if not raw:
            return datetime.now(TZ)
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("AUTOMATION_TIME_INVALID") from exc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=TZ)
        return dt.astimezone(TZ)

    def _row_to_rule(self, row):
        d = dict(row)
        try:
            d["target_channels"] = json.loads(d.pop("target_channels_json", '["WORDPRESS"]'))
        except Exception:
            d["target_channels"] = ["WORDPRESS"]
        d["auto_approve_brief"] = bool(d.get("auto_approve_brief"))
        d["enabled"] = bool(d.get("enabled"))
        return d

    def create_rule(
        self,
        *,
        name,
        topic,
        objective="",
        cadence="WEEKLY",
        target_channels=None,
        auto_approve_brief=True,
        next_run_at=None,
    ):
        clean_name = str(name or "").strip()
        clean_topic = str(topic or "").strip()
        if not clean_name:
            raise ValueError("AUTOMATION_NAME_REQUIRED")
        if not clean_topic:
            raise ValueError("AUTOMATION_TOPIC_REQUIRED")
        cad = str(cadence or "WEEKLY").strip().upper()
        if cad not in ALLOWED_CADENCES:
            raise ValueError("AUTOMATION_CADENCE_INVALID")
        channels = [str(c).strip().upper() for c in (target_channels or ["WORDPRESS"]) if str(c).strip()]
        if not channels:
            channels = ["WORDPRESS"]
        now_iso = datetime.now(TZ).isoformat()
        next_iso = self._parse_dt(next_run_at).isoformat() if next_run_at else now_iso
        rule_id = f"AUTO-{uuid4().hex[:10].upper()}"
        obj = str(objective or f"Recurring {cad.lower()} campaign: {clean_topic}").strip()
        with self.base_store._connect() as conn:
            conn.execute(
                """
                INSERT INTO marketing_automation_rules(
                    rule_id, name, cadence, topic, objective, target_channels_json,
                    auto_approve_brief, enabled, next_run_at, last_run_at, last_campaign_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)
                """,
                (
                    rule_id,
                    clean_name,
                    cad,
                    clean_topic,
                    obj,
                    json.dumps(channels),
                    1 if auto_approve_brief else 0,
                    1,
                    next_iso,
                    now_iso,
                    now_iso,
                ),
            )
            conn.commit()
        return self.get_rule(rule_id)

    def get_rule(self, rule_id):
        with self.base_store._connect() as conn:
            row = conn.execute("SELECT * FROM marketing_automation_rules WHERE rule_id=?", (str(rule_id),)).fetchone()
        return self._row_to_rule(row) if row else None

    def list_rules(self, *, enabled_only=False):
        q = "SELECT * FROM marketing_automation_rules"
        if enabled_only:
            q += " WHERE enabled=1"
        q += " ORDER BY created_at DESC"
        with self.base_store._connect() as conn:
            rows = conn.execute(q).fetchall()
        return [self._row_to_rule(r) for r in rows]

    def toggle_rule(self, rule_id, *, enabled=None):
        rule = self.get_rule(rule_id)
        if rule is None:
            raise ValueError("AUTOMATION_RULE_NOT_FOUND")
        new_val = (not rule["enabled"]) if enabled is None else bool(enabled)
        now_iso = datetime.now(TZ).isoformat()
        with self.base_store._connect() as conn:
            conn.execute(
                "UPDATE marketing_automation_rules SET enabled=?, updated_at=? WHERE rule_id=?",
                (1 if new_val else 0, now_iso, str(rule_id)),
            )
            conn.commit()
        return self.get_rule(rule_id)

    def _spawn_campaign_for_rule(self, rule, now_dt):
        cid = f"CMP-AUTO-{now_dt.strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"
        due_dt = now_dt + timedelta(days=ALLOWED_CADENCES[rule["cadence"]])
        title = f"{rule['name']} ({now_dt.strftime('%Y-%m-%d')})"
        self.base_store.create_campaign({
            "campaign_id": cid,
            "title": title,
            "objective": rule["objective"],
            "status": "DRAFT",
            "priority": "NORMAL",
            "owner_agent_id": "01",
            "created_by": "AUTOMATION",
            "start_at": now_dt.isoformat(),
            "due_at": due_dt.isoformat(),
            "metadata": {"phase": "4-A", "automation_rule_id": rule["rule_id"], "cadence": rule["cadence"]},
        })
        brief_text = f"Topic: {rule['topic']}\nObjective: {rule['objective']}\nChannels: {', '.join(rule['target_channels'])}"
        brief = self.base_store.create_campaign_brief({
            "brief_id": f"BRF-{uuid4().hex[:8].upper()}",
            "campaign_id": cid,
            "version": 1,
            "status": "READY",
            "goal": rule["objective"],
            "target_audience": {"segment": "BGC & Makati property seekers"},
            "channels": rule["target_channels"],
            "deliverables": ["SEO Blog Article"],
            "constraints": {"recommended_agent_ids": ["02", "03", "04"]},
            "notes": brief_text,
            "created_by": "01",
        })
        goal_hash = hashlib.sha256(rule["objective"].encode("utf-8")).hexdigest()[:16]
        self.ops_store.initialize_campaign(cid, rule["objective"], goal_hash)
        if rule["auto_approve_brief"] and self.orch is not None:
            self.approvals.approve_brief(cid, "CEO", f"Auto-approved by CEO rule {rule['rule_id']}")
            self.orch.plan_phase4a_tasks(cid, brief)
            self.orch.start_phase4a(cid)
        return cid

    def run_tick(self, *, now=None, max_rules=5, max_tasks=6, run_schedules=True):
        current = self._parse_dt(now) if now else datetime.now(TZ)
        now_iso = current.isoformat()
        created_campaigns = []

        # 1) Periodic campaign planning from due recurring rules
        for rule in self.list_rules(enabled_only=True)[:max_rules]:
            if self._parse_dt(rule["next_run_at"]) > current:
                continue
            cid = self._spawn_campaign_for_rule(rule, current)
            created_campaigns.append({"rule_id": rule["rule_id"], "campaign_id": cid})
            next_dt = current + timedelta(days=ALLOWED_CADENCES[rule["cadence"]])
            with self.base_store._connect() as conn:
                conn.execute(
                    "UPDATE marketing_automation_rules SET last_run_at=?, last_campaign_id=?, next_run_at=?, updated_at=? WHERE rule_id=?",
                    (now_iso, cid, next_dt.isoformat(), now_iso, rule["rule_id"]),
                )
                conn.commit()

        # 2) Automated content generation & QA processing (stops at WAITING_FINAL_APPROVAL for CEO)
        tasks_executed = 0
        qa_processed = []
        if self.orch is not None:
            with self.ops_store._connect() as conn:
                rows = conn.execute(
                    "SELECT campaign_id, status FROM marketing_campaign_operations WHERE status IN ('PLANNED', 'RUNNING') ORDER BY created_at"
                ).fetchall()
            qa_svc = CampaignQaService(self.base_store, self.ops_store, self.orch)
            for row in rows:
                cid = row["campaign_id"]
                if row["status"] == "PLANNED":
                    try:
                        self.orch.start_phase4a(cid)
                    except ValueError:
                        continue
                for _ in range(6):
                    res = self.orch.run_phase4a_available(cid, max_tasks=max_tasks)
                    step_exec = int(res.get("executed", 0))
                    tasks_executed += step_exec
                    if step_exec == 0:
                        break
                tasks = self.base_store.list_campaign_tasks(cid)
                t09 = next((t for t in reversed(tasks) if str(t.get("assigned_agent_id", "")).zfill(2) == "09"), None)
                if t09 and t09.get("status") == "DONE" and (t09.get("output") or {}).get("structured_result"):
                    try:
                        qa_out = qa_svc.process_latest(cid)
                        qa_processed.append({"campaign_id": cid, "decision": qa_out.get("decision")})
                    except ValueError:
                        pass

        # 3) Due scheduled publishing (only for CEO-approved campaigns)
        schedules_res = (
            CampaignPublishingScheduler(self.base_store, self.ops_store, self.approvals, environ=self.environ).run_due_schedules(now=now_iso)
            if run_schedules
            else {"ok": True, "processed": 0, "succeeded": 0, "failed": 0, "results": []}
        )
        return {
            "ok": True,
            "tick_at": now_iso,
            "campaigns_created": created_campaigns,
            "tasks_executed": tasks_executed,
            "qa_processed": qa_processed,
            "schedules": schedules_res,
        }
