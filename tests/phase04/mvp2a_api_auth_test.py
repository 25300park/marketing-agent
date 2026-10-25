# -*- coding: utf-8 -*-
"""MVP-2A: /api/* must require the existing Marketing login session (JSON 401, no redirect)."""
import os
import re
import tempfile
from pathlib import Path


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _api():
    os.environ.setdefault("GEMINI_API_KEY", "dummy-not-real")
    import api
    return api


def _url(rule):
    return re.sub(r"<[^>]+>", "x", rule)


def _api_rules(api):
    rows = []
    for rule in api.app.url_map.iter_rules():
        if rule.rule == "/api" or rule.rule.startswith("/api/"):
            methods = sorted(m for m in rule.methods if m not in ("HEAD", "OPTIONS"))
            rows.append((rule.rule, methods))
    return rows


def test_every_api_route_returns_json_401_when_anonymous():
    api = _api()
    anon = api.app.test_client(marketing_anonymous=True)
    rules = _api_rules(api)
    require(len(rules) >= 300, 'MVP2A_INVENTORY_API_ROUTES_FOUND_%d' % len(rules))
    bad = []
    for rule, methods in rules:
        for method in methods:
            resp = anon.open(_url(rule), method=method, json={} if method != "GET" else None)
            body = resp.get_json(silent=True) or {}
            ok = (
                resp.status_code == 401
                and resp.mimetype == "application/json"
                and body.get("ok") is False
                and (body.get("error") or {}).get("code") == "AUTH_REQUIRED"
                and "Location" not in resp.headers
            )
            if not ok:
                bad.append((method, rule, resp.status_code))
    require(not bad, 'MVP2A_ALL_API_ROUTES_REQUIRE_SESSION_PASS')
    if bad:
        raise AssertionError(bad[:5])


def test_chat_and_campaigns_unauthenticated_401():
    api = _api()
    anon = api.app.test_client(marketing_anonymous=True)
    r = anon.post("/api/chat", json={"agent_id": "01", "message": "hello world"})
    require(r.status_code == 401 and r.get_json()["error"]["code"] == "AUTH_REQUIRED", 'MVP2A_UNAUTH_CHAT_401_PASS')
    for path in ("/api/campaigns", "/api/dashboard", "/api/phase4a/action-required", "/api/campaign-dashboard"):
        r = anon.get(path)
        require(r.status_code == 401, 'MVP2A_UNAUTH_%s_401_PASS' % path.strip('/').replace('/', '_'))
    r = anon.patch("/api/tasks/x/status", json={"status": "DONE"})
    require(r.status_code == 401, 'MVP2A_UNAUTH_TASK_MUTATION_401_PASS')


def test_public_and_platform_routes_not_blocked():
    api = _api()
    anon = api.app.test_client(marketing_anonymous=True)
    for path in ("/health/live", "/health/ready"):
        r = anon.get(path)
        require(r.status_code != 401, 'MVP2A_PUBLIC_%s_NOT_BLOCKED_PASS' % path.strip('/').replace('/', '_'))
    r = anon.get("/login")
    require(r.status_code in (200, 503), 'MVP2A_PUBLIC_LOGIN_PAGE_PASS')
    r = anon.get("/")
    require(r.status_code == 302 and "/login" in r.headers.get("Location", ""), 'MVP2A_ROOT_REDIRECTS_TO_LOGIN_PASS')
    r = anon.get("/assets/css/app.css")
    require(r.status_code == 200, 'MVP2A_PUBLIC_STATIC_ASSETS_PASS')


def test_authenticated_behaviour_unchanged():
    from memory_store import MemoryStore
    api = _api()
    original_store = api.memory_store
    original_chat = api.bridge.chat_with_agent
    with tempfile.TemporaryDirectory() as td:
        api.memory_store = MemoryStore(str(Path(td) / "auth.db"))
        api.bridge.chat_with_agent = lambda agent_id, message: "ok:" + agent_id
        try:
            client = api.app.test_client()  # authenticated by default
            r = client.post("/api/chat", json={"agent_id": "04", "message": "hello"})
            require(r.status_code == 200 and r.get_json()["reply"] == "ok:04", 'MVP2A_AUTH_CHAT_REGRESSION_PASS')
            r = client.post("/api/chat", json={"agent_id": "01", "message": ""})
            require(r.status_code == 400, 'MVP2A_AUTH_CHAT_VALIDATION_UNCHANGED_PASS')
            r = client.get("/api/campaigns")
            require(r.status_code == 200 and r.get_json()["ok"] is True, 'MVP2A_AUTH_CAMPAIGNS_PASS')
        finally:
            api.memory_store = original_store
            api.bridge.chat_with_agent = original_chat


def test_real_login_session_flow():
    from memory_store import MemoryStore
    api = _api()
    original_store = api.memory_store
    old_env = {k: os.environ.get(k) for k in ("MARKETING_ADMIN_USERNAME", "MARKETING_ADMIN_PASSWORD", "MARKETING_SESSION_SECRET")}
    old_secret = api.app.secret_key
    os.environ["MARKETING_ADMIN_USERNAME"] = "u"
    os.environ["MARKETING_ADMIN_PASSWORD"] = "p"
    os.environ["MARKETING_SESSION_SECRET"] = "s"
    api.app.secret_key = "s"
    with tempfile.TemporaryDirectory() as td:
        api.memory_store = MemoryStore(str(Path(td) / "login.db"))
        try:
            c = api.app.test_client(marketing_anonymous=True)
            https = {"base_url": "https://localhost"}
            require(c.get("/api/campaigns", **https).status_code == 401, 'MVP2A_BEFORE_LOGIN_401_PASS')
            bad = c.post("/login", data={"username": "u", "password": "wrong"}, **https)
            require(bad.status_code == 401, 'MVP2A_BAD_LOGIN_REJECTED_PASS')
            require(c.get("/api/campaigns", **https).status_code == 401, 'MVP2A_BAD_LOGIN_STILL_401_PASS')
            good = c.post("/login", data={"username": "u", "password": "p"}, **https)
            require(good.status_code == 302, 'MVP2A_LOGIN_OK_PASS')
            require(c.get("/api/campaigns", **https).status_code == 200, 'MVP2A_AFTER_LOGIN_200_PASS')
            c.post("/logout", **https)
            require(c.get("/api/campaigns", **https).status_code == 401, 'MVP2A_AFTER_LOGOUT_401_PASS')
        finally:
            api.memory_store = original_store
            api.app.secret_key = old_secret
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
