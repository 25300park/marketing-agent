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
    "attribution_store.py",
    "audience_lead_quality_store.py",
    "budget_resource_optimization_store.py",
    "campaign_performance_store.py",
    "channel_intelligence_store.py",
    "comment_center_store.py",
    "comment_lead_candidate_store.py",
    "content_intelligence_store.py",
    "content_performance_learning_store.py",
    "controlled_optimization_execution_store.py",
    "cost_roi_store.py",
    "cross_channel_intelligence_store.py",
    "experiment_store.py",
    "facebook_production_activation_store.py",
    "instagram_production_activation_store.py",
    "intelligence_dashboard_store.py",
    "lead_conversion_store.py",
    "learning_memory_store.py",
    "live_monitoring_store.py",
    "live_outcome_store.py",
    "marketing_metric_store.py",
    "memory_store.py",
    "optimization_proposal_store.py",
    "optimization_store.py",
    "production_activation_store.py",
    "production_health_store.py",
    "production_promotion_store.py",
    "recommendation_store.py",
    "telegram_production_activation_store.py",
    "tiktok_production_activation_store.py",
    "wordpress_production_activation_store.py",
    "youtube_production_activation_store.py"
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
assert len(pending) == 0
assert migration_started() is True

print("VCL04C_STORE_REGISTRY_COUNT_PASS = True")
print("VCL04C_ADAPTED_PENDING_POSTGRES_COUNT = 32")
print("VCL04C_NOT_MIGRATED_COUNT = 0")
print("VCL04C_MIGRATION_STARTED_PASS = True")
print("VCL04C_STORE_MIGRATION_REGISTRY_TEST = PASS")
