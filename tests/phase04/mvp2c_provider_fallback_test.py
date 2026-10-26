# -*- coding: utf-8 -*-
"""MVP-2C: provider availability fallback. Primary x2 -> configured fallback model once -> final failure.
The fallback model name only comes from GEMINI_FALLBACK_MODEL; tests use a made-up name against a fake client."""
import contextlib
import io
import json
import os
import tempfile
import time as _time
from pathlib import Path
from types import SimpleNamespace

PRIMARY = "gemini-3.6-flash"
FALLBACK = "test-fallback-model"
BRIEF = {
    "title": "BGC Condo Rental Checklist",
    "objective": "Help renters check key items before signing a BGC condo lease",
    "target_audience": {"segment": "Local and international renters"},
    "key_message": "Verify terms before you sign",
    "channels": ["WORDPRESS"],
    "recommended_agent_ids": ["04"],
    "priority": "NORMAL",
}
BLOG_REQUEST = "Create an English blog article about five things to check before renting a condo in BGC in 2026."
ARTICLE = "# BGC Condo Rental Checklist\n\n" + ("Check the lease terms in writing before you sign. " * 40)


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
    script = []          # items: Exception | _Resp
    calls = []           # (model, config)

    def __init__(self, *a, **k):
        self.models = self

    def generate_content(self, model, contents, config):
        _FakeClient.calls.append((model, config))
        step = _FakeClient.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class _TimeShim:
    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)

    def __getattr__(self, name):
        return getattr(_time, name)


class _Env:
    def __init__(self, fallback=FALLBACK):
        self.fallback = fallback

    def __enter__(self):
        os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
        import api
        import gemini_bridge as gb
        from memory_store import MemoryStore
        self.api, self.gb = api, gb
        self.td = tempfile.TemporaryDirectory()
        self.saved = (gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode, api.memory_store)
        self.saved_env = os.environ.get("GEMINI_FALLBACK_MODEL")
        if self.fallback is None:
            os.environ.pop("GEMINI_FALLBACK_MODEL", None)
        else:
            os.environ["GEMINI_FALLBACK_MODEL"] = self.fallback
        self.shim = _TimeShim()
        gb.genai.Client = _FakeClient
        gb.time = self.shim
        gb.shared_memory.add_log = lambda **kw: None
        gb.set_operational_mode = lambda *a, **k: None
        api.memory_store = MemoryStore(str(Path(self.td.name) / "c.db"))
        self.client = api.app.test_client()
        _FakeClient.script, _FakeClient.calls = [], []
        self.log = io.StringIO()
        return self

    def __exit__(self, *exc):
        gb, api = self.gb, self.api
        gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode, api.memory_store = self.saved
        if self.saved_env is None:
            os.environ.pop("GEMINI_FALLBACK_MODEL", None)
        else:
            os.environ["GEMINI_FALLBACK_MODEL"] = self.saved_env
        try:
            self.td.cleanup()
        except Exception:
            pass
        return False

    def chat(self, agent="01", text=BLOG_REQUEST):
        with contextlib.redirect_stdout(self.log):
            r = self.client.post("/api/chat", json={"agent_id": agent, "message": text})
        return r.status_code, r.get_json()

    def direct(self, agent, message):
        bridge = self.gb.GeminiAgentBridge()
        with contextlib.redirect_stdout(self.log):
            return bridge.chat_with_agent(agent, message)

    def models(self):
        return [m for m, _ in _FakeClient.calls]


def _503():
    return Exception("503 Service Unavailable")


def _brief_resp():
    return _Resp(_wrapped(json.dumps(BRIEF)))


def test_A_primary_success_never_calls_fallback():
    with _Env() as e:
        _FakeClient.script = [_brief_resp()]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2C_A_BRIEF_PREPARED_PASS')
        require(e.models() == [PRIMARY] and e.shim.sleeps == [], 'MVP2C_A_PRIMARY_ONLY_NO_FALLBACK_PASS')
        out = e.log.getvalue()
        require("[PROVIDER_PRIMARY] agent=01 provider=gemini model=%s attempt=1" % PRIMARY in out
                and "[PROVIDER_FALLBACK]" not in out
                and "fallback_used=NO" in out and "final_model=%s" % PRIMARY in out and "latency=" in out,
                'MVP2C_A_LOG_FIELDS_PASS')


def test_B_primary_503_then_primary_success_no_fallback():
    with _Env() as e:
        _FakeClient.script = [_503(), _brief_resp()]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2C_B_BRIEF_PREPARED_PASS')
        require(e.models() == [PRIMARY, PRIMARY] and e.shim.sleeps == [2.0], 'MVP2C_B_RETRY_PRIMARY_2S_NO_FALLBACK_PASS')
        require("[PROVIDER_FALLBACK]" not in e.log.getvalue(), 'MVP2C_B_NO_FALLBACK_LOG_PASS')


def test_C_primary_503_x2_then_fallback_success():
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _brief_resp()]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2C_C_BRIEF_PREPARED_VIA_FALLBACK_PASS')
        require(e.models() == [PRIMARY, PRIMARY, FALLBACK], 'MVP2C_C_FALLBACK_CALLED_ONCE_AFTER_TWO_PRIMARY_PASS')
        require(e.shim.sleeps == [2.0], 'MVP2C_C_ONLY_2S_BACKOFF_NO_WAIT_BEFORE_FALLBACK_PASS')
        out = e.log.getvalue()
        require("[PROVIDER_FALLBACK] agent=01 from_provider=gemini to_provider=gemini primary_model=%s fallback_model=%s reason=GEMINI_SERVICE_UNAVAILABLE attempt=3"
                % (PRIMARY, FALLBACK) in out, 'MVP2C_C_FALLBACK_LOG_PASS')
        require("fallback_used=YES" in out and "final_model=%s" % FALLBACK in out and "primary_attempts=2" in out,
                'MVP2C_C_RESULT_LOG_PASS')
        require(len(e.api.memory_store.list_campaigns()) == 1, 'MVP2C_C_EXACTLY_ONE_CAMPAIGN_PASS')
        with e.api.memory_store._connect() as conn:
            tasks = conn.execute("SELECT COUNT(*) FROM marketing_tasks").fetchone()[0]
        require(tasks == 0, 'MVP2C_C_NO_TASKS_BEFORE_HUMAN_START_PASS')
        # same request again: idempotent, still one campaign, no new provider call needed
        _FakeClient.script = []
        before = len(_FakeClient.calls)
        status, body2 = e.chat()
        require(body2["campaign"]["campaign_id"] == body["campaign"]["campaign_id"] and len(_FakeClient.calls) == before
                and len(e.api.memory_store.list_campaigns()) == 1, 'MVP2C_C_NO_DUPLICATE_CAMPAIGN_ON_REPEAT_PASS')


def test_D_primary_503_x2_then_fallback_503_is_provider_unavailable():
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _503()]
        status, body = e.chat()
        require(body["campaign"] is None and body["reply"] == e.api.CMO_PROVIDER_UNAVAILABLE_MESSAGE, 'MVP2C_D_PROVIDER_UNAVAILABLE_MESSAGE_PASS')
        require(e.models() == [PRIMARY, PRIMARY, FALLBACK], 'MVP2C_D_MAX_THREE_ATTEMPTS_PASS')
        require(e.api.memory_store.list_campaigns() == [], 'MVP2C_D_NO_CAMPAIGN_PASS')
        out = e.log.getvalue()
        require("ok=NO" in out and "fallback_used=YES" in out and "final_model=%s" % FALLBACK in out, 'MVP2C_D_RESULT_LOG_PASS')
        try:
            e.api._mvp2_blog_structurer("x")
        except Exception:
            pass


def test_E_invalid_json_never_triggers_fallback():
    with _Env() as e:
        _FakeClient.script = [_Resp(_wrapped("Sure! no json here.")), _Resp(_wrapped("still not json"))]
        status, body = e.chat()
        require(body["campaign"] is None and "CMO_BRIEF_JSON_REQUIRED" in body["reply"], 'MVP2C_E_STRUCTURED_ERROR_KEPT_PASS')
        require(FALLBACK not in e.models() and "[PROVIDER_FALLBACK]" not in e.log.getvalue(), 'MVP2C_E_NO_FALLBACK_PASS')


def test_F_auth_and_invalid_request_never_fall_back_or_wait():
    for message in ("401 UNAUTHENTICATED: API key not valid", "403 PERMISSION_DENIED", "400 INVALID_ARGUMENT: bad"):
        with _Env() as e:
            _FakeClient.script = [Exception(message), Exception(message), Exception(message)]
            e.chat()
            require(e.models() == [PRIMARY] and e.shim.sleeps == [] and "[PROVIDER_FALLBACK]" not in e.log.getvalue(),
                    'MVP2C_F_%s_NO_FALLBACK_NO_WAIT_PASS' % message[:3])


def test_timeouts_and_network_errors_retry_primary_but_do_not_fall_back():
    with _Env() as e:
        _FakeClient.script = [Exception("504 Deadline exceeded timeout"), Exception("timed out"), _brief_resp()]
        e.chat()
        require(e.models() == [PRIMARY, PRIMARY, PRIMARY] and e.shim.sleeps == [2.0, 5.0], 'MVP2C_TIMEOUT_STAYS_ON_PRIMARY_PASS')


def test_rate_limit_is_fallback_eligible():
    with _Env() as e:
        _FakeClient.script = [Exception("429 RESOURCE_EXHAUSTED quota rate limit"), Exception("429 RESOURCE_EXHAUSTED quota rate limit"), _brief_resp()]
        status, body = e.chat()
        require(e.models() == [PRIMARY, PRIMARY, FALLBACK] and (body.get("campaign") or {}).get("status") == "WAITING_APPROVAL",
                'MVP2C_RATE_LIMIT_FALLBACK_PASS')
        require("reason=GEMINI_RATE_LIMITED" in e.log.getvalue(), 'MVP2C_RATE_LIMIT_REASON_LOG_PASS')


def test_fallback_disabled_when_not_configured_or_invalid():
    for value in (None, "", PRIMARY, "bad model name!", "x" * 200):
        with _Env(fallback=value) as e:
            _FakeClient.script = [_503(), _503(), _brief_resp()]
            status, body = e.chat()
            require(e.models() == [PRIMARY, PRIMARY, PRIMARY] and e.shim.sleeps == [2.0, 5.0]
                    and (body.get("campaign") or {}).get("status") == "WAITING_APPROVAL",
                    'MVP2C_DISABLED_%s_BEHAVES_LIKE_MVP2B_PASS' % ("UNSET" if not value else ("SAME" if value == PRIMARY else "INVALID")))
            if value is None:
                require("[PROVIDER_FALLBACK_SKIPPED]" in e.log.getvalue() and "reason=NOT_CONFIGURED" in e.log.getvalue(),
                        'MVP2C_SKIPPED_LOG_WHEN_NOT_CONFIGURED_PASS')


def test_G_agent04_long_form_uses_the_same_fallback_and_stays_plain_text():
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _Resp(ARTICLE)]
        out = e.direct("04", "write the blog article")
        require(out == ARTICLE.strip() and e.models() == [PRIMARY, PRIMARY, FALLBACK], 'MVP2C_G_AGENT04_FALLBACK_PASS')
        cfg = _FakeClient.calls[-1][1]
        require(not getattr(cfg, "response_mime_type", None) and cfg.max_output_tokens == 8192,
                'MVP2C_G_AGENT04_LONG_FORM_CONTRACT_KEPT_PASS')
        _FakeClient.script, _FakeClient.calls = [_503(), _503(), _503()], []
        out = e.direct("04", "write the blog article")
        require(out.startswith("[PROVIDER_FAILURE]") and len(_FakeClient.calls) == 3, 'MVP2C_G_AGENT04_EXHAUSTED_PASS')


def test_H_agent09_qa_keeps_structured_schema_on_fallback():
    qa = {"decision": "PASS", "reason": "ok", "responsible_task_keys": []}
    with _Env() as e:
        _FakeClient.script = [_503(), _503(), _Resp(_wrapped(json.dumps(qa)))]
        out = e.direct("09", "review this content")
        require(json.loads(out)["decision"] == "PASS" and e.models() == [PRIMARY, PRIMARY, FALLBACK], 'MVP2C_H_AGENT09_FALLBACK_PASS')
        primary_cfg, fallback_cfg = _FakeClient.calls[0][1], _FakeClient.calls[-1][1]
        require(fallback_cfg.response_mime_type == "application/json"
                and fallback_cfg.response_json_schema == primary_cfg.response_json_schema
                and fallback_cfg.temperature == primary_cfg.temperature, 'MVP2C_H_AGENT09_SCHEMA_UNCHANGED_PASS')


def test_phase4a_full_flow_survives_a_primary_outage_via_fallback():
    """Start Campaign path: Agent 04 + Agent 09 tasks both succeed through the fallback model; no duplicate tasks."""
    with _Env() as e:
        _FakeClient.script = [_brief_resp()]
        status, body = e.chat()
        cid = body["campaign"]["campaign_id"]
        qa = {"decision": "PASS", "reason": "ok", "responsible_task_keys": []}
        _FakeClient.script = [_503(), _503(), _Resp(ARTICLE),            # Agent 04: primary x2 -> fallback
                              _503(), _503(), _Resp(_wrapped(json.dumps(qa)))]  # Agent 09 likewise
        with contextlib.redirect_stdout(e.log):
            for step in ("brief-approve", "start", "run", "run", "qa/process"):
                r = e.client.post("/api/phase4a/campaigns/%s/%s" % (cid, step), json={})
                require(r.status_code == 200, 'MVP2C_FLOW_%s_200_PASS' % step.replace("/", "_"))
        snap = e.client.get("/api/phase4a/campaigns/%s/operations" % cid).get_json()["operations"]
        statuses = {t["assigned_agent_id"]: t["status"] for t in snap["tasks"]}
        require(statuses == {"04": "DONE", "09": "DONE"} and len(snap["tasks"]) == 2
                and snap["operation"]["status"] == "WAITING_FINAL_APPROVAL", 'MVP2C_FLOW_TASKS_DONE_NO_DUPLICATES_PASS')
        require(snap["mock_publish"]["delivery_status"] == "NOT_STARTED", 'MVP2C_FLOW_EXTERNAL_PUBLISH_OFF_PASS')


def test_policy_constants_and_metrics():
    import gemini_bridge as gb
    require(gb.PROVIDER_PRIMARY_ATTEMPTS_BEFORE_FALLBACK == 2 and tuple(gb.PROVIDER_RETRY_BACKOFF_SECONDS) == (2.0, 5.0),
            'MVP2C_POLICY_CONSTANTS_PASS')
    require(gb.PROVIDER_FALLBACK_ELIGIBLE_CODES == {"GEMINI_SERVICE_UNAVAILABLE", "GEMINI_RATE_LIMITED"}, 'MVP2C_ELIGIBLE_CODES_PASS')
    require(gb.FAILURE_RETRY_POLICY["PROVIDER_FAILURE"]["max_attempts"] == 3, 'MVP2C_MAX_PROVIDER_ATTEMPTS_3_PASS')
    with _Env() as e:
        bridge = e.gb.GeminiAgentBridge()
        _FakeClient.script = [_503(), _503(), _Resp(ARTICLE)]
        client = _FakeClient()
        with contextlib.redirect_stdout(e.log):
            result = bridge._generate_content_with_provider_retry(client, PRIMARY, "x", SimpleNamespace(), agent_id="04")
        require(result["ok"] and result["model"] == FALLBACK and result["fallback_used"] and result["primary_attempts"] == 2
                and result["attempts"] == 3, 'MVP2C_RESULT_OBSERVABILITY_FIELDS_PASS')
        require(bridge.provider_metrics.get("fallback_calls") == 1 and bridge.provider_metrics.get("fallback_successes") == 1,
                'MVP2C_FALLBACK_METRICS_PASS')


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
