# -*- coding: utf-8 -*-
"""Phase 3-A publishing execution bridge (NO_NETWORK / MOCK-ONLY)."""

from __future__ import annotations
from credential_health_service import CredentialHealthService

from publisher_job_service import PublisherJobService
from publisher_adapter_registry import PublisherAdapterRegistry
from mock_publisher_adapter import MockPublisherAdapter
from wordpress_mock_publisher_adapter import (
    WordPressMockPublisherAdapter,
)
from facebook_mock_publisher_adapter import (
    FacebookMockPublisherAdapter,
)
from instagram_mock_publisher_adapter import (
    InstagramMockPublisherAdapter,
)
from telegram_mock_publisher_adapter import (
    TelegramMockPublisherAdapter,
)
from wordpress_real_adapter import WordPressRealAdapter, wordpress_urllib_sender
from facebook_graph_transport import (
    FacebookGraphTransport,
    FacebookLiveHttpClient,
    facebook_urllib_sender,
)
from facebook_real_publisher_adapter import FacebookRealPublisherAdapter
from credential_resolver import CredentialResolver
from runtime_secret_provider import EnvSecretProvider
from live_http_transport import LiveHttpTransport
from live_publishing_safety_service import LivePublishingSafetyService
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_NO_NETWORK,
    EXECUTION_MODE_LIVE,
    SUPPORTED_CHANNELS,
    derive_idempotency_key,
    validate_publish_request,
    validate_publish_result,
)
from credential_security_service import (
    CredentialSecurityService,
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
                if channel == "WORDPRESS":
                    registry.register(
                        WordPressMockPublisherAdapter()
                    )
                elif channel == "FACEBOOK":
                    registry.register(
                        FacebookMockPublisherAdapter()
                    )
                elif channel == "INSTAGRAM":
                    registry.register(
                        InstagramMockPublisherAdapter()
                    )
                elif channel == "TELEGRAM":
                    registry.register(
                        TelegramMockPublisherAdapter()
                    )
                else:
                    registry.register(
                        MockPublisherAdapter(
                            channel
                        )
                    )
            import os
            registry.register(
                WordPressRealAdapter(
                    credential_resolver=CredentialResolver(secret_provider=EnvSecretProvider()),
                    transport=LiveHttpTransport(sender=wordpress_urllib_sender),
                    base_url=os.environ.get("WORDPRESS_BASE_URL", ""),
                    safety_service=LivePublishingSafetyService(store),
                )
            )

            facebook_graph_version = str(
                os.environ.get(
                    "META_GRAPH_API_VERSION",
                    "",
                )
                or ""
            ).strip()
            facebook_graph_base_url = str(
                os.environ.get(
                    "META_GRAPH_BASE_URL",
                    "",
                )
                or ""
            ).strip()
            if facebook_graph_version and facebook_graph_base_url:
                registry.register(
                    FacebookRealPublisherAdapter(
                        credential_resolver=CredentialResolver(
                            secret_provider=EnvSecretProvider()
                        ),
                        transport=FacebookGraphTransport(
                            http_client=FacebookLiveHttpClient(
                                LiveHttpTransport(
                                    sender=facebook_urllib_sender
                                )
                            ),
                            graph_base_url=facebook_graph_base_url,
                            graph_api_version=facebook_graph_version,
                        ),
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
        credential_metadata=None,
        execution_mode=EXECUTION_MODE_NO_NETWORK,
    ):
        job = self._validated_job(
            job_id
        )
        key = derive_idempotency_key(
            job
        )

        credential_ref = str(
            credential_ref or ""
        ).strip()
        credential_context = {}

        if credential_ref:
            legacy_ref = (
                "credential-ref://mock/"
                + str(
                    job["channel"]
                ).strip().lower()
            )
            if (
                credential_metadata is None
                and credential_ref == legacy_ref
            ):
                # Phase 3-A compatibility seam.
                # Still NO_NETWORK and never resolves a secret.
                credential_context = {
                    "valid": True,
                    "channel": job["channel"],
                    "legacy_phase3a": True,
                    "secret_resolved": False,
                    "network_used": False,
                }
                safe_credential_ref = (
                    credential_ref
                )
            else:
                credential_context = (
                    CredentialSecurityService()
                    .validate(
                        channel=job["channel"],
                        credential_ref=
                            credential_ref,
                        credential_metadata=
                            credential_metadata,
                    )
                )
                safe_credential_ref = (
                    credential_context[
                        "credential_ref_redacted"
                    ]
                )
        else:
            if credential_metadata:
                raise ValueError(
                    "CREDENTIAL_REFERENCE_REQUIRED"
                )
            safe_credential_ref = ""

        request = {
            "request_id":
                f"EXEC-{key}",
            "execution_mode":
                str(execution_mode or EXECUTION_MODE_NO_NETWORK).strip().upper(),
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
                safe_credential_ref,
            "credential_context":
                credential_context,
            "metadata":
                dict(
                    metadata or {}
                ),
        }
        return validate_publish_request(
            request
        )

    def check_live_credential_health(
        self,
        channel,
        *,
        credential_ref,
        credential_metadata,
    ):
        adapter = self.registry.resolve(channel, EXECUTION_MODE_LIVE)
        checker = getattr(adapter, "health_check", None)
        if not callable(checker):
            raise ValueError("LIVE_CREDENTIAL_HEALTH_UNSUPPORTED")
        validate_configuration = getattr(adapter, "validate_configuration", None)
        if callable(validate_configuration):
            validate_configuration()
        return checker(credential_ref, credential_metadata)

    def execute(
        self,
        job_id,
        metadata=None,
        credential_ref="",
        credential_metadata=None,
        execution_mode=EXECUTION_MODE_NO_NETWORK,
    ):
        request = self.build_request(
            job_id,
            metadata=metadata,
            credential_ref=credential_ref,
            credential_metadata=
                credential_metadata,
            execution_mode=execution_mode,
        )
        adapter = self.registry.resolve(
            request["channel"],
            request["execution_mode"],
        )

        if str(adapter.execution_mode).strip().upper() != request["execution_mode"]:
            raise ValueError("NETWORK_MODE_FORBIDDEN")

        credential_lifecycle = None
        try:
            if request["execution_mode"] == EXECUTION_MODE_LIVE and hasattr(adapter, "execute_live"):
                if request["channel"] == "FACEBOOK":
                    health_evidence = self.check_live_credential_health(
                        request["channel"],
                        credential_ref=credential_ref,
                        credential_metadata=(credential_metadata or {}),
                    )
                    lifecycle_service = CredentialHealthService(self.store)
                    credential_lifecycle = lifecycle_service.evaluate_lifecycle(
                        channel=request["channel"],
                        credential_ref=credential_ref,
                        provider_identity_verified=bool(
                            health_evidence.get("provider_identity_verified")
                        ),
                        target_binding_verified=bool(
                            health_evidence.get("target_binding_verified")
                        ),
                        secret_resolved=bool(
                            health_evidence.get("secret_resolved")
                        ),
                        scope_status=str(
                            health_evidence.get("scope_status") or ""
                        ),
                        expires_at=health_evidence.get("expires_at"),
                        expiry_source=str(
                            health_evidence.get("expiry_source") or ""
                        ),
                        rotation_status=str(
                            health_evidence.get("rotation_status") or ""
                        ),
                        checked_at=health_evidence.get("checked_at"),
                    )
                    lifecycle_service.require_live_allowed(
                        credential_lifecycle
                    )
                raw_result = adapter.execute_live(
                    request,
                    credential_ref=credential_ref,
                    credential_metadata=credential_metadata,
                )
            else:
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

        response = {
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
        if credential_lifecycle is not None:
            response["credential_lifecycle"] = credential_lifecycle
        return response
