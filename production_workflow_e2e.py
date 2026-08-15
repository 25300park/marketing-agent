# -*- coding: utf-8 -*-
"""
Phase 2-M — Production Workflow E2E

Deterministic integration harness for the completed Phase 2 production
workflow. It composes the existing production services and never performs
external publishing or live model calls.
"""

from __future__ import annotations

import hashlib

from campaign_brief_service import CampaignBriefService
from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
from content_production_service import ContentProductionService
from creative_asset_service import CreativeAssetService
from fact_binding_service import FactBindingService
from qa_production_service import QAProductionService
from ceo_approval_service import CEOApprovalService
from publisher_job_service import PublisherJobService
from publish_queue_service import PublishQueueService
from workflow_audit_recovery_service import WorkflowAuditRecoveryService
from campaign_dashboard_service import CampaignDashboardService


_NOW = "2026-08-15T01:00:00+00:00"


class ProductionWorkflowE2E:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _content_executor(agent_id, prompt):
        outputs = {
            "05": "PLAN: verified BGC rental carousel",
            "06": (
                "COPY: Monthly rent is PHP 85,000. "
                "Contact MRHOMES for current availability."
            ),
            "07": (
                "DESIGN HANDOFF: clean property carousel, "
                "no invented facts."
            ),
        }
        return outputs[agent_id]

    @staticmethod
    def _qa_executor(status="PASS", reason="Evidence valid."):
        def execute(prompt):
            return {
                "status": status,
                "reason": reason,
                "findings": [],
            }
        return execute

    def _build_review_ready_content(self, prefix):
        brief_service = CampaignBriefService(self.store)
        content_service = ContentProductionService(self.store)

        campaign = self.store.create_campaign({
            "campaign_id": f"CAMPAIGN_{prefix}",
            "title": f"{prefix} Production Campaign",
            "objective": "Produce verified marketing content",
            "status": "DRAFT",
            "priority": "HIGH",
            "owner_agent_id": "01",
            "created_by": "CEO",
        })

        source_task = self.store.create_campaign_task({
            "task_id": f"{prefix}:CMO",
            "campaign_id": campaign["campaign_id"],
            "title": "CMO campaign brief",
            "assigned_agent_id": "01",
            "status": "DONE",
            "output": {"type": "CMO_BRIEF"},
        })

        brief = brief_service.create_from_cmo_output(
            campaign["campaign_id"],
            {
                "title": "Verified BGC Rentals",
                "objective": "Generate qualified rental inquiries",
                "target_audience": {
                    "segment": "BGC renters",
                },
                "key_message": "Use verified listing facts only",
                "channels": ["INSTAGRAM"],
                "call_to_action": "Contact MRHOMES",
                "constraints": {
                    "verified_data_only": True,
                },
                "success_metrics": {
                    "qualified_leads": 5,
                },
            },
            brief_id=f"BRIEF_{prefix}",
            source_task_id=source_task["task_id"],
        )
        brief = brief_service.mark_ready(
            brief["brief_id"]
        )

        content_id = f"CONTENT_{prefix}"
        provisioned = content_service.provision_from_ready_brief(
            campaign["campaign_id"],
            brief["brief_id"],
            {
                "content_id": content_id,
                "title": "BGC Verified Rental",
                "channel": "INSTAGRAM",
                "content_type": "CAROUSEL",
                "priority": "HIGH",
            },
        )

        orchestrator = CampaignWorkflowOrchestrator(
            self.store,
            self._content_executor,
        )
        orchestrator.start_campaign(
            campaign["campaign_id"]
        )

        orchestrator.run_next(
            campaign["campaign_id"]
        )
        content_service.sync_from_tasks(
            content_id
        )

        orchestrator.run_next(
            campaign["campaign_id"]
        )
        content_service.sync_from_tasks(
            content_id
        )

        orchestrator.run_next(
            campaign["campaign_id"]
        )
        workflow = content_service.sync_from_tasks(
            content_id
        )

        if workflow["workflow_status"] != "REVIEW_READY":
            raise AssertionError(
                "E2E_CONTENT_NOT_REVIEW_READY"
            )

        return {
            "campaign": campaign,
            "brief": brief,
            "content_id": content_id,
            "workflow": workflow,
            "provisioned": provisioned,
        }

    def _seed_fact(self, prefix):
        source_id = f"SOURCE_{prefix}"
        self.store.register_data_source({
            "source_id": source_id,
            "source_name": f"{prefix} E2E Source",
            "source_type": "TEST",
            "source_uri": f"test://{prefix.lower()}",
            "trust_level": "PROVIDED",
            "verification_required": True,
            "enabled": True,
            "metadata": {"phase": "2-M"},
        })

        payload = {
            "external_listing_id": prefix,
            "monthly_rent": 85000,
            "currency": "PHP",
        }
        payload_hash = hashlib.sha256(
            repr(sorted(payload.items())).encode("utf-8")
        ).hexdigest()

        ingestion_id = f"INGEST_{prefix}"
        self.store.add_raw_ingestion_record({
            "ingestion_id": ingestion_id,
            "connector_id": f"CONNECTOR_{prefix}",
            "source_id": source_id,
            "external_record_id": prefix,
            "source_reference": f"test://{prefix.lower()}/{prefix}",
            "payload": payload,
            "payload_hash": payload_hash,
            "verification_status": "PROVIDED",
            "retrieved_at": self.store._now(),
            "ingested_at": self.store._now(),
        })

        fact_id = f"FACT_{prefix}_RENT"
        fact_value = "85000"
        fact_hash = hashlib.sha256(
            fact_value.encode("utf-8")
        ).hexdigest()

        self.store.add_fact_version({
            "fact_id": fact_id,
            "fact_version": 1,
            "fact_key": "monthly_rent",
            "fact_value": fact_value,
            "fact_hash": fact_hash,
            "hash_algorithm": "SHA-256",
            "source_type": "TEST",
            "source_ref": source_id,
            "verification_status": "PROVIDED",
            "status": "CURRENT",
            "created_by": "PHASE2M_E2E",
            "created_at": self.store._now(),
        })

        self.store.bind_raw_ingestion_to_fact(
            ingestion_id,
            fact_id,
            1,
            "PROVIDED",
            verified_by="SOURCE_POLICY",
            verification_note="Phase 2-M provided evidence",
        )
        return fact_id

    def _prepare_evidence(self, context, prefix):
        service = FactBindingService(self.store)
        fact_id = self._seed_fact(prefix)

        factual = service.create_claim(
            context["content_id"],
            {
                "claim_id": f"CLAIM_{prefix}_FACT",
                "claim_text": "Monthly rent is PHP 85,000.",
                "claim_type": "FACTUAL",
                "requires_evidence": True,
                "created_by_agent_id": "06",
            },
        )
        service.bind_fact(
            factual["claim_id"],
            fact_id,
            1,
        )
        service.mark_claim_ready(
            factual["claim_id"]
        )

        cta = service.create_claim(
            context["content_id"],
            {
                "claim_id": f"CLAIM_{prefix}_CTA",
                "claim_text": "Contact MRHOMES for current availability.",
                "claim_type": "NON_FACTUAL",
                "requires_evidence": False,
                "created_by_agent_id": "06",
            },
        )
        service.mark_claim_ready(
            cta["claim_id"]
        )

        evidence = service.prepare_for_qa(
            context["content_id"]
        )
        if not evidence["ready_for_qa"]:
            raise AssertionError(
                "E2E_EVIDENCE_NOT_READY"
            )
        context["fact_service"] = service
        context["evidence"] = evidence
        return context

    def _qa(self, context, prefix, status="PASS"):
        service = QAProductionService(
            self.store,
            agent_executor=self._qa_executor(
                status=status,
                reason=f"{prefix} deterministic QA decision.",
            ),
        )
        review = service.create_review(
            context["content_id"],
            {
                "review_id": f"QA_{prefix}",
                "reviewer_agent_id": "09",
            },
        )
        review = service.run_review(
            review["review_id"]
        )
        context["qa_service"] = service
        context["review"] = review
        return context

    def _approve(self, context, prefix, decide=True):
        service = CEOApprovalService(self.store)
        request = service.create_approval(
            context["review"]["review_id"],
            {
                "approval_id": f"CEO_{prefix}",
                "actor": "CEO",
            },
        )
        if decide:
            request = service.decide(
                request["approval_id"],
                approved=True,
                actor="CEO",
                note="Phase 2-M deterministic approval.",
            )
        context["ceo_service"] = service
        context["approval"] = request
        return context

    def _ready_asset(self, context, prefix):
        service = CreativeAssetService(self.store)
        brief = service.create_creative_brief(
            context["content_id"],
            {
                "creative_brief_id": f"CREATIVE_{prefix}",
                "visual_direction": {
                    "style": "clean property editorial",
                },
                "required_assets": [
                    {
                        "asset_id": f"ASSET_{prefix}",
                        "asset_type": "IMAGE",
                        "asset_role": "FEED_MAIN",
                        "width": 1080,
                        "height": 1350,
                    }
                ],
                "brand_rules": {
                    "brand": "MRHOMES",
                    "invent_facts": False,
                },
            },
        )
        brief = service.mark_ready(
            brief["creative_brief_id"]
        )
        asset = service.provision_asset_requests(
            brief["creative_brief_id"]
        )["assets"][0]

        self.store.update_marketing_asset_status(
            asset["asset_id"],
            "GENERATING",
            provider="PHASE2M_TEST",
        )
        self.store.update_marketing_asset_status(
            asset["asset_id"],
            "GENERATED",
            checksum=f"sha256:{prefix.lower()}",
            mime_type="image/png",
        )
        asset = self.store.update_marketing_asset_status(
            asset["asset_id"],
            "READY",
            storage_uri=f"storage://phase2m/{prefix}.png",
            public_url=f"https://example.invalid/{prefix}.png",
        )

        context["creative_service"] = service
        context["creative_brief"] = brief
        context["asset"] = asset
        return context

    def _publisher(self, context, prefix, with_asset=True):
        service = PublisherJobService(self.store)
        payload = {
            "job_id": f"PUB_{prefix}",
            "channel": "INSTAGRAM" if with_asset else "FACEBOOK",
            "target_ref": f"TARGET_{prefix}",
        }
        if with_asset:
            payload["asset_ids"] = [
                context["asset"]["asset_id"]
            ]

        job = service.create_job(
            context["approval"]["approval_id"],
            payload,
        )
        job = service.mark_preview_ready(
            job["job_id"]
        )
        context["publisher_service"] = service
        context["job"] = job
        return context

    def _approved_context(self, prefix, *, with_asset=False):
        context = self._build_review_ready_content(prefix)
        self._prepare_evidence(context, prefix)
        self._qa(context, prefix, "PASS")
        self._approve(context, prefix, True)
        if with_asset:
            self._ready_asset(context, prefix)
        return context

    def _happy_path(self):
        context = self._approved_context(
            "PHASE2M_HAPPY",
            with_asset=True,
        )
        self._publisher(
            context,
            "PHASE2M_HAPPY",
            with_asset=True,
        )

        queue_service = PublishQueueService(
            self.store
        )
        queued = queue_service.enqueue(
            context["job"]["job_id"],
            {
                "queue_id": "QUEUE_PHASE2M_HAPPY",
                "scheduled_for": _NOW,
                "priority": 90,
                "max_attempts": 3,
            },
        )

        agent_gate = None
        try:
            queue_service.claim_next(
                worker_id="06",
                now=_NOW,
            )
        except ValueError as exc:
            agent_gate = str(exc)

        claim = queue_service.claim_next(
            worker_id="10",
            now=_NOW,
            lease_seconds=60,
        )
        dispatched = queue_service.complete_claim(
            claim["queue_id"],
            claim["claim_token"],
            success=True,
            now=_NOW,
        )

        audit = WorkflowAuditRecoveryService(
            self.store
        )
        audit.scan_campaign_integrity(
            context["campaign"]["campaign_id"]
        )
        history = audit.build_operational_history(
            context["campaign"]["campaign_id"]
        )

        dashboard = CampaignDashboardService(
            self.store
        ).build_campaign_snapshot(
            context["campaign"]["campaign_id"]
        )

        return context, {
            "campaign_created": bool(
                context["campaign"]["campaign_id"]
            ),
            "brief_ready":
                context["brief"]["status"] == "READY",
            "content_review_ready":
                context["workflow"]["workflow_status"]
                == "REVIEW_READY",
            "creative_asset_ready":
                context["asset"]["status"] == "READY",
            "fact_binding_ready":
                context["evidence"]["ready_for_qa"],
            "qa_status": context["review"]["status"],
            "ceo_status": context["approval"]["status"],
            "publisher_status":
                context["job"]["status"],
            "queue_status": dispatched["status"],
            "audit_count": len(history["audits"]),
            "dashboard_stage":
                dashboard["summary"]["current_stage"],
            "agent10_authority_gate": agent_gate,
            "queue_id": dispatched["queue_id"],
        }

    def _qa_fail_closed(self):
        context = self._build_review_ready_content(
            "PHASE2M_QA_BLOCK"
        )
        self._prepare_evidence(
            context,
            "PHASE2M_QA_BLOCK",
        )
        self._qa(
            context,
            "PHASE2M_QA_BLOCK",
            "REVISE",
        )

        try:
            CEOApprovalService(
                self.store
            ).create_approval(
                context["review"]["review_id"],
                {
                    "approval_id":
                        "CEO_PHASE2M_QA_BLOCK",
                },
            )
        except ValueError as exc:
            return str(exc)

        raise AssertionError(
            "E2E_QA_FAIL_CLOSED_NOT_ENFORCED"
        )

    def _evidence_drift_fail_closed(self):
        context = self._build_review_ready_content(
            "PHASE2M_EVIDENCE_DRIFT"
        )
        self._prepare_evidence(
            context,
            "PHASE2M_EVIDENCE_DRIFT",
        )
        self._qa(
            context,
            "PHASE2M_EVIDENCE_DRIFT",
            "PASS",
        )
        self._approve(
            context,
            "PHASE2M_EVIDENCE_DRIFT",
            decide=False,
        )

        late = context["fact_service"].create_claim(
            context["content_id"],
            {
                "claim_id":
                    "CLAIM_PHASE2M_EVIDENCE_DRIFT_LATE",
                "claim_text":
                    "Schedule a viewing today.",
                "claim_type": "NON_FACTUAL",
                "requires_evidence": False,
                "created_by_agent_id": "06",
            },
        )
        context["fact_service"].mark_claim_ready(
            late["claim_id"]
        )

        try:
            context["ceo_service"].decide(
                context["approval"]["approval_id"],
                approved=True,
                actor="CEO",
            )
        except ValueError as exc:
            return str(exc)

        raise AssertionError(
            "E2E_EVIDENCE_DRIFT_NOT_ENFORCED"
        )

    def _ceo_revoke_fail_closed(self):
        context = self._approved_context(
            "PHASE2M_REVOKE",
            with_asset=False,
        )
        self._publisher(
            context,
            "PHASE2M_REVOKE",
            with_asset=False,
        )
        context["ceo_service"].revoke(
            context["approval"]["approval_id"],
            actor="CEO",
            note="Phase 2-M revoke gate.",
        )
        validation = (
            context["publisher_service"]
            .validate_job(
                context["job"]["job_id"]
            )
        )
        return validation["reason"]

    def _asset_drift_fail_closed(self):
        context = self._approved_context(
            "PHASE2M_ASSET_DRIFT",
            with_asset=True,
        )
        self._publisher(
            context,
            "PHASE2M_ASSET_DRIFT",
            with_asset=True,
        )
        self.store.update_marketing_asset_status(
            context["asset"]["asset_id"],
            "ARCHIVED",
        )
        validation = (
            context["publisher_service"]
            .validate_job(
                context["job"]["job_id"]
            )
        )
        return validation["reason"]

    def _recovery_revalidation(self):
        context = self._approved_context(
            "PHASE2M_RECOVERY",
            with_asset=False,
        )
        self._publisher(
            context,
            "PHASE2M_RECOVERY",
            with_asset=False,
        )

        queue = PublishQueueService(self.store)
        item = queue.enqueue(
            context["job"]["job_id"],
            {
                "queue_id": "QUEUE_PHASE2M_RECOVERY",
                "scheduled_for": _NOW,
                "max_attempts": 1,
            },
        )
        claim = queue.claim_next(
            worker_id="10",
            now=_NOW,
            lease_seconds=60,
        )
        failed = queue.complete_claim(
            claim["queue_id"],
            claim["claim_token"],
            success=False,
            error="PHASE2M_RECOVERY_FAILURE",
            retry_delay_seconds=60,
            now=_NOW,
        )
        if failed["status"] != "FAILED":
            raise AssertionError(
                "E2E_RECOVERY_FAILURE_NOT_TERMINAL"
            )

        context["ceo_service"].revoke(
            context["approval"]["approval_id"],
            actor="CEO",
            note="Phase 2-M recovery revalidation gate.",
        )

        result = WorkflowAuditRecoveryService(
            self.store
        ).recover_failed_queue(
            item["queue_id"],
            actor="SYSTEM",
            next_attempt_at=_NOW,
        )
        return result["reason"]

    def run(self):
        happy_context, happy = self._happy_path()

        return {
            "happy_path": happy,
            "fail_closed": {
                "qa_fail_closed":
                    self._qa_fail_closed(),
                "ceo_revoke_fail_closed":
                    self._ceo_revoke_fail_closed(),
                "evidence_drift_fail_closed":
                    self._evidence_drift_fail_closed(),
                "asset_drift_fail_closed":
                    self._asset_drift_fail_closed(),
                "agent10_authority_gate":
                    happy["agent10_authority_gate"],
                "recovery_revalidation":
                    self._recovery_revalidation(),
            },
            "persistence": {
                "campaign_id":
                    happy_context["campaign"]["campaign_id"],
                "content_id":
                    happy_context["content_id"],
                "approval_id":
                    happy_context["approval"]["approval_id"],
                "publisher_job_id":
                    happy_context["job"]["job_id"],
                "queue_id":
                    happy["queue_id"],
            },
        }
