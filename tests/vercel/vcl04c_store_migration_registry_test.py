from pathlib import Path

from store_migration_registry import (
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

modules = [
    target.module
    for target in STORE_MIGRATION_TARGETS
]

assert len(set(modules)) == 32

for module in modules:
    assert Path(module).exists(), module

assert len(
    targets_by_category(
        BUSINESS_OR_INTELLIGENCE_STATE
    )
) == 21

assert len(
    targets_by_category(
        OPERATIONAL_RUNTIME_STATE
    )
) == 10

assert len(
    targets_by_category(
        OTHER_ACTIVE_STATE
    )
) == 1

assert all(
    target.status == NOT_MIGRATED
    for target in STORE_MIGRATION_TARGETS
)

assert migration_started() is False

print("VCL04C_STORE_REGISTRY_COUNT_PASS = True")
print("VCL04C_BUSINESS_STORE_COUNT = 21")
print("VCL04C_OPERATIONAL_STORE_COUNT = 10")
print("VCL04C_OTHER_STORE_COUNT = 1")
print("VCL04C_ALL_TARGETS_NOT_MIGRATED_PASS = True")
print("VCL04C_STORE_MIGRATION_REGISTRY_TEST = PASS")
