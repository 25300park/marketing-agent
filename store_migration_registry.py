from __future__ import annotations

from dataclasses import dataclass


NOT_MIGRATED = "NOT_MIGRATED"
ADAPTED_PENDING_POSTGRES_VALIDATION = "ADAPTED_PENDING_POSTGRES_VALIDATION"

BUSINESS_OR_INTELLIGENCE_STATE = "BUSINESS_OR_INTELLIGENCE_STATE"
OPERATIONAL_RUNTIME_STATE = "OPERATIONAL_RUNTIME_STATE"
OTHER_ACTIVE_STATE = "OTHER_ACTIVE_STATE"


@dataclass(frozen=True)
class StoreMigrationTarget:
    module: str
    category: str
    status: str = NOT_MIGRATED


STORE_MIGRATION_TARGETS = (
    StoreMigrationTarget("attribution_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("audience_lead_quality_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("budget_resource_optimization_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("campaign_performance_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("channel_intelligence_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("comment_center_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("comment_lead_candidate_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("content_intelligence_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("content_performance_learning_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("controlled_optimization_execution_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("cost_roi_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("cross_channel_intelligence_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("experiment_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("intelligence_dashboard_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("lead_conversion_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("learning_memory_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("marketing_metric_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("memory_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("optimization_proposal_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("optimization_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("recommendation_store.py", BUSINESS_OR_INTELLIGENCE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),

    StoreMigrationTarget("facebook_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("instagram_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("live_monitoring_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("production_health_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("production_promotion_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("telegram_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("tiktok_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("wordpress_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
    StoreMigrationTarget("youtube_production_activation_store.py", OPERATIONAL_RUNTIME_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),

    StoreMigrationTarget("live_outcome_store.py", OTHER_ACTIVE_STATE, ADAPTED_PENDING_POSTGRES_VALIDATION),
)


def target_count() -> int:
    return len(STORE_MIGRATION_TARGETS)


def targets_by_category(
    category: str,
) -> tuple[StoreMigrationTarget, ...]:
    return tuple(
        target
        for target in STORE_MIGRATION_TARGETS
        if target.category == category
    )


def migration_started() -> bool:
    return any(
        target.status != NOT_MIGRATED
        for target in STORE_MIGRATION_TARGETS
    )
