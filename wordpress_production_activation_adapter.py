# -*- coding: utf-8 -*-
"""Narrow Phase 6-2 facade over the existing Phase 3-FINAL-B WordPress transport."""
from src.foundations.wordpress_production_activation_contracts import WORDPRESS_PROVIDER

class WordPressProductionAdapterFacade:
    def __init__(self, *, execution_service=None, execution_factory=None):
        self.execution_service = execution_service
        self.execution_factory = execution_factory

    def _execution(self, store=None):
        if self.execution_service is not None:
            return self.execution_service
        if self.execution_factory is not None:
            return self.execution_factory(store)
        from publishing_execution_service import PublishingExecutionService
        if store is None:
            raise ValueError('WORDPRESS_RUNTIME_STORE_REQUIRED')
        return PublishingExecutionService(store)

    def capabilities(self):
        return {
            'provider': WORDPRESS_PROVIDER,
            'phase3_adapter': 'LIVE_WORDPRESS',
            'reuses_existing_transport': True,
            'new_transport_implemented': False,
            'canary_draft_only': True,
            'same_post_id_promotion': True,
        }

    def health_check(self, *, store, credential_ref, credential_metadata):
        return self._execution(store).check_live_credential_health(
            WORDPRESS_PROVIDER,
            credential_ref=credential_ref,
            credential_metadata=credential_metadata or {},
        )

    def execute_existing_job(self, *, store, job_id, credential_ref, credential_metadata, metadata=None):
        return self._execution(store).execute(
            job_id,
            metadata=metadata or {},
            credential_ref=credential_ref,
            credential_metadata=credential_metadata or {},
            execution_mode='LIVE',
        )
