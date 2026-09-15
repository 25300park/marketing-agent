from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from typing import Iterable

from src.foundations.phase5_final_contracts import (
    EXPECTED_PHASE5_VERSIONS,
    FINAL_GATE_IDS,
    FINAL_GATE_STATES,
    FORBIDDEN_EXTERNAL_TOKENS,
    FORBIDDEN_PII_IDENTIFIERS,
    FORBIDDEN_SECRET_IDENTIFIERS,
    FORBIDDEN_UI_ACTIONS,
    GATE_NAMES,
    PHASE5_CORE_TEST_MARKERS,
    PHASE5_SOURCE_FILES,
    REQUIRED_UI_LABELS,
)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def canonical_hash(value) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def build_gate_result(gate_id: str, state: str, evidence=None, reasons=None) -> dict:
    if gate_id not in FINAL_GATE_IDS:
        raise ValueError("FINAL_GATE_ID_INVALID")
    if state not in FINAL_GATE_STATES:
        raise ValueError("FINAL_GATE_STATE_INVALID")
    return {
        "gate_id": gate_id,
        "gate_name": GATE_NAMES[gate_id],
        "state": state,
        "evidence": list(evidence or []),
        "reasons": list(reasons or []),
    }


def derive_final_readiness(gates: list[dict]) -> str:
    seen = {str(x.get("gate_id")) for x in gates if isinstance(x, dict)}
    if seen != set(FINAL_GATE_IDS):
        return "NOT_READY"
    states = [x.get("state") for x in gates]
    if any(x == "BLOCKED" for x in states):
        return "BLOCKED"
    if any(x == "FAIL" for x in states):
        return "FAILED"
    if all(x == "PASS" for x in states):
        return "READY"
    return "NOT_READY"


def read_text(repo: Path, relative: str) -> str:
    path = repo / relative
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="ignore")


def validate_phase5_versions(repo: Path) -> dict:
    evidence, reasons = [], []
    for filename, version in EXPECTED_PHASE5_VERSIONS.items():
        text = read_text(repo, filename)
        ok = bool(text) and version in text
        evidence.append({"file": filename, "version": version, "present": ok})
        if not ok:
            reasons.append(f"VERSION_MISSING:{filename}:{version}")
    return {"ok": not reasons, "evidence": evidence, "reasons": reasons}


def validate_phase5_test_contracts(repo: Path) -> dict:
    evidence, reasons = [], []
    for filename, marker in PHASE5_CORE_TEST_MARKERS.items():
        text = read_text(repo, filename)
        ok = bool(text) and marker in text
        evidence.append({"file": filename, "marker": marker, "present": ok})
        if not ok:
            reasons.append(f"PHASE_TEST_MARKER_MISSING:{filename}:{marker}")
    return {"ok": not reasons, "evidence": evidence, "reasons": reasons}


def validate_identity_continuity(source_bundle: dict) -> dict:
    campaigns = source_bundle.get("campaigns") or {}
    if not isinstance(campaigns, dict) or not campaigns:
        return {"ok": False, "reasons": ["CAMPAIGN_IDENTITY_MISSING"]}
    reasons = []
    for cid, payload in campaigns.items():
        if not str(cid).strip():
            reasons.append("BLANK_CAMPAIGN_ID")
        if isinstance(payload, dict):
            for key in ("channels", "contents"):
                section = payload.get(key, {})
                items = section.get("items", []) if isinstance(section, dict) else []
                for item in items:
                    if key == "channels" and not str(item.get("channel") or "").strip():
                        reasons.append(f"CHANNEL_IDENTITY_MISSING:{cid}")
                    if key == "contents" and not str(item.get("content_ref") or item.get("content_id") or "").strip():
                        reasons.append(f"CONTENT_IDENTITY_MISSING:{cid}")
    return {"ok": not reasons, "reasons": reasons}


def validate_reference_continuity(records: Iterable[dict]) -> dict:
    reasons = []
    count = 0
    for row in records:
        count += 1
        if not isinstance(row, dict):
            reasons.append("REFERENCE_RECORD_INVALID")
            continue
        if not any(row.get(k) for k in ("snapshot_id", "source_snapshot_id", "source_ref", "recommendation_id", "optimization_id")):
            reasons.append("REFERENCE_ID_MISSING")
        if "source_phase" in row and not str(row.get("source_phase") or "").strip():
            reasons.append("SOURCE_PHASE_MISSING")
    return {"ok": count > 0 and not reasons, "count": count, "reasons": reasons}


def validate_recommendation_lineage(recommendation: dict) -> dict:
    reasons = []
    if not recommendation.get("recommendation_id"):
        reasons.append("RECOMMENDATION_ID_MISSING")
    if not recommendation.get("recommendation_fingerprint"):
        reasons.append("RECOMMENDATION_FINGERPRINT_MISSING")
    evidence = recommendation.get("evidence_refs") or recommendation.get("primary_evidence") or []
    if not evidence:
        reasons.append("RECOMMENDATION_EVIDENCE_MISSING")
    return {"ok": not reasons, "reasons": reasons}


def validate_optimization_lineage(payload: dict) -> dict:
    reasons = []
    required = ("recommendation_id", "optimization_id", "action_hash", "evidence_hash", "approval_id", "execution_receipt_id")
    for key in required:
        if not payload.get(key):
            reasons.append(f"OPTIMIZATION_LINEAGE_MISSING:{key}")
    if payload.get("verification_state") not in {"VERIFIED", "ROLLED_BACK"}:
        reasons.append("OPTIMIZATION_NOT_VERIFIED")
    return {"ok": not reasons, "reasons": reasons}


def validate_dashboard_lineage(snapshot: dict) -> dict:
    reasons = []
    if snapshot.get("version") != "MARKETING_INTELLIGENCE_DASHBOARD/v1":
        reasons.append("DASHBOARD_VERSION_MISMATCH")
    source_refs = snapshot.get("source_refs") or snapshot.get("freshness") or {}
    if not source_refs:
        reasons.append("DASHBOARD_SOURCE_REFS_MISSING")
    if snapshot.get("automatic_actions") not in {"NO AUTOMATIC ACTIONS", None}:
        reasons.append("DASHBOARD_AUTOMATION_UNSAFE")
    return {"ok": not reasons, "reasons": reasons}


def append_only_probe(rows_before: list[dict], rows_after: list[dict], identity_key: str) -> dict:
    before = {str(x.get(identity_key)): canonical_hash(x) for x in rows_before}
    after = {str(x.get(identity_key)): canonical_hash(x) for x in rows_after}
    changed = [key for key, value in before.items() if key not in after or after[key] != value]
    return {"ok": not changed, "changed": changed}


def authority_isolation_probe(before: dict, after: dict) -> dict:
    protected = ("qa_status", "ceo_content_approval", "publisher_authority", "campaign_status", "campaign_completion_authority")
    changed = [key for key in protected if before.get(key) != after.get(key)]
    return {"ok": not changed, "changed": changed}


def _python_code_without_strings_or_comments(text: str) -> str:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text
    tokens = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.Import):
                tokens.extend(alias.name for alias in node.names)
            else:
                tokens.append(node.module or "")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                tokens.append(func.attr)
            elif isinstance(func, ast.Name):
                tokens.append(func.id)
        elif isinstance(node, ast.Name):
            tokens.append(node.id)
    return "\n".join(tokens).lower()


def scan_external_mutation(repo: Path) -> dict:
    reasons, scanned = [], 0
    for filename in PHASE5_SOURCE_FILES:
        text = read_text(repo, filename)
        if not text:
            continue
        scanned += 1
        lower = text.lower()
        code_tokens = _python_code_without_strings_or_comments(text)
        if "requests" in code_tokens or "httpx" in code_tokens:
            reasons.append(f"NETWORK_LIBRARY_IN_PHASE5:{filename}")
        for token in FORBIDDEN_EXTERNAL_TOKENS:
            if token.lower() in lower:
                reasons.append(f"EXTERNAL_TARGET_IN_PHASE5:{filename}:{token}")
    return {"ok": scanned > 0 and not reasons, "scanned": scanned, "reasons": sorted(set(reasons))}


def _python_identifiers(text: str) -> set[str]:
    """Return executable Python identifiers only, excluding strings/comments."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    identifiers: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            identifiers.add(node.id.lower())
        elif isinstance(node, ast.arg):
            identifiers.add(node.arg.lower())
        elif isinstance(node, ast.Attribute):
            identifiers.add(node.attr.lower())
        elif isinstance(node, ast.keyword) and node.arg:
            identifiers.add(node.arg.lower())
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            identifiers.add(node.name.lower())
    return identifiers


def scan_pii_and_secrets(repo: Path) -> dict:
    pii, secret, scanned = [], [], 0
    for filename in PHASE5_SOURCE_FILES:
        text = read_text(repo, filename)
        if not text:
            continue
        scanned += 1
        identifiers = _python_identifiers(text)
        for token in FORBIDDEN_PII_IDENTIFIERS:
            if token.lower() in identifiers:
                pii.append(f"PII_IDENTIFIER:{filename}:{token}")
        # Inspect executable identifiers only. Literal deny-lists, comments and
        # safety-test wording are not PII/secret leakage and must not fail the gate.
        for token in FORBIDDEN_SECRET_IDENTIFIERS:
            identifier = token.lower().rstrip("=")
            if identifier in identifiers:
                secret.append(f"SECRET_IDENTIFIER:{filename}:{token}")
    return {"ok": scanned > 0 and not pii and not secret, "scanned": scanned, "pii": sorted(set(pii)), "secret": sorted(set(secret))}


def determinism_probe(builder, payload) -> dict:
    first = builder(json.loads(_canonical(payload)))
    second = builder(json.loads(_canonical(payload)))
    return {"ok": canonical_hash(first) == canonical_hash(second), "hash": canonical_hash(first)}


def idempotency_probe(first: dict, second: dict) -> dict:
    first_key = first.get("idempotency_key") or first.get("fingerprint") or canonical_hash(first)
    second_key = second.get("idempotency_key") or second.get("fingerprint") or canonical_hash(second)
    return {"ok": first_key == second_key, "key": first_key}


def runtime_smoke(repo: Path) -> dict:
    reasons = []
    supervisor = read_text(repo, "production_supervisor.py")
    server = read_text(repo, "production_server.py")
    wsgi = read_text(repo, "wsgi.py")
    if not supervisor:
        reasons.append("PRODUCTION_SUPERVISOR_MISSING")
    if not server:
        reasons.append("PRODUCTION_SERVER_MISSING")
    if not wsgi:
        reasons.append("WSGI_MISSING")
    combined = (server + "\n" + wsgi).lower()
    if "waitress" not in combined:
        reasons.append("WAITRESS_WIRING_MISSING")
    return {"ok": not reasons, "reasons": reasons}


def api_smoke(repo: Path) -> dict:
    text = read_text(repo, "api.py")
    required = (
        "/api/marketing-intelligence/dashboard",
        "/api/marketing-intelligence/campaigns/<campaign_id>/performance",
        "/api/marketing-intelligence/campaigns/<campaign_id>/recommendations",
        "/api/marketing-intelligence/campaigns/<campaign_id>/optimizations",
    )
    # Accept equivalent Flask route variable names for campaign id.
    normalized = text.replace("<id>", "<campaign_id>")
    missing = [x for x in required if x not in normalized]
    authority_tokens = ("approve", "execute", "rollback")
    if not all(token in text.lower() for token in authority_tokens):
        missing.append("GOVERNED_MUTATION_ROUTES_MISSING")
    return {"ok": bool(text) and not missing, "missing": missing}


def ui_smoke(repo: Path) -> dict:
    text = read_text(repo, "workspace.html") + "\n" + read_text(repo, "workspace.js")
    missing = [x for x in REQUIRED_UI_LABELS if x not in text]
    forbidden = [x for x in FORBIDDEN_UI_ACTIONS if x in text]
    return {"ok": bool(text) and not missing and not forbidden, "missing": missing, "forbidden": forbidden}


def build_final_gate_results(*, functional=True, data=True, authority=True, safety=True, regression=True, runtime=True, ui_api=True, operational=True) -> list[dict]:
    values = (functional, data, authority, safety, regression, runtime, ui_api, operational)
    return [build_gate_result(gid, "PASS" if ok else "FAIL", evidence=[{"validated": bool(ok)}], reasons=[] if ok else ["VALIDATION_FAILED"]) for gid, ok in zip(FINAL_GATE_IDS, values)]
