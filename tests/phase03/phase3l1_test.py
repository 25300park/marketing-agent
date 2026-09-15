# -*- coding: utf-8 -*-
"""Phase 3-L.1 retry/recovery evidence consistency regression."""

import hashlib
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_NOW = "2026-08-15T01:00:00+00:00"
RETRY_DUE = "2026-08-15T01:01:00+00:00"
RECOVERY_DUE = "2026-08-15T01:02:00+00:00"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= True")


def expect_error(fn, expected):
    try:
        fn()
    except ValueError as exc:
        return str(exc) == expected
    return False


def columns(conn, table):
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]


def has_unique_single_column_index(conn, table, column):
    for idx in conn.execute(f"PRAGMA index_list({table})").fetchall():
        # seq, name, unique, origin, partial
        if not idx[2]:
            continue
        cols = [x[2] for x in conn.execute(f"PRAGMA index_info({idx[1]})").fetchall()]
        if cols == [column]:
            return True
    return False


def force_receipt_table_to_legacy(db_path):
    """Downgrade only the receipt table so MemoryStore must migrate it."""
    conn = sqlite3.connect(str(db_path))
    try:
        cols = columns(conn, "marketing_delivery_receipts")
        if "execution_attempt_key" not in cols:
            return
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            CREATE TABLE marketing_delivery_receipts_legacy (
                receipt_id TEXT PRIMARY KEY,
                queue_id TEXT NOT NULL,
                job_id TEXT NOT NULL,
                request_id TEXT NOT NULL,
                channel TEXT NOT NULL,
                adapter_id TEXT NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE,
                provider_reference TEXT NOT NULL,
                execution_status TEXT NOT NULL,
                delivery_status TEXT NOT NULL,
                network_used INTEGER NOT NULL DEFAULT 0,
                error_code TEXT NOT NULL DEFAULT '',
                retryable INTEGER NOT NULL DEFAULT 0,
                executed_at TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                receipt_hash TEXT NOT NULL,
                FOREIGN KEY(queue_id)
                    REFERENCES marketing_publish_queue(queue_id)
                    ON DELETE CASCADE,
                FOREIGN KEY(job_id)
                    REFERENCES marketing_publisher_jobs(job_id)
                    ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            INSERT INTO marketing_delivery_receipts_legacy (
                receipt_id, queue_id, job_id, request_id, channel,
                adapter_id, idempotency_key, provider_reference,
                execution_status, delivery_status, network_used,
                error_code, retryable, executed_at, recorded_at,
                receipt_hash
            )
            SELECT
                receipt_id, queue_id, job_id, request_id, channel,
                adapter_id, idempotency_key, provider_reference,
                execution_status, delivery_status, network_used,
                error_code, retryable, executed_at, recorded_at,
                receipt_hash
            FROM marketing_delivery_receipts
            """
        )
        conn.execute("DROP TABLE marketing_delivery_receipts")
        conn.execute(
            "ALTER TABLE marketing_delivery_receipts_legacy "
            "RENAME TO marketing_delivery_receipts"
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def make_failure_adapter(results):
    from publisher_adapter import PublisherAdapter
    from src.foundations.publishing_contracts import EXECUTION_MODE_NO_NETWORK

    class SequenceAdapter(PublisherAdapter):
        adapter_id = "PHASE3L1_SEQUENCE_INSTAGRAM"
        channel = "INSTAGRAM"
        execution_mode = EXECUTION_MODE_NO_NETWORK

        def __init__(self):
            self.results = list(results)
            self.calls = 0

        def capabilities(self):
            return {
                "adapter_id": self.adapter_id,
                "channel": self.channel,
                "execution_mode": self.execution_mode,
                "mock_only": True,
                "network_allowed": False,
            }

        def execute(self, request):
            spec = self.results[min(self.calls, len(self.results) - 1)]
            self.calls += 1
            return {
                "request_id": request["request_id"],
                "adapter_id": self.adapter_id,
                "channel": request["channel"],
                "status": spec["status"],
                "execution_mode": EXECUTION_MODE_NO_NETWORK,
                "idempotency_key": request["idempotency_key"],
                "provider_reference": "mock-phase3l1://" + request["idempotency_key"],
                "message": spec.get("message", "phase3l1"),
                "error_code": spec.get("error_code", ""),
                "retryable": bool(spec.get("retryable", False)),
                "executed_at": spec["executed_at"],
                "network_used": False,
            }

    return SequenceAdapter()


def build_retry(store, adapter):
    from publisher_adapter_registry import PublisherAdapterRegistry
    from publishing_execution_service import PublishingExecutionService
    from publisher_execution_engine import PublisherExecutionEngine
    from publishing_retry_coordinator import PublishingRetryCoordinator

    registry = PublisherAdapterRegistry()
    registry.register(adapter)
    execution = PublishingExecutionService(store, registry=registry)
    engine = PublisherExecutionEngine(store, execution_service=execution)
    return PublishingRetryCoordinator(store, execution_engine=engine)


def seed_instagram_queue(store, queue_id, max_attempts=2):
    from phase3l_test import create_channel_queue
    return create_channel_queue(
        store,
        channel="INSTAGRAM",
        suffix=queue_id.replace("QUEUE_PHASE3L1_", ""),
        max_attempts=max_attempts,
    )


def run_worker(base_dir):
    from memory_store import MemoryStore
    from delivery_receipt_service import DeliveryReceiptService
    from publishing_recovery_coordinator import PublishingRecoveryCoordinator
    from publish_state_service import PublishStateService
    from publishing_dashboard_service import PublishingDashboardService

    # 1) Fresh target schema and legacy migration behavior.
    migration_db = Path(base_dir) / "phase3l1_migration.db"
    store = MemoryStore(str(migration_db))
    with store._connect() as conn:
        target_cols = columns(conn, "marketing_delivery_receipts")
    require(
        "execution_attempt_key" in target_cols,
        "PHASE3L1_FRESH_RECEIPT_SCHEMA_PASS",
    )

    # Seed one real receipt, then downgrade only the receipt table to the old schema.
    from phase3i_test import engine_result
    seeded, engine = engine_result(
        store,
        queue_id="QUEUE_PHASE3L1_LEGACY",
    )
    receipt_service = DeliveryReceiptService(store)
    receipt = receipt_service.record_from_engine_result(engine)
    legacy_state = PublishStateService(store).apply_receipt(receipt)
    legacy_receipt_id = receipt["receipt_id"]
    legacy_idem = receipt["idempotency_key"]
    force_receipt_table_to_legacy(migration_db)

    migrated_store = MemoryStore(str(migration_db))
    migrated_receipts = DeliveryReceiptService(migrated_store)
    migrated = migrated_receipts.get_receipt(legacy_receipt_id)
    with migrated_store._connect() as conn:
        cols_after = columns(conn, "marketing_delivery_receipts")
        idem_unique = has_unique_single_column_index(
            conn, "marketing_delivery_receipts", "idempotency_key"
        )
        attempt_unique = has_unique_single_column_index(
            conn, "marketing_delivery_receipts", "execution_attempt_key"
        )
    migrated_state = PublishStateService(migrated_store).get_state(
        queue_id=seeded["claimed"]["queue_id"]
    )
    require(
        migrated is not None
        and migrated["idempotency_key"] == legacy_idem
        and str(migrated["execution_attempt_key"]).startswith("LEGACY:")
        and migrated_receipts.get_by_execution_attempt_key(
            migrated["execution_attempt_key"]
        )["receipt_id"] == legacy_receipt_id
        and migrated_state["last_receipt_id"] == legacy_state["last_receipt_id"]
        and "execution_attempt_key" in cols_after
        and idem_unique is False
        and attempt_unique is True,
        "PHASE3L1_LEGACY_RECEIPT_MIGRATION_PASS",
    )

    # Repeated initialization must be idempotent.
    MemoryStore(str(migration_db))
    migrated_again = DeliveryReceiptService(MemoryStore(str(migration_db))).get_receipt(
        legacy_receipt_id
    )
    require(
        migrated_again["execution_attempt_key"] == migrated["execution_attempt_key"],
        "PHASE3L1_MIGRATION_IDEMPOTENCY_PASS",
    )

    # 2) Engine attempt identity is deterministic and attempt-aware.
    retry_db = Path(base_dir) / "phase3l1_retry.db"
    store2 = MemoryStore(str(retry_db))
    seeded2 = seed_instagram_queue(store2, "QUEUE_PHASE3L1_RETRY", max_attempts=2)
    adapter = make_failure_adapter([
        {
            "status": "FAILED",
            "retryable": True,
            "error_code": "TIMEOUT",
            "executed_at": "2026-08-15T01:00:00+00:00",
        },
        {
            "status": "FAILED",
            "retryable": False,
            "error_code": "PROVIDER_ERROR",
            "executed_at": "2026-08-15T01:01:00+00:00",
        },
        {
            "status": "SUCCESS",
            "retryable": False,
            "error_code": "",
            "executed_at": "2026-08-15T01:02:01+00:00",
        },
    ])
    retry = build_retry(store2, adapter)

    first = retry.run_next_due(
        worker_id="10",
        now=BASE_NOW,
        retry_delay_seconds=60,
    )
    key1 = first["engine_result"]["execution_attempt_key"]
    require(
        isinstance(key1, str)
        and len(key1) == 64
        and all(ch in "0123456789abcdef" for ch in key1),
        "PHASE3L1_EXECUTION_ATTEMPT_KEY_FORMAT_PASS",
    )
    require(
        first["receipt"]["execution_attempt_key"] == key1
        and first["receipt"]["delivery_status"] == "MOCK_FAILED",
        "PHASE3L1_FIRST_ATTEMPT_RECEIPT_PASS",
    )

    # Same attempt + same evidence is idempotent; same attempt + conflicting
    # evidence fails closed while that attempt's Queue projection is current.
    service2 = DeliveryReceiptService(store2)
    exact = service2.get_by_execution_attempt_key(key1)
    same = service2.record_from_engine_result(first["engine_result"])
    require(
        same["receipt_id"] == exact["receipt_id"],
        "PHASE3L1_SAME_ATTEMPT_IDEMPOTENCY_PASS",
    )
    import copy
    conflict = copy.deepcopy(first["engine_result"])
    conflict["execution"]["result"]["provider_reference"] = "mock-conflict://different"
    require(
        expect_error(
            lambda: service2.record_from_engine_result(conflict),
            "DELIVERY_RECEIPT_ATTEMPT_IDEMPOTENCY_CONFLICT",
        ),
        "PHASE3L1_SAME_ATTEMPT_CONFLICT_PASS",
    )

    second = retry.run_next_due(
        worker_id="10",
        now=RETRY_DUE,
        retry_delay_seconds=60,
    )
    key2 = second["engine_result"]["execution_attempt_key"]
    receipts = DeliveryReceiptService(store2).list_receipts(
        queue_id=seeded2["item"]["queue_id"]
    )
    require(
        second["queue"]["status"] == "FAILED"
        and key2 != key1
        and len(receipts) == 2
        and len({r["execution_attempt_key"] for r in receipts}) == 2
        and len({r["idempotency_key"] for r in receipts}) == 1,
        "PHASE3L1_MULTI_ATTEMPT_RECEIPTS_PASS",
    )

    # Exact attempt lookup and Job-level latest compatibility lookup.
    latest = service2.get_by_idempotency_key(receipts[0]["idempotency_key"])
    require(
        exact["execution_attempt_key"] == key1
        and latest["execution_attempt_key"] == key2,
        "PHASE3L1_RECEIPT_LOOKUP_COMPATIBILITY_PASS",
    )

    # 3) Exhausted FAILED gets exactly one extra human-approved attempt.
    failed_before = seeded2["queue"].get(seeded2["item"]["queue_id"])
    dashboard_before = PublishingDashboardService(store2).build_dashboard()
    dashboard_row = next(
        row for row in dashboard_before["queue"]
        if row["queue_id"] == seeded2["item"]["queue_id"]
    )
    require(
        failed_before["status"] == "FAILED"
        and failed_before["attempt_count"] == 2
        and failed_before["max_attempts"] == 2
        and dashboard_row["recovery_eligible"] is True,
        "PHASE3L1_EXHAUSTED_FAILED_PRECONDITION_PASS",
    )

    recovery = PublishingRecoveryCoordinator(store2)
    recovered = recovery.recover_failed(
        seeded2["item"]["queue_id"],
        approved_by="CEO",
        approval_note="One additional execution approved after terminal review.",
        now=RECOVERY_DUE,
        retry_delay_seconds=1,
    )
    require(
        recovered["queue"]["status"] == "RETRY_WAIT"
        and recovered["queue"]["attempt_count"] == 2
        and recovered["queue"]["max_attempts"] == 3,
        "PHASE3L1_RECOVERY_BUDGET_EXTENSION_PASS",
    )

    # Next execution consumes attempt 3/3 and succeeds, preserving prior evidence.
    final_retry = build_retry(store2, adapter)
    final = final_retry.run_next_due(
        worker_id="10",
        now="2026-08-15T01:02:01+00:00",
        retry_delay_seconds=60,
    )
    final_receipts = DeliveryReceiptService(store2).list_receipts(
        queue_id=seeded2["item"]["queue_id"]
    )
    require(
        final["ok"] is True
        and final["queue"]["status"] == "DISPATCHED"
        and final["queue"]["attempt_count"] == 3
        and final["queue"]["max_attempts"] == 3
        and final["publish_state"]["current_state"] == "MOCK_CONFIRMED"
        and len(final_receipts) == 3
        and len({r["execution_attempt_key"] for r in final_receipts}) == 3
        and all(r["network_used"] is False for r in final_receipts),
        "PHASE3L1_RECOVERED_SUCCESS_EVIDENCE_PASS",
    )

    print("PHASE3L1_WORKER_PASS = True")


def run_parent():
    source = Path(__file__).read_text(encoding="utf-8").lower()
    forbidden = (
        "graph" + ".facebook.com",
        "api" + ".telegram.org",
        "import " + "requests",
        "import " + "httpx",
        "authorization" + ": bearer",
        "private" + "_key",
        "access" + "_token",
        "refresh" + "_token",
    )
    for token in forbidden:
        require(
            token not in source,
            "PHASE3L1_SOURCE_SAFETY_" + token.upper().replace(" ", "_").replace(":", "_").replace(".", "_") + "_PASS",
        )

    with tempfile.TemporaryDirectory() as temp_dir:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--worker", temp_dir],
            text=True,
            capture_output=True,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        require(result.returncode == 0, "PHASE3L1_WINDOWS_DB_CLEANUP_PASS")

    print("PHASE3L1_RETRY_RECOVERY_EVIDENCE_CONSISTENCY_PASS = True")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        run_worker(sys.argv[2])
    else:
        run_parent()
