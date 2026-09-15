from copy import deepcopy

from live_outcome_store import LiveOutcomeStore
from attribution_store import AttributionStore
from experiment_store import ExperimentStore
from learning_memory_store import LearningMemoryStore
from cross_channel_intelligence_store import CrossChannelIntelligenceStore
from content_performance_learning_store import ContentPerformanceLearningStore
from audience_lead_quality_store import AudienceLeadQualityStore
from budget_resource_optimization_store import BudgetResourceOptimizationStore
from optimization_proposal_store import OptimizationProposalStore
from controlled_optimization_execution_store import ControlledOptimizationExecutionStore
from phase7_e2e_store import Phase7E2EStore
from phase7_final_gate_store import Phase7FinalGateStore

from src.adapters.executive_intelligence_phase7_adapter import (
    PHASE7_SOURCE_MAP,
    Phase7ReadAdapter,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


class FakeReadStore:
    def __init__(self, payloads=None):
        self.payloads = deepcopy(payloads or {})
        self.calls = []

    def __getattr__(self, name):
        if name not in self.payloads:
            raise AttributeError(name)

        def reader(*args, **kwargs):
            self.calls.append((name, args, kwargs))
            value = self.payloads[name]
            return deepcopy(value)

        return reader


def main():
    # ---------------------------------------------------------
    # Phase 7 source map
    # ---------------------------------------------------------

    expected_phases = {
        "7-1",
        "7-2",
        "7-3",
        "7-4",
        "7-5",
        "7-6",
        "7-7",
        "7-8",
        "7-9",
        "7-10",
        "7-11",
        "7-12",
    }

    ok(
        "EI_803_PHASE7_SOURCE_MAP_PASS",
        set(PHASE7_SOURCE_MAP) == expected_phases,
    )

    # ---------------------------------------------------------
    # Verify actual Phase 7 read interfaces still exist
    # ---------------------------------------------------------

    actual_interfaces = {
        "7-1": (
            LiveOutcomeStore,
            ("snapshots",),
        ),
        "7-2": (
            AttributionStore,
            ("attributions", "get"),
        ),
        "7-3": (
            ExperimentStore,
            ("experiments", "results"),
        ),
        "7-4": (
            LearningMemoryStore,
            ("learning_records", "evidence"),
        ),
        "7-5": (
            CrossChannelIntelligenceStore,
            ("intelligence", "evidence"),
        ),
        "7-6": (
            ContentPerformanceLearningStore,
            ("performances", "learnings", "evidence"),
        ),
        "7-7": (
            AudienceLeadQualityStore,
            ("quality_records", "learnings", "evidence"),
        ),
        "7-8": (
            BudgetResourceOptimizationStore,
            ("efficiencies", "resources", "opportunities", "evidence"),
        ),
        "7-9": (
            OptimizationProposalStore,
            ("proposals", "evidence", "handoffs"),
        ),
        "7-10": (
            ControlledOptimizationExecutionStore,
            ("executions", "history"),
        ),
        "7-11": (
            Phase7E2EStore,
            ("runs", "events"),
        ),
        "7-12": (
            Phase7FinalGateStore,
            ("all_runs",),
        ),
    }

    interfaces_ok = True

    for phase, (store_cls, methods) in actual_interfaces.items():
        if phase not in PHASE7_SOURCE_MAP:
            interfaces_ok = False
            break

        for method in methods:
            if not hasattr(store_cls, method):
                interfaces_ok = False
                break

    ok(
        "EI_803_PHASE7_READ_ONLY_PASS",
        interfaces_ok,
    )

    # ---------------------------------------------------------
    # Fake Phase 7 source records
    # ---------------------------------------------------------

    source_records = {
        "7-1": {
            "snapshots": [
                {
                    "snapshot_id": "live-001",
                    "provider": "FACEBOOK",
                    "status": "CONFIRMED",
                }
            ]
        },
        "7-2": {
            "attributions": [
                {
                    "attribution_id": "attr-001",
                    "status": "CONFIRMED",
                }
            ]
        },
        "7-3": {
            "experiments": [
                {
                    "experiment_id": "exp-001",
                    "status": "COMPLETED",
                }
            ],
            "results": [
                {
                    "experiment_id": "exp-001",
                    "result": "WINNER_A",
                }
            ],
        },
        "7-4": {
            "learning_records": [
                {
                    "learning_id": "learn-001",
                    "status": "ACTIVE",
                }
            ],
            "evidence": [
                {
                    "learning_id": "learn-001",
                    "evidence_id": "learn-ev-001",
                }
            ],
        },
        "7-5": {
            "intelligence": [
                {
                    "intelligence_id": "intel-001",
                    "status": "AVAILABLE",
                }
            ],
            "evidence": [
                {
                    "evidence_id": "intel-ev-001",
                }
            ],
        },
        "7-6": {
            "performances": [
                {
                    "performance_id": "content-001",
                }
            ],
            "learnings": [
                {
                    "learning_id": "content-learn-001",
                }
            ],
            "evidence": [
                {
                    "evidence_id": "content-ev-001",
                }
            ],
        },
        "7-7": {
            "quality_records": [
                {
                    "lead_quality_record_id": "lead-001",
                }
            ],
            "learnings": [
                {
                    "learning_id": "lead-learn-001",
                }
            ],
            "evidence": [
                {
                    "evidence_id": "lead-ev-001",
                }
            ],
        },
        "7-8": {
            "efficiencies": [
                {
                    "cost_evidence_id": "budget-001",
                }
            ],
            "resources": [
                {
                    "resource_optimization_id": "resource-001",
                }
            ],
            "opportunities": [
                {
                    "candidate_id": "candidate-001",
                }
            ],
            "evidence": [
                {
                    "evidence_id": "budget-ev-001",
                }
            ],
        },
        "7-9": {
            "proposals": [
                {
                    "proposal_id": "proposal-001",
                    "status": "READY_FOR_REVIEW",
                }
            ],
            "evidence": [
                {
                    "evidence_id": "proposal-ev-001",
                }
            ],
            "handoffs": [
                {
                    "proposal_id": "proposal-001",
                }
            ],
        },
        "7-10": {
            "executions": [
                {
                    "execution_id": "execution-001",
                    "status": "VERIFIED",
                }
            ],
            "history": [
                {
                    "event_type": "EXECUTION_VERIFIED",
                }
            ],
        },
        "7-11": {
            "runs": [
                {
                    "e2e_run_id": "run-001",
                    "status": "PASSED",
                }
            ],
            "events": [
                {
                    "event_type": "PHASE7_E2E_RUN_COMPLETED",
                }
            ],
        },
        "7-12": {
            "all_runs": [
                {
                    "final_gate_id": "gate-001",
                    "decision": "READY",
                }
            ],
        },
    }

    stores = {
        phase: FakeReadStore(payloads)
        for phase, payloads in source_records.items()
    }

    adapter = Phase7ReadAdapter(stores)

    # ---------------------------------------------------------
    # 7-1 Live Outcome
    # ---------------------------------------------------------

    result = adapter.read_phase("7-1")

    ok(
        "EI_803_PHASE7_1_LIVE_OUTCOME_READ_PASS",
        result["phase"] == "7-1"
        and result["status"] == "AVAILABLE"
        and result["data"]["snapshots"][0]["snapshot_id"] == "live-001",
    )

    # ---------------------------------------------------------
    # 7-2 Attribution
    # ---------------------------------------------------------

    result = adapter.read_phase("7-2")

    ok(
        "EI_803_PHASE7_2_ATTRIBUTION_READ_PASS",
        result["data"]["attributions"][0]["attribution_id"] == "attr-001",
    )

    # ---------------------------------------------------------
    # 7-3 Experiment
    # ---------------------------------------------------------

    result = adapter.read_phase("7-3")

    ok(
        "EI_803_PHASE7_3_EXPERIMENT_READ_PASS",
        result["data"]["experiments"][0]["experiment_id"] == "exp-001"
        and result["data"]["results"][0]["experiment_id"] == "exp-001",
    )

    # ---------------------------------------------------------
    # 7-4 Learning Memory
    # ---------------------------------------------------------

    result = adapter.read_phase("7-4")

    ok(
        "EI_803_PHASE7_4_LEARNING_READ_PASS",
        result["data"]["learning_records"][0]["learning_id"] == "learn-001",
    )

    # ---------------------------------------------------------
    # 7-5 Cross Channel
    # ---------------------------------------------------------

    result = adapter.read_phase("7-5")

    ok(
        "EI_803_PHASE7_5_CROSS_CHANNEL_READ_PASS",
        result["data"]["intelligence"][0]["intelligence_id"] == "intel-001",
    )

    # ---------------------------------------------------------
    # 7-6 Content Learning
    # ---------------------------------------------------------

    result = adapter.read_phase("7-6")

    ok(
        "EI_803_PHASE7_6_CONTENT_LEARNING_READ_PASS",
        result["data"]["learnings"][0]["learning_id"] == "content-learn-001",
    )

    # ---------------------------------------------------------
    # 7-7 Lead Quality
    # ---------------------------------------------------------

    result = adapter.read_phase("7-7")

    ok(
        "EI_803_PHASE7_7_LEAD_QUALITY_READ_PASS",
        result["data"]["quality_records"][0]["lead_quality_record_id"]
        == "lead-001",
    )

    # ---------------------------------------------------------
    # 7-8 Budget / Resource
    # ---------------------------------------------------------

    result = adapter.read_phase("7-8")

    ok(
        "EI_803_PHASE7_8_BUDGET_RESOURCE_READ_PASS",
        result["data"]["efficiencies"][0]["cost_evidence_id"] == "budget-001"
        and result["data"]["resources"][0]["resource_optimization_id"]
        == "resource-001",
    )

    # ---------------------------------------------------------
    # 7-9 Optimization Proposal
    # ---------------------------------------------------------

    result = adapter.read_phase("7-9")

    ok(
        "EI_803_PHASE7_9_PROPOSAL_READ_PASS",
        result["data"]["proposals"][0]["proposal_id"] == "proposal-001",
    )

    # ---------------------------------------------------------
    # 7-10 Controlled Execution
    # ---------------------------------------------------------

    result = adapter.read_phase("7-10")

    ok(
        "EI_803_PHASE7_10_EXECUTION_READ_PASS",
        result["data"]["executions"][0]["execution_id"] == "execution-001",
    )

    # ---------------------------------------------------------
    # 7-11 E2E
    # ---------------------------------------------------------

    result = adapter.read_phase("7-11")

    ok(
        "EI_803_PHASE7_11_E2E_READ_PASS",
        result["data"]["runs"][0]["e2e_run_id"] == "run-001",
    )

    # ---------------------------------------------------------
    # 7-12 Final Gate
    # ---------------------------------------------------------

    result = adapter.read_phase("7-12")

    ok(
        "EI_803_PHASE7_12_FINAL_GATE_READ_PASS",
        result["data"]["all_runs"][0]["final_gate_id"] == "gate-001",
    )

    # ---------------------------------------------------------
    # Source immutability
    # ---------------------------------------------------------

    original = deepcopy(source_records["7-1"]["snapshots"])

    result = adapter.read_phase("7-1")
    result["data"]["snapshots"][0]["status"] = "MUTATED"

    ok(
        "EI_803_PHASE7_SOURCE_IMMUTABILITY_PASS",
        source_records["7-1"]["snapshots"] == original
        and stores["7-1"].payloads["snapshots"] == original,
    )

    # ---------------------------------------------------------
    # Missing source must remain UNKNOWN
    # ---------------------------------------------------------

    missing_adapter = Phase7ReadAdapter({})

    missing = missing_adapter.read_phase("7-1")

    ok(
        "EI_803_PHASE7_MISSING_IS_UNKNOWN_PASS",
        missing["phase"] == "7-1"
        and missing["status"] == "UNKNOWN"
        and missing["data"] is None,
    )

    # ---------------------------------------------------------
    # No execution authority
    # ---------------------------------------------------------

    forbidden = (
        "execute",
        "approve",
        "publish",
        "activate",
        "change_budget",
        "override_authority",
        "append",
        "save",
        "upsert",
        "replace",
    )

    ok(
        "EI_803_PHASE7_AUTHORITY_ISOLATION_PASS",
        all(not hasattr(adapter, name) for name in forbidden),
    )

    print("EI_803_PHASE7_READ_ADAPTER_GATE_PASS = True")


if __name__ == "__main__":
    main()
