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

EXPECTED_ADAPTED = {
    "experiment_store.py",
    "live_monitoring_store.py",
    "production_promotion_store.py",
    "facebook_production_activation_store.py",
    "wordpress_production_activation_store.py",
    "attribution_store.py",
    "instagram_production_activation_store.py",
    "live_outcome_store.py",
    "production_health_store.py",
    "tiktok_production_activation_store.py",
    "telegram_production_activation_store.py",
    "youtube_production_activation_store.py",
}

assert target_count() == 32
assert len(STORE_MIGRATION_TARGETS) == 32

modules = [target.module for target in STORE_MIGRATION_TARGETS]
assert len(set(modules)) == 32

for module in modules:
    assert Path(module).exists(), module

assert len(targets_by_category(BUSINESS_OR_INTELLIGENCE_STATE)) == 21
assert len(targets_by_category(OPERATIONAL_RUNTIME_STATE)) == 10
assert len(targets_by_category(OTHER_ACTIVE_STATE)) == 1

adapted = {
    target.module
    for target in STORE_MIGRATION_TARGETS
    if target.status == ADAPTED_PENDING_POSTGRES_VALIDATION
}

pending = {
    target.module
    for target in STORE_MIGRATION_TARGETS
    if target.status == NOT_MIGRATED
}

assert adapted == EXPECTED_ADAPTED
assert len(pending) == 20
assert migration_started() is True

print("VCL04C_STORE_REGISTRY_COUNT_PASS = True")
print("VCL04C_ADAPTED_PENDING_POSTGRES_COUNT = 12")
print("VCL04C_NOT_MIGRATED_COUNT = 20")
print("VCL04C_MIGRATION_STARTED_PASS = True")
print("VCL04C_STORE_MIGRATION_REGISTRY_TEST = PASS")
