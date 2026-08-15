# -*- coding: utf-8 -*-
"""Phase 3-A publishing execution bridge (NO_NETWORK / MOCK-ONLY)."""

from __future__ import annotations

from publisher_job_service import PublisherJobService
from publisher_adapter_registry import PublisherAdapterRegistry
from mock_publisher_adapter import MockPublisherAdapter
from publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    SUPPORTED_CHANNELS,
    derive_idempotency_key,
    validate_publish_request,
    validate_publish_result,
)


class PublishingExecutionService:
    def __init__(
        self,
        store,
        registry=None,
    ):
        self.store = store
        self.publisher_jobs = (
            PublisherJobService(store)
        )
        if registry is None:
            registry = (
                PublisherAdapterRegistry()
            )
            for channel in sorted(
                SUPPORTED_CHANNELS
            ):
                registry.register(
                    MockPublisherAdapter(
                        channel
                    )
                )
        self.registry = registry

    def _validated_job(self, job_id):
        validation = (
            self.publisher_jobs
            .validate_job(job_id)
        )
        if not validation["valid"]:
            raise ValueError(
                validation["reason"]
            )

        job = validation["job"]
        if str(
            job.get(
                "publisher_agent_id",
                "",
            )
        ).strip() not in {
            "10",
            "Agent 10",
        }:
            raise ValueError(
                "PUBLISHER_AGENT10_REQUIRED"
            )
        return job

    def build_request(
        self,
        job_id,
        metadata=None,
        credential_ref="",
    ):
        job = self._validated_job(
            job_id
        )
        key = derive_idempotency_key(
            job
        )

        request = {
            "request_id":
                f"EXEC-{key}",
            "execution_mode":
                EXECUTION_MODE_NO_NETWORK,
            "channel":
                job["channel"],
            "job_id":
                job["job_id"],
            "campaign_id":
                job["campaign_id"],
            "content_id":
                job["content_id"],
            "content_version":
                int(
                    job[
                        "content_version"
                    ]
                ),
            "content_hash":
                job["content_hash"],
            "approval_id":
                job["approval_id"],
            "target_ref":
                job.get(
                    "target_ref",
                    "",
                ),
            "preview_payload":
                job["preview_payload"],
            "preview_payload_hash":
                job[
                    "preview_payload_hash"
                ],
            "idempotency_key":
                key,
            "publisher_agent_id":
                job["publisher_agent_id"],
            "asset_snapshot":
                job.get(
                    "asset_snapshot",
                    [],
                ),
            "credential_ref":
                str(
                    credential_ref or ""
                ).strip(),
            "metadata":
                dict(
                    metadata or {}
                ),
        }
        return validate_publish_request(
            request
        )

    def execute(
        self,
        job_id,
        metadata=None,
        credential_ref="",
    ):
        request = self.build_request(
            job_id,
            metadata=metadata,
            credential_ref=credential_ref,
        )
        adapter = self.registry.resolve(
            request["channel"]
        )

        if (
            str(adapter.execution_mode)
            != EXECUTION_MODE_NO_NETWORK
        ):
            raise ValueError(
                "NETWORK_MODE_FORBIDDEN"
            )

        try:
            raw_result = adapter.execute(
                request
            )
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(
                "ADAPTER_EXECUTION_FAILED"
            ) from exc

        result = validate_publish_result(
            raw_result
        )

        if (
            result["request_id"]
            != request["request_id"]
            or result["channel"]
            != request["channel"]
            or result["idempotency_key"]
            != request["idempotency_key"]
        ):
            raise ValueError(
                "ADAPTER_EXECUTION_FAILED"
            )

        return {
            "request": request,
            "adapter": {
                "adapter_id":
                    adapter.adapter_id,
                "channel":
                    adapter.channel,
                "execution_mode":
                    adapter.execution_mode,
                "capabilities":
                    adapter.capabilities(),
            },
            "result": result,
        }
