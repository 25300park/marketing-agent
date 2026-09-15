from pathlib import Path
import tempfile

from src.foundations.phase21_final_gate_contracts import (
    PHASE21_FINAL_GATE_VERSION,
    REQUIRED_FINAL_DOMAINS,
    build_phase21_final_gate_evidence,
)
from phase21_final_gate_store import FinalGateEvidenceStore
from phase21_final_gate_service import evaluate_and_persist_phase21_final_gate


def all_pass():
    return {name: True for name in REQUIRED_FINAL_DOMAINS}


def main():
    print("=== PHASE 21 TASK 19 FINAL GATE / COMPLETION EVIDENCE ===")

    assert PHASE21_FINAL_GATE_VERSION == "PHASE21_FINAL_GATE/v1"
    print("P21_19_VERSION = PASS")

    good = build_phase21_final_gate_evidence(all_pass())
    assert good["phase21_pass"] is True
    assert good["completion_ready"] is True
    assert good["failed_domains"] == []
    assert good["missing_domains"] == []
    assert good["conflict_domains"] == []
    assert good["execution_authority"] == "NONE"
    assert good["approval_authority"] == "HUMAN_ONLY"
    assert good["automatic_live_enablement"] is False
    assert good["automatic_external_publish"] is False
    assert good["external_delivery_default"] == "NO_EXTERNAL_DELIVERY"
    assert isinstance(good["fingerprint"], str) and len(good["fingerprint"]) == 64
    print("P21_19_ALL_DOMAINS_PASS = PASS")

    missing = all_pass()
    missing.pop("LIVE_MODE_CONTRACT")
    r = build_phase21_final_gate_evidence(missing)
    assert r["phase21_pass"] is False
    assert r["completion_ready"] is False
    assert "LIVE_MODE_CONTRACT" in r["missing_domains"]
    print("P21_19_MISSING_DOMAIN_FAIL_CLOSED = PASS")

    failed = all_pass()
    failed["CANARY_E2E_SIMULATION"] = False
    r = build_phase21_final_gate_evidence(failed)
    assert r["phase21_pass"] is False
    assert r["completion_ready"] is False
    assert "CANARY_E2E_SIMULATION" in r["failed_domains"]
    print("P21_19_FALSE_DOMAIN_FAIL_CLOSED = PASS")

    conflict = all_pass()
    conflict["ZERO_NEW_AUTHORITY"] = {"passed": True, "conflict": True}
    r = build_phase21_final_gate_evidence(conflict)
    assert r["phase21_pass"] is False
    assert r["completion_ready"] is False
    assert "ZERO_NEW_AUTHORITY" in r["conflict_domains"]
    print("P21_19_CONFLICT_FAIL_CLOSED = PASS")

    deterministic_a = build_phase21_final_gate_evidence(all_pass())
    deterministic_b = build_phase21_final_gate_evidence(all_pass())
    assert deterministic_a["fingerprint"] == deterministic_b["fingerprint"]
    print("P21_19_FINGERPRINT_DETERMINISTIC = PASS")

    with tempfile.TemporaryDirectory() as td:
        store = FinalGateEvidenceStore(Path(td) / "final_gate.jsonl")
        blocked = all_pass()
        blocked["HUMAN_AUTHORIZATION"] = False
        result = evaluate_and_persist_phase21_final_gate(blocked, store)
        assert result["persisted"] is False
        assert store.list_evidence() == []
        print("P21_19_NO_PERSIST_ON_FAILURE = PASS")

        result = evaluate_and_persist_phase21_final_gate(all_pass(), store)
        assert result["persisted"] is True
        records = store.list_evidence()
        assert len(records) == 1
        assert records[0]["fingerprint"] == result["evidence"]["fingerprint"]

        result2 = evaluate_and_persist_phase21_final_gate(all_pass(), store)
        assert result2["persisted"] is False
        assert result2["reason"] == "ALREADY_PERSISTED"
        assert len(store.list_evidence()) == 1
        print("P21_19_APPEND_ONLY_IDEMPOTENT_STORE = PASS")

    print("PHASE21_TASK19 = PASS")


if __name__ == "__main__":
    main()
