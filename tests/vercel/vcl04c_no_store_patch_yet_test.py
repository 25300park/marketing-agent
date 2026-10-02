from pathlib import Path

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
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

adapted = set()
pending = set()

for target in STORE_MIGRATION_TARGETS:
    text = Path(target.module).read_text(
        encoding="utf-8",
        errors="ignore",
    )

    if target.status == ADAPTED_PENDING_POSTGRES_VALIDATION:
        adapted.add(target.module)
        assert "open_store_connection" in text
        assert "sqlite3.connect" not in text
        continue

    assert target.status == NOT_MIGRATED
    pending.add(target.module)
    assert target.module == "memory_store.py" or "open_store_connection" not in text

assert adapted == EXPECTED_ADAPTED
assert len(pending) == 0

print("VCL04C_ADAPTED_STORE_COUNT = 32")
print("VCL04C_PENDING_STORE_COUNT = 0")
print("VCL04C_STORE_PATCH_BOUNDARY_PASS = True")
print("VCL04C_NO_UNPLANNED_STORE_PATCH_TEST = PASS")
