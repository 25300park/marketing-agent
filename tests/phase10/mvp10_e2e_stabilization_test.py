# -*- coding: utf-8 -*-
"""MVP-10: Phase 10 Production Stabilization & Full E2E Verification (Phases 1 -> 10).
NO NETWORK: sockets are blocked and provider transports / agent executor are mocked.
"""
import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.phase04.mvp4a_wordpress_draft_bridge_test import (  # noqa: E402
    ENV as WP_ENV,
    NETWORK,
    SITE_ID,
    TOKEN as WP_TOKEN,
    _block_sockets,
    require,
)
from tests.phase05.mvp5_wordpress_publishing_test import PublishFakeSender  # noqa: E402
from tests.phase06.mvp6a_facebook_integration_test import (  # noqa: E402
    FB_ENV,
    FB_PAGE_ID,
    FB_TOKEN,
    FakeFacebookSender,
)
from tests.phase06.mvp6b_instagram_integration_test import (  # noqa: E402
    IG_ENV,
    IG_TOKEN,
    MEDIA_URL,
    FakeInstagramSender,
)
from tests.phase09.mvp9_campaign_automation_test import FakeAgentExecutor  # noqa: E402

ALL_ENV = {**WP_ENV, **FB_ENV, **IG_ENV}


class CombinedMetaSender:
    """Routes Facebook /feed and Instagram /media + /media_publish in one integrated E2E run."""
    def __init__(self):
        self.fb = FakeFacebookSender()
        self.ig = FakeInstagramSender()

    def __call__(self, **kw):
        url = str(kw.get("url") or "")
        if f"/{FB_PAGE_ID}/feed" in url:
            return self.fb(**kw)
        return self.ig(**kw)


def test_A_full_e2e_lifecycle_phase1_to_10():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api
    import facebook_graph_transport
    import wordpress_real_adapter
    from memory_store import MemoryStore

    td = tempfile.TemporaryDirectory()
    base = MemoryStore(os.path.join(td.name, "e2e.db"))
    saved_store = api.memory_store
    saved_chat = api.bridge.chat_with_agent
    saved_env = {k: os.environ.get(k) for k in ALL_ENV}

    wp_sender = PublishFakeSender()
    meta_sender = CombinedMetaSender()
    wordpress_real_adapter.wordpress_urllib_sender = wp_sender
    facebook_graph_transport.facebook_urllib_sender = meta_sender

    try:
        api.memory_store = base
        api.bridge.chat_with_agent = FakeAgentExecutor()
        os.environ.update(ALL_ENV)
        client = api.app.test_client()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            # 1) Phase 10 Readiness check
            ready = client.get("/api/phase4a/readiness")
            require(
                ready.status_code == 200
                and all(ready.get_json()["channels"][c]["ready"] for c in ("WORDPRESS", "FACEBOOK", "INSTAGRAM")),
                "MVP10_E2E_READINESS_ALL_CHANNELS_PASS",
            )
            require(
                api.app.test_client(marketing_anonymous=True).get("/api/phase4a/readiness").status_code == 401,
                "MVP10_E2E_READINESS_REQUIRES_LOGIN_PASS",
            )

            # 2) Phase 9 Automation: rule -> tick -> campaign + Agent 04 + Agent 09 QA -> WAITING_FINAL_APPROVAL
            r_rule = client.post("/api/phase4a/automation/rules", json={
                "name": "E2E Weekly BGC",
                "topic": "BGC 2BR Condo Investment",
                "cadence": "WEEKLY",
                "next_run_at": "2026-11-26T08:00:00+08:00",
            })
            require(r_rule.status_code == 201, "MVP10_E2E_AUTOMATION_RULE_201_PASS")

            r_tick = client.post("/api/phase4a/automation/tick", json={
                "now": "2026-11-26T09:00:00+08:00",
                "run_schedules": False,
            })
            tick_json = r_tick.get_json()
            require(r_tick.status_code == 200 and len(tick_json["campaigns_created"]) == 1,
                    "MVP10_E2E_AUTOMATION_TICK_CREATED_PASS")
            cid = tick_json["campaigns_created"][0]["campaign_id"]

            ops1 = client.get(f"/api/phase4a/campaigns/{cid}/operations").get_json()["operations"]
            require(ops1["operation"]["status"] == "WAITING_FINAL_APPROVAL",
                    "MVP10_E2E_WAITING_CEO_FINAL_APPROVAL_PASS")

            # 3) Phase 3 CEO Final Approval
            r_ceo = client.post(f"/api/phase4a/campaigns/{cid}/final-approve", json={"note": "CEO approved E2E"})
            require(r_ceo.status_code == 200 and r_ceo.get_json()["ok"] is True, "MVP10_E2E_CEO_APPROVED_PASS")

            # 4) Phase 4A + 4B WordPress Draft creation & management
            r_wpd = client.post(f"/api/phase4a/campaigns/{cid}/wordpress-draft", json={})
            require(r_wpd.status_code == 201 and r_wpd.get_json()["receipt"]["wordpress_status"] == "draft",
                    "MVP10_E2E_WP_DRAFT_201_PASS")
            r_wpd_list = client.get("/api/phase4a/wordpress-drafts").get_json()
            require(
                r_wpd_list["count"] == 1
                and r_wpd_list["drafts"][0]["admin_url"] == f"https://wordpress.com/post/{SITE_ID}/4321",
                "MVP10_E2E_WP_DRAFT_MANAGEMENT_PASS",
            )

            # 5) Phase 5 WordPress Live Publishing
            r_wpp = client.post(f"/api/phase4a/campaigns/{cid}/wordpress-publish", json={})
            require(r_wpp.status_code == 200 and r_wpp.get_json()["receipt"]["wordpress_status"] == "publish",
                    "MVP10_E2E_WP_PUBLISH_200_PASS")

            # 6) Phase 7 + 6A + 6B Scheduled Facebook & Instagram Publishing
            r_sfb = client.post(f"/api/phase4a/campaigns/{cid}/schedules", json={
                "channel": "FACEBOOK",
                "scheduled_at": "2026-11-26T10:00:00+08:00",
            })
            r_sig = client.post(f"/api/phase4a/campaigns/{cid}/schedules", json={
                "channel": "INSTAGRAM",
                "scheduled_at": "2026-11-26T10:30:00+08:00",
                "options": {"media_url": MEDIA_URL},
            })
            require(r_sfb.status_code == 201 and r_sig.status_code == 201, "MVP10_E2E_SCHEDULES_CREATED_PASS")

            r_due = client.post("/api/phase4a/schedules/run-due", json={"now": "2026-11-26T11:00:00+08:00"}).get_json()
            require(r_due["processed"] == 2 and r_due["succeeded"] == 2 and r_due["failed"] == 0,
                    "MVP10_E2E_FB_AND_IG_SCHEDULED_SUCCEEDED_PASS")

            # 7) Phase 8 Marketing Analytics across all 3 channels
            for ch, v, r, c, t in [
                ("WORDPRESS", 1200, 30, 150, 110),
                ("FACEBOOK", 800, 90, 60, 40),
                ("INSTAGRAM", 1000, 180, 90, 50),
            ]:
                ar = client.post(f"/api/phase4a/campaigns/{cid}/analytics", json={
                    "channel": ch, "views": v, "reactions": r, "clicks": c, "traffic": t,
                })
                require(ar.status_code == 201, f"MVP10_E2E_ANALYTICS_{ch}_201_PASS")

            ov = client.get("/api/phase4a/analytics").get_json()
            require(
                ov["totals"]["views"] == 3000
                and ov["totals"]["reactions"] == 300
                and ov["totals"]["clicks"] == 300
                and ov["totals"]["traffic"] == 200,
                "MVP10_E2E_ANALYTICS_TOTALS_PASS",
            )

            # 8) Unified Operations Snapshot reflects every phase
            final_ops = client.get(f"/api/phase4a/campaigns/{cid}/operations").get_json()["operations"]
            require(
                final_ops["wordpress_draft"]["publish"]["state"] == "PUBLISHED"
                and final_ops["facebook"]["state"] == "PUBLISHED"
                and final_ops["instagram"]["state"] == "PUBLISHED"
                and len(final_ops["schedules"]) == 2
                and final_ops["analytics"]["totals"]["views"] == 3000,
                "MVP10_E2E_UNIFIED_SNAPSHOT_PASS",
            )

            # 9) Zero secret leaks
            all_text = (
                ready.get_data(as_text=True)
                + r_wpd.get_data(as_text=True)
                + r_wpp.get_data(as_text=True)
                + out.getvalue()
            )
            require(
                WP_TOKEN not in all_text and FB_TOKEN not in all_text and IG_TOKEN not in all_text,
                "MVP10_E2E_NO_SECRET_LEAKS_PASS",
            )
    finally:
        api.memory_store = saved_store
        api.bridge.chat_with_agent = saved_chat
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        td.cleanup()

    html_text = (ROOT / "workspace.html").read_text(encoding="utf-8")
    require("campaign-readiness-bar" in html_text and "/api/phase4a/readiness" in html_text,
            "MVP10_UI_READINESS_WIRED_PASS")


def test_Z_no_real_network():
    require(NETWORK == [], "MVP10_NO_REAL_NETWORK_PASS")


if __name__ == "__main__":
    _block_sockets()
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
