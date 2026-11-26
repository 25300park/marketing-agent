# -*- coding: utf-8 -*-
"""MVP-9: Phase 9 Campaign Automation focused tests.
NO NETWORK: sockets are blocked and agent_executor is mocked.
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    NETWORK,
    _block_sockets,
    require,
)


class FakeAgentExecutor:
    def __call__(self, aid, prompt):
        aid = str(aid).zfill(2)
        if aid == "04":
            return {"response": "# BGC Condo Guide\n\nDetailed automated article for MRHOMES clients."}
        if aid == "09":
            return {"decision": "PASS", "reason": "All QA checks passed."}
        return {"response": "ok"}


def _make_env():
    from campaign_approval_service import CampaignApprovalService
    from campaign_operations_store import CampaignOperationsStore
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    from memory_store import MemoryStore

    td = tempfile.TemporaryDirectory()
    base = MemoryStore(os.path.join(td.name, "auto.db"))
    ops = CampaignOperationsStore(base)
    approvals = CampaignApprovalService(ops)
    orch = CampaignWorkflowOrchestrator(base, FakeAgentExecutor(), ops_store=ops)
    return td, base, ops, approvals, orch


def test_A_recurring_rule_planning_generation_and_qa_automation():
    from campaign_recurring_automation import CampaignRecurringAutomation

    td, base, ops, approvals, orch = _make_env()
    try:
        auto = CampaignRecurringAutomation(base, ops, approvals, orch)
        rule = auto.create_rule(
            name="BGC Weekly Insights",
            topic="BGC 2BR rental market",
            cadence="WEEKLY",
            target_channels=["WORDPRESS", "FACEBOOK"],
            next_run_at="2026-11-26T09:00:00+08:00",
        )
        require(rule["enabled"] is True and rule["cadence"] == "WEEKLY", "MVP9_RULE_CREATED_PASS")

        res1 = auto.run_tick(now="2026-11-26T10:00:00+08:00", run_schedules=False)
        require(len(res1["campaigns_created"]) == 1, "MVP9_TICK_CREATED_CAMPAIGN_PASS")
        cid = res1["campaigns_created"][0]["campaign_id"]
        require(res1["tasks_executed"] >= 2, "MVP9_TICK_EXECUTED_CONTENT_AND_QA_PASS")
        require(any(q["campaign_id"] == cid and q["decision"] == "PASS" for q in res1["qa_processed"]),
                "MVP9_TICK_QA_PROCESSED_PASS")

        op = ops.get_campaign_operation(cid)
        require(op["status"] == "WAITING_FINAL_APPROVAL", "MVP9_STOPS_AT_CEO_FINAL_APPROVAL_PASS")
        require(not approvals.has_current_approval(cid, "FINAL_PUBLISH_APPROVAL"),
                "MVP9_CEO_APPROVAL_NEVER_BYPASSED_PASS")

        # Same-day second tick must NOT spawn another campaign (next_run_at advanced +7 days)
        res2 = auto.run_tick(now="2026-11-26T12:00:00+08:00", run_schedules=False)
        require(len(res2["campaigns_created"]) == 0, "MVP9_NO_DUPLICATE_SPAWN_PASS")

        # Paused rule is skipped even when due
        paused = auto.toggle_rule(rule["rule_id"], enabled=False)
        require(paused["enabled"] is False, "MVP9_RULE_PAUSED_PASS")
        res3 = auto.run_tick(now="2026-12-10T12:00:00+08:00", run_schedules=False)
        require(len(res3["campaigns_created"]) == 0, "MVP9_PAUSED_RULE_SKIPPED_PASS")
    finally:
        td.cleanup()


def test_B_api_routes_and_ui_wiring():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api

    td, base, ops, approvals, orch = _make_env()
    saved_store = api.memory_store
    try:
        api.memory_store = base
        client = api.app.test_client()

        c_res = client.post("/api/phase4a/automation/rules", json={
            "name": "Makati Daily",
            "topic": "Makati CBD leasing",
            "cadence": "DAILY",
            "next_run_at": "2026-11-26T08:00:00+08:00",
        })
        require(c_res.status_code == 201 and c_res.get_json()["rule"]["cadence"] == "DAILY",
                "MVP9_ROUTE_CREATE_RULE_201_PASS")
        rid = c_res.get_json()["rule"]["rule_id"]

        l_res = client.get("/api/phase4a/automation/rules")
        require(l_res.status_code == 200 and l_res.get_json()["count"] == 1, "MVP9_ROUTE_LIST_RULES_PASS")

        t_res = client.post(f"/api/phase4a/automation/rules/{rid}/toggle", json={"enabled": False})
        require(t_res.status_code == 200 and t_res.get_json()["rule"]["enabled"] is False,
                "MVP9_ROUTE_TOGGLE_RULE_PASS")

        tick_res = client.post("/api/phase4a/automation/tick", json={"now": "2026-11-26T10:00:00+08:00", "run_schedules": False})
        require(tick_res.status_code == 200 and tick_res.get_json()["ok"] is True, "MVP9_ROUTE_TICK_200_PASS")

        anon = api.app.test_client(marketing_anonymous=True).get("/api/phase4a/automation/rules")
        require(anon.status_code == 401, "MVP9_ROUTE_REQUIRES_LOGIN_PASS")
    finally:
        api.memory_store = saved_store
        td.cleanup()

    html_text = (ROOT / "workspace.html").read_text(encoding="utf-8")
    js_text = (ROOT / "workspace.js").read_text(encoding="utf-8")
    require("campaign-automation-list" in html_text and "runCampaignAutomationTick" in html_text,
            "MVP9_UI_HTML_WIRED_PASS")
    require("runPhase9AutomationTick" in js_text and "/api/phase4a/automation/rules" in js_text,
            "MVP9_UI_JS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP9_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
