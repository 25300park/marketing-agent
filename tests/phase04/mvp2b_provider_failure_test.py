# -*- coding: utf-8 -*-
"""MVP-2B: CMO provider failures are classified as CMO_PROVIDER_UNAVAILABLE, never as invalid JSON,
and retryable provider errors back off 2s / 5s (max 3 attempts)."""
import json
import os
import tempfile
import time as _time
from pathlib import Path
from types import SimpleNamespace

BRIEF = {
    "title": "BGC Condo Rental Checklist",
    "objective": "Help renters check key items before signing a BGC condo lease",
    "target_audience": {"segment": "Local and international renters"},
    "key_message": "Verify terms before you sign",
    "channels": ["WORDPRESS"],
    "recommended_agent_ids": ["02", "03", "04"],
    "priority": "normal",
}
BLOG_REQUEST = "Create an English blog article about five things to check before renting a condo in BGC in 2026."
PROVIDER_REPLY_503 = "[PROVIDER_FAILURE] GEMINI_SERVICE_UNAVAILABLE: 503 Service Unavailable"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


class _Resp:
    def __init__(self, text):
        self.text = text
        self.candidates = [SimpleNamespace(finish_reason="FinishReason.STOP")]
        self.usage_metadata = SimpleNamespace(candidates_token_count=10, thoughts_token_count=0)


def _wrapped(user_response):
    return json.dumps({"user_response": user_response,
                       "memory": {"summary": "s", "facts": [], "decisions": [], "handoff": ""}})


class _FakeClient:
    script = []
    calls = 0

    def __init__(self, *a, **k):
        self.models = self

    def generate_content(self, model, contents, config):
        _FakeClient.calls += 1
        step = _FakeClient.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class _TimeShim:
    """Real `time` except sleep(): records requested waits instead of sleeping."""
    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)

    def __getattr__(self, name):
        return getattr(_time, name)


class _Env:
    """Isolated fake provider + temp DB for one test."""
    def __enter__(self):
        os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
        import api
        import gemini_bridge as gb
        from memory_store import MemoryStore
        self.api, self.gb = api, gb
        self.td = tempfile.TemporaryDirectory()
        self.saved = (gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode,
                      api.memory_store, api.bridge.chat_with_agent)
        self.shim = _TimeShim()
        gb.genai.Client = _FakeClient
        gb.time = self.shim
        gb.shared_memory.add_log = lambda **kw: None
        gb.set_operational_mode = lambda *a, **k: None
        api.memory_store = MemoryStore(str(Path(self.td.name) / "b.db"))
        self.client = api.app.test_client()
        _FakeClient.script, _FakeClient.calls = [], 0
        return self

    def __exit__(self, *exc):
        gb, api = self.gb, self.api
        (gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode,
         api.memory_store, api.bridge.chat_with_agent) = self.saved
        try:
            self.td.cleanup()
        except Exception:
            pass
        return False

    def chat(self, text=BLOG_REQUEST):
        r = self.client.post("/api/chat", json={"agent_id": "01", "message": text})
        return r.status_code, r.get_json()


def _503():
    return Exception("503 Service Unavailable")


def test_503_503_then_success_prepares_campaign_with_backoff():
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _Resp(_wrapped(json.dumps(BRIEF)))]
        status, body = e.chat()
        require(status == 200 and (body.get("campaign") or {}).get("status") == "WAITING_APPROVAL",
                'MVP2B_503_503_SUCCESS_CAMPAIGN_PREPARED_PASS')
        require(_FakeClient.calls == 3, 'MVP2B_AT_MOST_THREE_ATTEMPTS_PASS')
        require(e.shim.sleeps == [2.0, 5.0], 'MVP2B_BACKOFF_2S_THEN_5S_PASS')
        require(len(e.api.memory_store.list_campaigns()) == 1, 'MVP2B_ONE_CAMPAIGN_AFTER_RECOVERY_PASS')


def test_503_exhausted_returns_provider_unavailable_and_creates_nothing():
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _503()]
        status, body = e.chat()
        require(status == 200 and body["campaign"] is None, 'MVP2B_EXHAUSTED_NO_CAMPAIGN_PAYLOAD_PASS')
        require(body["reply"] == e.api.CMO_PROVIDER_UNAVAILABLE_MESSAGE
                and "아직 어떤 작업도 생성되거나 시작되지 않았습니다." in body["reply"]
                and "CMO_BRIEF_JSON_REQUIRED" not in body["reply"], 'MVP2B_EXHAUSTED_USER_MESSAGE_PASS')
        require(_FakeClient.calls == 3 and e.shim.sleeps == [2.0, 5.0], 'MVP2B_EXHAUSTED_NO_INFINITE_RETRY_PASS')
        store = e.api.memory_store
        require(store.list_campaigns() == [], 'MVP2B_EXHAUSTED_CAMPAIGN_ROWS_0_PASS')
        with store._connect() as conn:
            tasks = conn.execute("SELECT COUNT(*) FROM marketing_tasks").fetchone()[0]
            briefs = conn.execute("SELECT COUNT(*) FROM marketing_campaign_briefs").fetchone()[0]
        require(tasks == 0 and briefs == 0, 'MVP2B_EXHAUSTED_TASK_AND_BRIEF_ROWS_0_PASS')


def test_non_retryable_errors_do_not_wait_or_retry():
    for message in ("401 UNAUTHENTICATED: API key not valid", "400 INVALID_ARGUMENT: bad request"):
        with _Env() as e:
            _FakeClient.script = [Exception(message), Exception(message), Exception(message)]
            e.chat()
            require(_FakeClient.calls == 1 and e.shim.sleeps == [], 'MVP2B_NON_RETRYABLE_%s_PASS' % message[:3])


def test_provider_failure_text_never_reaches_json_parser_in_all_three_structurers():
    with _Env() as e:
        api = e.api
        for reply in (PROVIDER_REPLY_503, "[STRUCTURED_OUTPUT_ERROR][Agent 01] primary=x | retry=y"):
            api.bridge.chat_with_agent = lambda agent_id, prompt, reply=reply: reply
            for name in ("_mvp2_blog_structurer", "_phase4a_cmo_structurer", "_phase4b_cmo_structurer"):
                calls = []
                real_loads = api.json.loads
                api.json.loads = lambda *a, **k: (calls.append(1), real_loads(*a, **k))[1]
                try:
                    getattr(api, name)("write a blog")
                    raised = None
                except ValueError as exc:
                    raised = str(exc)
                finally:
                    api.json.loads = real_loads
                require(raised == "CMO_PROVIDER_UNAVAILABLE" and not calls,
                        'MVP2B_%s_%s_NO_JSON_PARSE_PASS' % (name.strip("_").upper(), reply[1:9]))


def test_real_invalid_output_is_not_misclassified_as_provider_failure():
    with _Env() as e:
        api = e.api
        for name in ("_mvp2_blog_structurer", "_phase4a_cmo_structurer", "_phase4b_cmo_structurer"):
            api.bridge.chat_with_agent = lambda agent_id, prompt: "Sure! Here is the brief, no JSON."
            try:
                getattr(api, name)("x")
                raised = None
            except ValueError as exc:
                raised = str(exc)
            require(raised == "CMO_BRIEF_JSON_REQUIRED", 'MVP2B_%s_INVALID_JSON_CODE_PASS' % name.strip("_").upper())
            api.bridge.chat_with_agent = lambda agent_id, prompt: "[1, 2, 3]"
            try:
                getattr(api, name)("x")
                raised = None
            except ValueError as exc:
                raised = str(exc)
            require(raised == "CMO_BRIEF_OUTPUT_INVALID", 'MVP2B_%s_NOT_AN_OBJECT_CODE_PASS' % name.strip("_").upper())
        # end to end: a provider-OK but non-JSON reply keeps the original (specific) message
        _FakeClient.script = [_Resp(_wrapped("Sure! Here is the brief, no JSON."))]
        api.bridge.chat_with_agent = e.saved[5]
        status, body = e.chat()
        require("CMO_BRIEF_JSON_REQUIRED" in body["reply"] and body["campaign"] is None
                and e.api.CMO_PROVIDER_UNAVAILABLE_MESSAGE not in body["reply"], 'MVP2B_E2E_INVALID_JSON_KEEPS_SPECIFIC_ERROR_PASS')


def test_normal_json_behaviour_unchanged():
    with _Env() as e:
        api = e.api
        api.bridge.chat_with_agent = lambda agent_id, prompt: json.dumps(BRIEF)
        blog = api._mvp2_blog_structurer("write a blog")
        require(blog["recommended_agent_ids"] == ["04"] and blog["channels"] == ["BLOG"]
                and blog["priority"].upper() == "NORMAL", 'MVP2B_NORMAL_BLOG_STRUCTURER_PASS')
        api.bridge.chat_with_agent = lambda agent_id, prompt: "```json\n" + json.dumps(BRIEF) + "\n```"
        require(api._phase4a_cmo_structurer("x")["title"] == BRIEF["title"], 'MVP2B_NORMAL_PHASE4A_FENCED_JSON_PASS')
        require(api._phase4b_cmo_structurer("x")["title"] == BRIEF["title"], 'MVP2B_NORMAL_PHASE4B_FENCED_JSON_PASS')


def test_phase4a_and_phase4b_routes_report_provider_unavailable_with_503():
    with _Env() as e:
        api = e.api
        api.bridge.chat_with_agent = lambda agent_id, prompt: PROVIDER_REPLY_503
        r = e.client.post("/api/phase4a/campaigns", json={"instruction": "BGC rental blog campaign"})
        body = r.get_json()
        require(r.status_code == 503 and body["error"] == "CMO_PROVIDER_UNAVAILABLE"
                and body["message"] == api.CMO_PROVIDER_UNAVAILABLE_MESSAGE, 'MVP2B_PHASE4A_ROUTE_503_PASS')
        require(api.memory_store.list_campaigns() == [], 'MVP2B_PHASE4A_ROUTE_NO_CAMPAIGN_PASS')
        api.bridge.chat_with_agent = lambda agent_id, prompt: "not json"
        r = e.client.post("/api/phase4a/campaigns", json={"instruction": "BGC rental blog campaign 2"})
        require(r.status_code == 400 and r.get_json()["error"] == "CMO_BRIEF_JSON_REQUIRED", 'MVP2B_PHASE4A_ROUTE_INVALID_JSON_400_PASS')
        # Phase 4-B: activate a default template whose keyword matches, so the route reaches the structurer.
        from campaign_operations_store import CampaignOperationsStore
        from campaign_template_selector import KEYWORDS
        from campaign_template_service import CampaignTemplateService
        service = CampaignTemplateService(CampaignOperationsStore(api.memory_store))
        service.seed_default_templates()
        template_id = next(iter(KEYWORDS))
        service.activate(template_id, actor_id='CEO')
        goal = "Plan a campaign: " + KEYWORDS[template_id][0]
        api.bridge.chat_with_agent = lambda agent_id, prompt: PROVIDER_REPLY_503
        r = e.client.post("/api/phase4b/campaigns", json={"instruction": goal})
        require(r.status_code == 503 and r.get_json()["error"] == "CMO_PROVIDER_UNAVAILABLE"
                and r.get_json()["message"] == api.CMO_PROVIDER_UNAVAILABLE_MESSAGE, 'MVP2B_PHASE4B_ROUTE_503_PASS')
        api.bridge.chat_with_agent = lambda agent_id, prompt: "not json"
        r = e.client.post("/api/phase4b/campaigns", json={"instruction": goal})
        require(r.status_code == 400 and r.get_json()["error"] == "CMO_BRIEF_JSON_REQUIRED", 'MVP2B_PHASE4B_ROUTE_INVALID_JSON_400_PASS')
        require(api.memory_store.list_campaigns() == [], 'MVP2B_PHASE4B_ROUTE_NO_CAMPAIGN_PASS')


def test_backoff_policy_constants():
    import gemini_bridge as gb
    require(tuple(gb.PROVIDER_RETRY_BACKOFF_SECONDS) == (2.0, 5.0), 'MVP2B_BACKOFF_POLICY_CONSTANT_PASS')
    require(gb.FAILURE_RETRY_POLICY["PROVIDER_FAILURE"]["max_attempts"] == 3, 'MVP2B_MAX_ATTEMPTS_STILL_3_PASS')


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
