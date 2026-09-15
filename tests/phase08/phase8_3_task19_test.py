# -*- coding: utf-8 -*-
import subprocess
import sys

from src.foundations.phase8_3_final_gate_contracts import (
    FINAL_GATE_DOMAINS,
    FINAL_GATE_VERSION,
)
from phase8_3_final_gate_service import (
    build_final_gate_evidence,
    persist_final_gate_evidence,
)
from phase8_3_final_gate_store import (
    clear_final_gate_evidence_for_test,
    get_final_gate_evidence,
    list_final_gate_evidence,
)
from api import app


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")


print("=== PHASE 8-3 TASK 19 FINAL GATE / COMPLETION EVIDENCE ===")

require(
    FINAL_GATE_VERSION == "PHASE8_3_FINAL_GATE/v1",
    "EI_8319_FINAL_GATE_VERSION",
)
require(len(FINAL_GATE_DOMAINS) == 19, "EI_8319_19_DOMAINS")

all_pass = {name: True for name in FINAL_GATE_DOMAINS}
evidence = build_final_gate_evidence(all_pass)

require(evidence["phase8_3_pass"] is True, "EI_8319_ALL_DOMAINS_PASS")
require(evidence["completion_ready"] is True, "EI_8319_COMPLETION_READY")
require(evidence["failed_domains"] == [], "EI_8319_ZERO_FAILED_DOMAINS")
require(evidence["missing_domains"] == [], "EI_8319_ZERO_MISSING_DOMAINS")
require(
    evidence["execution_authority"] == "NONE"
    and evidence["approval_authority"] == "NONE"
    and evidence["publishing_authority"] == "NONE"
    and evidence["budget_authority"] == "NONE"
    and evidence["provider_mutation_authority"] == "NONE",
    "EI_8319_ZERO_NEW_AUTHORITY",
)
require(
    evidence["external_delivery"] == "FORBIDDEN",
    "EI_8319_EXTERNAL_DELIVERY_FORBIDDEN",
)
require(
    evidence["upstream_mutation_allowed"] is False,
    "EI_8319_UPSTREAM_IMMUTABLE",
)

failed_input = dict(all_pass)
failed_input["LINEAGE_INTEGRITY"] = False
failed = build_final_gate_evidence(failed_input)
require(failed["phase8_3_pass"] is False, "EI_8319_FAIL_CLOSED")
require(
    "LINEAGE_INTEGRITY" in failed["failed_domains"],
    "EI_8319_FAILED_DOMAIN_RETAINED",
)

missing_input = dict(all_pass)
missing_input.pop("DETERMINISM")
missing = build_final_gate_evidence(missing_input)
require(missing["phase8_3_pass"] is False, "EI_8319_MISSING_FAIL_CLOSED")
require(
    "DETERMINISM" in missing["missing_domains"],
    "EI_8319_MISSING_DOMAIN_RETAINED",
)

clear_final_gate_evidence_for_test()
stored = persist_final_gate_evidence(all_pass)
stored_again = persist_final_gate_evidence(all_pass)
require(
    stored_again["evidence_id"] == stored["evidence_id"],
    "EI_8319_IDEMPOTENT_EVIDENCE",
)
require(
    len(list_final_gate_evidence()) == 1,
    "EI_8319_APPEND_ONLY_IDEMPOTENT",
)

fetched = get_final_gate_evidence(stored["evidence_id"])
fetched["domain_results"]["CONTRACT_INTEGRITY"] = False
fetched2 = get_final_gate_evidence(stored["evidence_id"])
require(
    fetched2["domain_results"]["CONTRACT_INTEGRITY"] is True,
    "EI_8319_STORE_COPY_ISOLATION",
)

try:
    altered = dict(stored)
    altered["completion_ready"] = False
    from phase8_3_final_gate_store import save_final_gate_evidence
    save_final_gate_evidence(altered)
except ValueError:
    require(True, "EI_8319_STORE_CONFLICT_REJECTED")
else:
    raise AssertionError("EI_8319_STORE_CONFLICT_REJECTED")

client = app.test_client()
response = client.get("/api/executive-decisions/final-gate")
require(response.status_code == 200, "EI_8319_API_GET")
payload = response.get_json()
require(payload["mode"] == "READ_ONLY_ADVISORY", "EI_8319_API_READ_ONLY")
require(payload["mutation_allowed"] is False, "EI_8319_API_NO_MUTATION")

for method in ["post", "put", "patch", "delete"]:
    res = getattr(client, method)("/api/executive-decisions/final-gate")
    require(
        res.status_code in {404, 405},
        "EI_8319_API_BLOCK_" + method.upper(),
    )

print("PHASE8_3_TASK19 = PASS")
