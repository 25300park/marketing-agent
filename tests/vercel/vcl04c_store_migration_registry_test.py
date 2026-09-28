from pathlib import Path

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    BUSINESS_OR_INTELLIGENCE_STATE,
    NOT_MIGRATED,
    OPERATIONAL_RUNTIME_STATE,
    OTHER_ACTIVE_STATE,
    STORE_MIGRATION_TARGETS,
    migration_started,
    target_count,
    targets_by_category,
)

assert target_count() == 32
assert len(STORE_MIGRATION_TARGETS) == 32

modules = [target.module for target in STORE_MIGRATION_TARGETS]
assert len(set(modules)) == 32

for module in modules:
    assert Path(module).exists(), module

assert len(targets_by_category(BUSINESS_OR_INTELLIGENCE_STATE)) == 21
assert len(targets_by_category(OPERATIONAL_RUNTIME_STATE)) == 10
assert len(targets_by_category(OTHER_ACTIVE_STATE)) == 1

adapted = [
    target for target in STORE_MIGRATION_TARGETS
    if target.status == ADAPTED_PENDING_POSTGRES_VALIDATION
]
pending = [
    target for target in STORE_MIGRATION_TARGETS
    if target.status == NOT_MIGRATED
]

assert [target.module for target in adapted] == ["experiment_store.py"]
assert len(pending) == 31
assert migration_started() is True

print("VCL04C_STORE_REGISTRY_COUNT_PASS = True")
print("VCL04C_ADAPTED_PENDING_POSTGRES_COUNT = 1")
print("VCL04C_NOT_MIGRATED_COUNT = 31")
print("VCL04C_MIGRATION_STARTED_PASS = True")
