# -*- coding: utf-8 -*-
"""Mandatory LIVE preflight orchestration. No provider publishing occurs here."""
from publish_queue_service import PublishQueueService
from publisher_job_service import PublisherJobService
from workflow_audit_recovery_service import WorkflowAuditRecoveryService


class LivePreflightService:
    def __init__(self, store, *, safety_service, confirm_service, health_service, credential_resolver, execution_service, audit_service=None):
        self.store=store; self.safety=safety_service; self.confirms=confirm_service; self.health=health_service; self.resolver=credential_resolver; self.execution=execution_service
        self.queue=PublishQueueService(store); self.jobs=PublisherJobService(store); self.audit=audit_service or WorkflowAuditRecoveryService(store)

    def validate(self, *, queue_id, attempt_ordinal, confirm_id, credential_ref, credential_metadata, now=None):
        item=self.queue.get(queue_id)
        if item is None: raise ValueError("PUBLISH_QUEUE_NOT_FOUND")
        job=self.jobs.get_job(item["job_id"])
        if job is None: raise ValueError("PUBLISHER_JOB_NOT_FOUND")
        try:
            self.safety.check(job["channel"], job.get("target_ref", ""))
            validation=self.jobs.validate_job(job["job_id"])
            if not validation.get("valid"): raise ValueError(validation.get("reason") or "PUBLISHER_JOB_INVALID")
            job=validation["job"]
            confirm=self.confirms.validate_for_claim(confirm_id,queue_id=queue_id,attempt_ordinal=attempt_ordinal,now=now,job=job)
            self.health.require_healthy(credential_ref,now=now)
            self.health.revalidate_local(job["channel"],credential_ref,credential_metadata)
            resolved=self.resolver.resolve(job["channel"],credential_ref,credential_metadata)
            # Contract gate: a LIVE adapter must already be explicitly registered.
            adapter=self.execution.registry.resolve(job["channel"],"LIVE")
            caps=adapter.capabilities()
            if str(caps.get("execution_mode","")).upper()!="LIVE": raise ValueError("LIVE_ADAPTER_CONTRACT_INVALID")
            validate_configuration = getattr(adapter, "validate_configuration", None)
            if callable(validate_configuration):
                validate_configuration()
            self.audit.record_audit(entity_type="PUBLISH_QUEUE",entity_id=str(queue_id),event_type="LIVE_PREFLIGHT_PASSED",actor="SYSTEM",snapshot={"job_id":job["job_id"],"channel":job["channel"],"attempt_ordinal":int(attempt_ordinal),"confirm_id":str(confirm_id),"credential":resolved["safe_context"]})
            return {"valid":True,"queue":item,"job":job,"confirm":confirm,"credential_safe_context":resolved["safe_context"],"_runtime_secret":resolved["secret"]}
        except ValueError as exc:
            self.audit.record_audit(entity_type="PUBLISH_QUEUE",entity_id=str(queue_id),event_type="LIVE_PREFLIGHT_BLOCKED",severity="WARN",actor="SYSTEM",message=str(exc),snapshot={"job_id":job.get("job_id",""),"channel":job.get("channel",""),"attempt_ordinal":int(attempt_ordinal),"confirm_id":str(confirm_id)})
            raise
