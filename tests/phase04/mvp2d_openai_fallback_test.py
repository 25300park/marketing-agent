# -*- coding: utf-8 -*-
"""MVP-2D: OpenAI cross-provider fallback (synthetic: fake Gemini client + fake OpenAI adapter / injected HTTP).
No real network call, no real key. Model names below are made up."""
import contextlib
import io
import json
import os
import tempfile
import time as _time
from pathlib import Path
from types import SimpleNamespace

PRIMARY = "gemini-3.6-flash"
OPENAI_MODEL = "test-openai-model"
CHAIN = "gemini:%s,openai:%s" % (PRIMARY, OPENAI_MODEL)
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
QA = {"decision": "PASS", "reason": "ok", "responsible_task_keys": []}
FAKE_KEY = "sk-test-SECRET1234567890"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _wrapped(user_response):
    return json.dumps({"user_response": user_response,
                       "memory": {"summary": "s", "facts": [], "decisions": [], "handoff": ""}})


class _GResp:
    def __init__(self, text):
        self.text = text
        self.candidates = [SimpleNamespace(finish_reason="FinishReason.STOP")]
        self.usage_metadata = SimpleNamespace(prompt_token_count=5, candidates_token_count=10, thoughts_token_count=0)


class _FakeGeminiClient:
    script, calls = [], []

    def __init__(self, *a, **k):
        self.models = self

    def generate_content(self, model, contents, config):
        _FakeGeminiClient.calls.append(model)
        step = _FakeGeminiClient.script.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


class _FakeOpenAI:
    """Stands in for provider_adapters.OpenAIAdapter."""
    script, calls, configured = [], [], True

    def __init__(self, *a, **k):
        pass

    def is_configured(self):
        return _FakeOpenAI.configured

    def generate(self, model, system_prompt, user_prompt, temperature, max_output_tokens,
                 response_schema=None, timeout_s=None):
        from provider_adapters import ProviderResult
        _FakeOpenAI.calls.append({"model": model, "system": system_prompt, "user": user_prompt,
                                  "temperature": temperature, "max": max_output_tokens,
                                  "schema": response_schema, "timeout": timeout_s})
        step = _FakeOpenAI.script.pop(0)
        if isinstance(step, Exception):
            raise step
        text, finish = step if isinstance(step, tuple) else (step, "STOP")
        return ProviderResult(ok=True, text=text, finish_reason=finish, usage={"input": 7, "output": 11, "reasoning": 0},
                              provider="openai", model=model, latency_s=0.01, native_finish_reason=finish)


class _TimeShim:
    def __init__(self):
        self.sleeps = []

    def sleep(self, seconds):
        self.sleeps.append(seconds)

    def __getattr__(self, name):
        return getattr(_time, name)


def _g503():
    return Exception("503 Service Unavailable")


def _o503():
    from provider_adapters import ProviderError
    return ProviderError("UNAVAILABLE", retryable=True, http_status=503, provider="openai", model=OPENAI_MODEL,
                         message="OPENAI_SERVICE_UNAVAILABLE")


class _Env:
    def __init__(self, chain=CHAIN, legacy=None, openai_configured=True):
        self.chain, self.legacy, self.openai_configured = chain, legacy, openai_configured

    def __enter__(self):
        os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
        import api
        import gemini_bridge as gb
        from memory_store import MemoryStore
        self.api, self.gb = api, gb
        self.td = tempfile.TemporaryDirectory()
        self.saved = (gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode,
                      api.memory_store, gb.OpenAIAdapter)
        self.saved_env = {k: os.environ.get(k) for k in ("MARKETING_PROVIDER_CHAIN", "GEMINI_FALLBACK_MODEL", "OPENAI_API_KEY")}
        for key, value in (("MARKETING_PROVIDER_CHAIN", self.chain), ("GEMINI_FALLBACK_MODEL", self.legacy)):
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        os.environ.pop("OPENAI_API_KEY", None)
        self.shim = _TimeShim()
        gb.genai.Client = _FakeGeminiClient
        gb.OpenAIAdapter = _FakeOpenAI
        gb.time = self.shim
        gb.shared_memory.add_log = lambda **kw: None
        gb.set_operational_mode = lambda *a, **k: None
        api.memory_store = MemoryStore(str(Path(self.td.name) / "d.db"))
        self.client = api.app.test_client()
        _FakeGeminiClient.script, _FakeGeminiClient.calls = [], []
        _FakeOpenAI.script, _FakeOpenAI.calls, _FakeOpenAI.configured = [], [], self.openai_configured
        self.log = io.StringIO()
        return self

    def __exit__(self, *exc):
        gb, api = self.gb, self.api
        (gb.genai.Client, gb.time, gb.shared_memory.add_log, gb.set_operational_mode,
         api.memory_store, gb.OpenAIAdapter) = self.saved
        for key, value in self.saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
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
        with contextlib.redirect_stdout(self.log):
            return self.gb.GeminiAgentBridge().chat_with_agent(agent, message)


def _brief_text():
    return _wrapped(json.dumps(BRIEF))


# ----------------------------------------------------------------------------------- chain scenarios
def test_A_gemini_primary_success_never_calls_openai():
    with _Env() as e:
        _FakeGeminiClient.script = [_GResp(_brief_text())]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2D_A_BRIEF_PREPARED_PASS')
        require(len(_FakeGeminiClient.calls) == 1 and _FakeOpenAI.calls == [], 'MVP2D_A_OPENAI_CALLS_0_PASS')
        out = e.log.getvalue()
        require("[PROVIDER_PRIMARY] agent=01 provider=gemini model=%s attempt=1" % PRIMARY in out
                and "[PROVIDER_RESULT] agent=01 ok=YES provider=gemini model=%s" % PRIMARY in out
                and "fallback_used=NO" in out and "latency=" in out, 'MVP2D_A_LOG_FIELDS_PASS')


def test_B_gemini_503_then_gemini_success_attempts_2_no_openai():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _GResp(_brief_text())]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2D_B_BRIEF_PREPARED_PASS')
        require(len(_FakeGeminiClient.calls) == 2 and _FakeOpenAI.calls == [] and e.shim.sleeps == [2.0], 'MVP2D_B_TWO_ATTEMPTS_OPENAI_0_PASS')
        require("attempts=2" in e.log.getvalue(), 'MVP2D_B_ATTEMPTS_LOG_PASS')


def test_C_gemini_503_x2_then_openai_success_three_attempts():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [_brief_text()]
        status, body = e.chat()
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2D_C_WORKFLOW_SUCCESS_PASS')
        require(len(_FakeGeminiClient.calls) == 2 and len(_FakeOpenAI.calls) == 1, 'MVP2D_C_TOTAL_ATTEMPTS_3_PASS')
        require(e.shim.sleeps == [2.0], 'MVP2D_C_ONLY_2S_BACKOFF_PASS')
        out = e.log.getvalue()
        require("[PROVIDER_FALLBACK] agent=01 from_provider=gemini to_provider=openai" in out
                and "reason=GEMINI_SERVICE_UNAVAILABLE attempt=3" in out, 'MVP2D_C_FALLBACK_LOG_PASS')
        require("[PROVIDER_RESULT] agent=01 ok=YES provider=openai model=%s" % OPENAI_MODEL in out
                and "fallback_used=YES" in out and "attempts=3" in out, 'MVP2D_C_RESULT_LOG_PASS')
        require(len(e.api.memory_store.list_campaigns()) == 1, 'MVP2D_C_ONE_CAMPAIGN_PASS')


def test_D_gemini_503_x2_then_openai_unavailable_is_provider_unavailable():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [_o503()]
        status, body = e.chat()
        require(body["campaign"] is None and body["reply"] == e.api.CMO_PROVIDER_UNAVAILABLE_MESSAGE, 'MVP2D_D_PROVIDER_UNAVAILABLE_PASS')
        require(len(_FakeGeminiClient.calls) == 2 and len(_FakeOpenAI.calls) == 1, 'MVP2D_D_TOTAL_ATTEMPTS_3_PASS')
        require(e.api.memory_store.list_campaigns() == [], 'MVP2D_D_NO_CAMPAIGN_PASS')
        require("ok=NO provider=openai" in e.log.getvalue(), 'MVP2D_D_RESULT_LOG_PASS')


def test_E_invalid_json_from_gemini_never_calls_openai():
    with _Env() as e:
        _FakeGeminiClient.script = [_GResp(_wrapped("Sure! no json.")), _GResp(_wrapped("still no json"))]
        status, body = e.chat()
        require("CMO_BRIEF_JSON_REQUIRED" in body["reply"] and body["campaign"] is None, 'MVP2D_E_STRUCTURED_ERROR_KEPT_PASS')
        require(_FakeOpenAI.calls == [] and "[PROVIDER_FALLBACK]" not in e.log.getvalue(), 'MVP2D_E_OPENAI_NOT_CALLED_PASS')


def test_F_auth_invalid_and_notfound_errors_never_call_openai():
    for message in ("401 UNAUTHENTICATED: API key not valid", "403 PERMISSION_DENIED", "400 INVALID_ARGUMENT: bad",
                    "404 model not found"):
        with _Env() as e:
            _FakeGeminiClient.script = [Exception(message)] * 3
            e.chat()
            require(len(_FakeGeminiClient.calls) == 1 and _FakeOpenAI.calls == [] and e.shim.sleeps == [],
                    'MVP2D_F_%s_NO_FALLBACK_PASS' % message[:3])


def test_timeout_and_network_errors_stay_on_gemini():
    with _Env() as e:
        _FakeGeminiClient.script = [Exception("504 Deadline exceeded timeout"), Exception("timed out"), _GResp(_brief_text())]
        e.chat()
        require(len(_FakeGeminiClient.calls) == 3 and _FakeOpenAI.calls == [] and e.shim.sleeps == [2.0, 5.0], 'MVP2D_TIMEOUT_NO_CROSS_PROVIDER_PASS')


def test_rate_limit_capacity_429_is_fallback_eligible():
    with _Env() as e:
        _FakeGeminiClient.script = [Exception("429 RESOURCE_EXHAUSTED rate limit"), Exception("429 RESOURCE_EXHAUSTED rate limit")]
        _FakeOpenAI.script = [_brief_text()]
        status, body = e.chat()
        require(len(_FakeOpenAI.calls) == 1 and (body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2D_RATE_LIMIT_FALLBACK_PASS')
        require("reason=GEMINI_RATE_LIMITED" in e.log.getvalue(), 'MVP2D_RATE_LIMIT_REASON_PASS')


# ----------------------------------------------------------------------------------- agents
def test_G_agent01_cmo_structured_brief_via_openai():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [_brief_text()]
        status, body = e.chat()
        call = _FakeOpenAI.calls[0]
        require((body.get("campaign") or {}).get("status") == "WAITING_APPROVAL", 'MVP2D_G_AGENT01_BRIEF_VIA_OPENAI_PASS')
        require(call["schema"] == e.gb.STRUCTURED_RESPONSE_SCHEMA and call["temperature"] == 0.3 and call["max"] == 2048
                and call["model"] == OPENAI_MODEL and "Chief Marketing Officer" in call["system"], 'MVP2D_G_STRUCTURED_CONTRACT_UNCHANGED_PASS')
        brief = e.api.memory_store.get_latest_campaign_brief(body["campaign"]["campaign_id"], status="READY")
        require(brief["channels"] == ["BLOG"] and brief["constraints"]["recommended_agent_ids"] == ["04"], 'MVP2D_G_SCOPE_STILL_FORCED_PASS')


def test_H_agent04_long_form_via_openai_keeps_plain_text_contract():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [(ARTICLE, "STOP")]
        out = e.direct("04", "write the blog article")
        call = _FakeOpenAI.calls[0]
        require(out == ARTICLE.strip(), 'MVP2D_H_AGENT04_ARTICLE_VIA_OPENAI_PASS')
        require(call["schema"] is None and call["max"] == 8192 and call["temperature"] == 0.7, 'MVP2D_H_LONG_FORM_CONTRACT_PASS')
        _FakeGeminiClient.script, _FakeGeminiClient.calls = [_g503(), _g503()], []
        _FakeOpenAI.script = [("Half an article", "MAX_TOKENS")]
        out = e.direct("04", "write the blog article")
        require(out.startswith("Half an article") and "이어서 작성" in out, 'MVP2D_H_MAX_TOKENS_DETECTED_PASS')


def test_I_agent09_qa_via_openai_keeps_schema_and_never_fabricates_pass():
    with _Env() as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [_wrapped(json.dumps(QA))]
        out = e.direct("09", "review this content")
        call = _FakeOpenAI.calls[0]
        require(json.loads(out)["decision"] == "PASS", 'MVP2D_I_AGENT09_QA_VIA_OPENAI_PASS')
        require(call["schema"] == e.gb.STRUCTURED_RESPONSE_SCHEMA and call["temperature"] == 0.1, 'MVP2D_I_QA_TEMPERATURE_AND_SCHEMA_PASS')
        _FakeGeminiClient.script, _FakeGeminiClient.calls, _FakeOpenAI.calls = [_g503(), _g503()], [], []
        _FakeOpenAI.script = [_o503()]
        out = e.direct("09", "review this content")
        require(out.startswith("[PROVIDER_FAILURE]") and "PASS" not in out, 'MVP2D_I_NO_FABRICATED_PASS_PASS')


def test_J_human_start_flow_completes_under_fallback_with_provenance():
    with _Env() as e:
        _FakeGeminiClient.script = [_GResp(_brief_text())]
        status, body = e.chat()
        cid = body["campaign"]["campaign_id"]
        _FakeGeminiClient.script = [_g503(), _g503(), _g503(), _g503()]          # 04 then 09: two Gemini failures each
        _FakeOpenAI.script = [(ARTICLE, "STOP"), _wrapped(json.dumps(QA))]
        with contextlib.redirect_stdout(e.log):
            for step in ("brief-approve", "start", "run", "run", "qa/process"):
                r = e.client.post("/api/phase4a/campaigns/%s/%s" % (cid, step), json={})
                require(r.status_code == 200, 'MVP2D_J_%s_200_PASS' % step.replace("/", "_"))
        snap = e.client.get("/api/phase4a/campaigns/%s/operations" % cid).get_json()["operations"]
        statuses = {t["assigned_agent_id"]: t["status"] for t in snap["tasks"]}
        require(statuses == {"04": "DONE", "09": "DONE"} and len(snap["tasks"]) == 2
                and snap["operation"]["status"] == "WAITING_FINAL_APPROVAL", 'MVP2D_J_04_THEN_09_DONE_NO_DUPLICATES_PASS')
        require(snap["mock_publish"]["delivery_status"] == "NOT_STARTED", 'MVP2D_J_NO_EXTERNAL_DELIVERY_PASS')
        require(len(_FakeOpenAI.calls) == 2, 'MVP2D_J_OPENAI_USED_ONCE_PER_AGENT_PASS')
        prov = {t["assigned_agent_id"]: t["output"]["structured_result"].get("provenance") for t in snap["tasks"]}
        require(all(p and p["provider"] == "openai" and p["model"] == OPENAI_MODEL and p["fallback_used"] is True
                    for p in prov.values()), 'MVP2D_J_PROVENANCE_RECORDED_IN_TASK_OUTPUT_PASS')
        require(FAKE_KEY not in json.dumps(snap), 'MVP2D_J_NO_SECRET_IN_OUTPUT_PASS')


def test_J2_provider_exhaustion_never_stores_error_text_as_done_work():
    with _Env() as e:
        _FakeGeminiClient.script = [_GResp(_brief_text())]
        status, body = e.chat()
        cid = body["campaign"]["campaign_id"]
        _FakeGeminiClient.script = [_g503(), _g503()] * 3
        _FakeOpenAI.script = [_o503()] * 3
        with contextlib.redirect_stdout(e.log):
            for step in ("brief-approve", "start", "run"):
                e.client.post("/api/phase4a/campaigns/%s/%s" % (cid, step), json={})
        snap = e.client.get("/api/phase4a/campaigns/%s/operations" % cid).get_json()["operations"]
        t04 = [t for t in snap["tasks"] if t["assigned_agent_id"] == "04"][0]
        require(t04["status"] != "DONE" and "structured_result" not in (t04.get("output") or {}), 'MVP2D_J2_PROVIDER_FAILURE_NOT_STORED_AS_RESULT_PASS')


# ----------------------------------------------------------------------------------- config
def test_K_no_chain_config_keeps_gemini_only_and_legacy_behaviour():
    with _Env(chain=None) as e:
        _FakeGeminiClient.script = [_g503(), _g503(), _GResp(_brief_text())]
        status, body = e.chat()
        require(len(_FakeGeminiClient.calls) == 3 and _FakeOpenAI.calls == [] and e.shim.sleeps == [2.0, 5.0], 'MVP2D_K_GEMINI_ONLY_UNCHANGED_PASS')
        require(_FakeGeminiClient.calls == [PRIMARY] * 3, 'MVP2D_K_PRIMARY_MODEL_UNCHANGED_PASS')
    with _Env(chain=None, legacy="legacy-secondary") as e:
        _FakeGeminiClient.script = [_g503(), _g503(), _GResp(_brief_text())]
        e.chat()
        require(_FakeGeminiClient.calls == [PRIMARY, PRIMARY, "legacy-secondary"] and _FakeOpenAI.calls == [], 'MVP2D_K_LEGACY_GEMINI_FALLBACK_STILL_WORKS_PASS')
    with _Env(chain=CHAIN, legacy="legacy-secondary") as e:
        _FakeGeminiClient.script = [_g503(), _g503()]
        _FakeOpenAI.script = [_brief_text()]
        e.chat()
        require(_FakeGeminiClient.calls == [PRIMARY, PRIMARY] and len(_FakeOpenAI.calls) == 1, 'MVP2D_K_CHAIN_GOVERNS_LEGACY_IGNORED_MAX_3_PASS')
    with _Env(chain="gemini:%s" % PRIMARY) as e:
        _FakeGeminiClient.script = [_g503(), _g503(), _GResp(_brief_text())]
        e.chat()
        require(_FakeGeminiClient.calls == [PRIMARY] * 3 and _FakeOpenAI.calls == [], 'MVP2D_K_GEMINI_ONLY_CHAIN_PASS')


def test_openai_key_missing_skips_cross_provider_fallback_without_network():
    with _Env(openai_configured=False) as e:
        _FakeGeminiClient.script = [_g503(), _g503(), _GResp(_brief_text())]
        status, body = e.chat()
        require(_FakeOpenAI.calls == [] and len(_FakeGeminiClient.calls) == 3 and e.shim.sleeps == [2.0, 5.0], 'MVP2D_KEY_MISSING_FALLBACK_SKIPPED_PASS')
        require("[PROVIDER_FALLBACK_SKIPPED]" in e.log.getvalue() and "reason=KEY_NOT_CONFIGURED" in e.log.getvalue(), 'MVP2D_KEY_MISSING_LOG_PASS')


def test_L_malformed_chain_fails_closed_without_any_provider_call():
    bad = ["gemini", "gemini:", ":model", "openai:m", "gemini:m,openai", "gemini:m,openai:m2,gemini:m3",
           "gemini:m,anthropic:x", "gemini:m,gemini:n", "gemini:bad model!", "gemini:m,,openai:n", "gemini:m;openai:n",
           "claude:x", "gemini:m,openai:n,openai:o"]
    from provider_adapters import ProviderChainError, parse_provider_chain
    for value in bad:
        try:
            parse_provider_chain(value)
            raised = False
        except ProviderChainError:
            raised = True
        require(raised, 'MVP2D_L_PARSE_REJECTS_%d_PASS' % bad.index(value))
    for value in (None, "", "   "):
        require(parse_provider_chain(value) is None, 'MVP2D_L_BLANK_MEANS_UNSET_PASS')
    require(parse_provider_chain("Gemini:A.b-1 , OpenAI:x/y_z") == [("gemini", "A.b-1"), ("openai", "x/y_z")], 'MVP2D_L_VALID_FORM_PASS')
    for value in bad[:6]:
        with _Env(chain=value) as e:
            _FakeGeminiClient.script = [_GResp(_brief_text())] * 3
            _FakeOpenAI.script = [_brief_text()] * 3
            status, body = e.chat()
            require(_FakeGeminiClient.calls == [] and _FakeOpenAI.calls == [], 'MVP2D_L_NO_PROVIDER_CALL_%d_PASS' % bad.index(value))
            require(body["campaign"] is None and body["reply"] == e.api.CMO_PROVIDER_UNAVAILABLE_MESSAGE
                    and "[PROVIDER_CHAIN_INVALID]" in e.log.getvalue(), 'MVP2D_L_FAIL_CLOSED_MESSAGE_%d_PASS' % bad.index(value))


# ----------------------------------------------------------------------------------- OpenAI adapter (injected HTTP)
class _HttpResp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


def _ok_body(text="hello", finish="stop", reasoning=3, refusal=None):
    return {"model": "returned-model-id", "choices": [{"finish_reason": finish, "message": {"content": text, "refusal": refusal}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 9, "completion_tokens_details": {"reasoning_tokens": reasoning}}}


def _adapter(responder, key=FAKE_KEY):
    from provider_adapters import OpenAIAdapter
    calls = []

    def post(url, headers=None, json=None, timeout=None, allow_redirects=None):
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout, "allow_redirects": allow_redirects})
        out = responder(len(calls))
        if isinstance(out, Exception):
            raise out
        return out

    return OpenAIAdapter(api_key=key, http_post=post), calls


def _walk_objects(node):
    if isinstance(node, dict):
        if node.get("type") == "object" or "properties" in node:
            yield node
        for value in node.values():
            yield from _walk_objects(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_objects(item)


def test_openai_adapter_request_mapping_and_result_normalization():
    import gemini_bridge as gb
    adapter, calls = _adapter(lambda n: _HttpResp(200, _ok_body('{"user_response":"x"}')))
    result = adapter.generate(OPENAI_MODEL, "SYS", "USER", 0.1, 2048, response_schema=gb.STRUCTURED_RESPONSE_SCHEMA, timeout_s=33)
    sent = calls[0]
    payload = sent["json"]
    require(payload["model"] == OPENAI_MODEL and payload["messages"] == [{"role": "system", "content": "SYS"}, {"role": "user", "content": "USER"}]
            and payload["temperature"] == 0.1 and payload["max_completion_tokens"] == 2048, 'MVP2D_OA_REQUEST_MAPPING_PASS')
    fmt = payload["response_format"]
    require(fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
            and all(o.get("additionalProperties") is False for o in _walk_objects(fmt["json_schema"]["schema"])), 'MVP2D_OA_STRICT_SCHEMA_PASS')
    require("additionalProperties" not in json.dumps(gb.STRUCTURED_RESPONSE_SCHEMA), 'MVP2D_OA_SOURCE_SCHEMA_NOT_MUTATED_PASS')
    require(sent["url"] == "https://api.openai.com/v1/chat/completions" and sent["timeout"] == 33.0
            and sent["allow_redirects"] is False and sent["headers"]["Authorization"] == "Bearer " + FAKE_KEY, 'MVP2D_OA_TRANSPORT_SETTINGS_PASS')
    require(result.ok and result.text == '{"user_response":"x"}' and result.finish_reason == "STOP" and result.provider == "openai"
            and result.usage == {"input": 20, "output": 9, "reasoning": 3} and result.latency_s >= 0, 'MVP2D_OA_RESULT_NORMALIZED_PASS')
    for native, expected, refusal in (("length", "MAX_TOKENS", None), ("content_filter", "SAFETY", None), ("stop", "SAFETY", "no"), ("tool_calls", "OTHER", None)):
        adapter, _ = _adapter(lambda n, nat=native, ref=refusal: _HttpResp(200, _ok_body("t", nat, refusal=ref)))
        require(adapter.generate(OPENAI_MODEL, None, "u", 0.5, 10).finish_reason == expected, 'MVP2D_OA_FINISH_%s_%s_PASS' % (native, expected))
    adapter, calls = _adapter(lambda n: _HttpResp(200, _ok_body()))
    adapter.generate(OPENAI_MODEL, None, "u", None, None)
    p = calls[0]["json"]
    require("response_format" not in p and "temperature" not in p and "max_completion_tokens" not in p
            and p["messages"] == [{"role": "user", "content": "u"}], 'MVP2D_OA_PLAIN_TEXT_REQUEST_PASS')


def test_openai_adapter_error_classification():
    from provider_adapters import ProviderError

    def err_for(status, body=None, exc=None):
        adapter, calls = _adapter(lambda n: exc if exc else _HttpResp(status, body or {}))
        try:
            adapter.generate(OPENAI_MODEL, None, "u", 0.1, 10)
        except ProviderError as perr:
            return perr
        raise AssertionError("no error raised")

    expectations = [
        (400, "INVALID", False, False), (401, "AUTH", False, False), (403, "AUTH", False, False),
        (404, "MODEL_NOT_FOUND", False, False), (408, "TIMEOUT", True, False),
        (500, "UNAVAILABLE", True, True), (502, "UNAVAILABLE", True, True), (503, "UNAVAILABLE", True, True), (504, "UNAVAILABLE", True, True),
    ]
    for status, code, retryable, availability in expectations:
        perr = err_for(status)
        require((perr.code, perr.retryable, perr.availability, perr.http_status) == (code, retryable, availability, status),
                'MVP2D_OA_HTTP_%d_%s_PASS' % (status, code))
    rate = err_for(429, {"error": {"code": "rate_limit_exceeded"}})
    require((rate.code, rate.retryable, rate.availability) == ("RATE_LIMITED", True, True), 'MVP2D_OA_429_CAPACITY_ELIGIBLE_PASS')
    quota = err_for(429, {"error": {"code": "insufficient_quota"}})
    require((quota.code, quota.retryable, quota.availability) == ("RATE_LIMITED", False, False), 'MVP2D_OA_429_QUOTA_NOT_ELIGIBLE_PASS')

    class Timeout(Exception):
        pass

    class ConnectionError(Exception):
        pass

    require(err_for(0, exc=Timeout("x")).code == "TIMEOUT" and err_for(0, exc=ConnectionError("x")).code == "NETWORK", 'MVP2D_OA_TRANSPORT_ERRORS_PASS')


def test_openai_adapter_never_leaks_key_and_fails_closed():
    from provider_adapters import ProviderError
    leaking = {"error": {"message": "Incorrect API key provided: %s" % FAKE_KEY, "code": "invalid_api_key"}}
    adapter, _ = _adapter(lambda n: _HttpResp(401, leaking))
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
        try:
            adapter.generate(OPENAI_MODEL, None, "u", 0.1, 10)
        except ProviderError as perr:
            text = str(perr) + perr.message + repr(perr.__dict__)
    require(FAKE_KEY not in text and "SECRET1234567890" not in text and FAKE_KEY not in captured.getvalue(), 'MVP2D_OA_KEY_NOT_IN_ERRORS_OR_LOGS_PASS')
    invalid = {"error": {"code": "bad_%s" % FAKE_KEY}}
    adapter, _ = _adapter(lambda n: _HttpResp(400, invalid))
    try:
        adapter.generate(OPENAI_MODEL, None, "u", 0.1, 10)
    except ProviderError as perr:
        require("SECRET1234567890" not in perr.message, 'MVP2D_OA_KEY_REDACTED_IN_INVALID_PASS')
    adapter, calls = _adapter(lambda n: _HttpResp(200, _ok_body()), key="")
    os.environ.pop("OPENAI_API_KEY", None)
    try:
        adapter.generate(OPENAI_MODEL, None, "u", 0.1, 10)
        raised = None
    except ProviderError as perr:
        raised = perr
    require(raised is not None and raised.code == "AUTH" and calls == [], 'MVP2D_OA_MISSING_KEY_NO_NETWORK_PASS')
    adapter, calls = _adapter(lambda n: _HttpResp(200, _ok_body()))
    bad_schema = {"type": "object", "properties": {"a": {"type": "string"}, "b": {"type": "string"}}, "required": ["a"]}
    try:
        adapter.generate(OPENAI_MODEL, None, "u", 0.1, 10, response_schema=bad_schema)
        raised = None
    except ProviderError as perr:
        raised = perr
    require(raised is not None and raised.code == "INVALID" and calls == [], 'MVP2D_OA_NON_STRICT_SCHEMA_FAILS_CLOSED_PASS')


def test_gemini_adapter_contract_and_error_mapping():
    import gemini_bridge as gb
    from provider_adapters import GeminiAdapter, ProviderError
    saved = gb.genai.Client
    gb.genai.Client = _FakeGeminiClient
    try:
        _FakeGeminiClient.script, _FakeGeminiClient.calls = [_GResp("text")], []
        result = GeminiAdapter(client=_FakeGeminiClient(), classify=gb.classify_gemini_provider_exception).generate(
            PRIMARY, "SYS", "USER", 0.3, 100)
        require(result.text == "text" and result.finish_reason == "STOP" and result.provider == "gemini" and result.model == PRIMARY
                and result.usage == {"input": 5, "output": 10, "reasoning": 0}, 'MVP2D_GA_RESULT_CONTRACT_PASS')
        for message, code, retryable, availability in (("503 Service Unavailable", "UNAVAILABLE", True, True),
                                                       ("429 Too Many Requests", "RATE_LIMITED", True, True),
                                                       ("401 UNAUTHENTICATED api key", "AUTH", False, False),
                                                       ("400 INVALID_ARGUMENT", "INVALID", False, False)):
            _FakeGeminiClient.script = [Exception(message)]
            try:
                GeminiAdapter(client=_FakeGeminiClient(), classify=gb.classify_gemini_provider_exception).generate(PRIMARY, None, "u", 0.1, 10)
            except ProviderError as perr:
                require((perr.code, perr.retryable, perr.availability) == (code, retryable, availability), 'MVP2D_GA_%s_PASS' % code)
    finally:
        gb.genai.Client = saved


def test_openai_model_specific_options_only_for_gpt_6_luna():
    for model, expected in (("gpt-6-luna", "none"), ("gpt-6-luna-2026-09-01", "none"),
                            ("gpt-4.1", None), ("gpt-6-lunar", None), ("my-gpt-6-luna", None)):
        adapter, calls = _adapter(lambda n: _HttpResp(200, _ok_body()))
        adapter.generate(model, "SYS", "u", 0.3, 10)
        payload = calls[0]["json"]
        require(payload.get("reasoning_effort") == expected and payload["temperature"] == 0.3,
                'MVP2D_OA_REASONING_EFFORT_%s_PASS' % model.replace(".", "_").replace("-", "_").upper())


def test_policy_constants():
    import gemini_bridge as gb
    require(gb.MAX_AVAILABILITY_ATTEMPTS == 3 and gb.PROVIDER_PRIMARY_ATTEMPTS_BEFORE_FALLBACK == 2
            and tuple(gb.PROVIDER_RETRY_BACKOFF_SECONDS) == (2.0, 5.0), 'MVP2D_POLICY_CONSTANTS_PASS')


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
