from __future__ import annotations

from src.foundations.phase5_final_contracts import FINAL_GATE_IDS, GATE_NAMES, PHASE5_FINAL_GATE_VERSION
from phase5_final_gate import derive_final_readiness


def build_phase5_final_report(gate_results: list[dict]) -> dict:
    by_id = {x.get("gate_id"): x for x in gate_results if isinstance(x, dict)}
    return {
        "version": PHASE5_FINAL_GATE_VERSION,
        "state": derive_final_readiness(gate_results),
        "gates": [by_id.get(gid, {"gate_id": gid, "state": "BLOCKED", "reasons": ["GATE_RESULT_MISSING"]}) for gid in FINAL_GATE_IDS],
    }


def render_phase5_final_report(report: dict) -> str:
    lines = [f"PHASE5_FINAL_GATE_STATE = {report.get('state', 'NOT_READY')}"]
    for gate in report.get("gates", []):
        gid = gate.get("gate_id")
        key = GATE_NAMES.get(gid, "UNKNOWN")
        number = str(gid).split("-")[-1] if gid else "00"
        lines.append(f"FG_{number}_{key} = {gate.get('state', 'BLOCKED')}")
    return "\n".join(lines)
