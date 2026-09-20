import hashlib
import json

from channel_content_adapter_service import SUPPORTED_CHANNELS
from content_repurposing_service import (
    REPURPOSING_CONTRACT_VERSION,
    SUPPORTED_REPURPOSE_MODES,
)
from creative_variant_service import (
    CREATIVE_VARIANT_CONTRACT_VERSION,
    DIMENSION_CHANGED_FIELDS,
    SUPPORTED_VARIANT_DIMENSIONS,
)


class ComposerDraftService:
    SCHEMA_VERSION = "OPS003_COMPOSER_SNAPSHOT_V1"

    def __init__(self, store):
        self.store = store

    @staticmethod
    def _canonical_json(value):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    @classmethod
    def _sha256_json(cls, value):
        return hashlib.sha256(
            cls._canonical_json(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _sha256_text(value):
        return hashlib.sha256(
            str(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _normalize_master_content(value):
        if not isinstance(value, dict):
            raise ValueError("COMPOSER_MASTER_CONTENT_REQUIRED")

        return {
            "title": str(value.get("title") or "").strip(),
            "body": str(value.get("body") or ""),
            "cta": str(value.get("cta") or "").strip(),
            "url": str(value.get("url") or "").strip(),
            "hashtags": [
                str(item).strip()
                for item in (value.get("hashtags") or [])
                if str(item).strip()
            ],
        }

    @staticmethod
    def _normalize_channels(value):
        if not isinstance(value, dict) or not value:
            raise ValueError("COMPOSER_CHANNELS_REQUIRED")

        normalized = {}

        for channel, payload in value.items():
            name = str(channel or "").strip().upper()

            if name not in SUPPORTED_CHANNELS:
                raise ValueError(
                    f"COMPOSER_CHANNEL_UNSUPPORTED:{name}"
                )

            if not isinstance(payload, dict):
                raise ValueError(
                    f"COMPOSER_CHANNEL_PAYLOAD_INVALID:{name}"
                )

            normalized[name] = json.loads(
                json.dumps(payload, ensure_ascii=False)
            )

        return normalized

    @staticmethod
    def _normalize_repurposing_provenance(
        value,
        *,
        content_id,
        base_version,
    ):
        if value is None:
            return None

        if not isinstance(value, dict):
            raise ValueError(
                "REPURPOSING_PROVENANCE_INVALID"
            )

        contract_version = str(
            value.get("contract_version") or ""
        ).strip()

        if contract_version != REPURPOSING_CONTRACT_VERSION:
            raise ValueError(
                "REPURPOSING_CONTRACT_VERSION_MISMATCH"
            )

        mode = str(
            value.get("mode") or ""
        ).strip().upper()

        if mode not in SUPPORTED_REPURPOSE_MODES:
            raise ValueError(
                "REPURPOSING_MODE_UNSUPPORTED:" + mode
            )

        repurpose_hash = str(
            value.get("repurpose_hash") or ""
        ).strip()

        if not repurpose_hash:
            raise ValueError(
                "REPURPOSING_HASH_REQUIRED"
            )

        source = value.get("source_binding")
        if not isinstance(source, dict):
            raise ValueError(
                "REPURPOSING_SOURCE_BINDING_REQUIRED"
            )

        source_content_id = str(
            source.get("content_id") or ""
        ).strip()
        source_version = int(
            source.get("source_content_version") or 0
        )
        source_hash = str(
            source.get("source_content_hash") or ""
        ).strip()

        if source_content_id != str(content_id):
            raise ValueError(
                "REPURPOSING_SOURCE_CONTENT_MISMATCH"
            )

        if source_version != int(base_version):
            raise ValueError(
                "REPURPOSING_SOURCE_VERSION_MISMATCH"
            )

        if not source_hash:
            raise ValueError(
                "REPURPOSING_SOURCE_HASH_REQUIRED"
            )

        return {
            "contract_version": contract_version,
            "mode": mode,
            "repurpose_hash": repurpose_hash,
            "source_binding": {
                "content_id": source_content_id,
                "source_content_version": source_version,
                "source_content_hash": source_hash,
            },
            "loaded_from_preview": bool(
                value.get("loaded_from_preview", True)
            ),
            "human_editable": True,
        }

    @staticmethod
    def _normalize_creative_variant_provenance(
        value,
        *,
        content_id,
        base_version,
    ):
        if value is None:
            return None

        if not isinstance(value, dict):
            raise ValueError(
                "CREATIVE_VARIANT_PROVENANCE_INVALID"
            )

        contract_version = str(
            value.get("contract_version") or ""
        ).strip()

        if (
            contract_version
            != CREATIVE_VARIANT_CONTRACT_VERSION
        ):
            raise ValueError(
                "CREATIVE_VARIANT_CONTRACT_VERSION_MISMATCH"
            )

        dimension = str(
            value.get("dimension") or ""
        ).strip().upper()

        if dimension not in SUPPORTED_VARIANT_DIMENSIONS:
            raise ValueError(
                "CREATIVE_VARIANT_DIMENSION_UNSUPPORTED:"
                + dimension
            )

        variant_set_id = str(
            value.get("variant_set_id") or ""
        ).strip()

        variant_set_hash = str(
            value.get("variant_set_hash") or ""
        ).strip()

        selected_variant_id = str(
            value.get("selected_variant_id") or ""
        ).strip()

        selected_variant_hash = str(
            value.get("selected_variant_hash") or ""
        ).strip()

        selected_label = str(
            value.get("selected_label") or ""
        ).strip()

        selected_role = str(
            value.get("selected_role") or ""
        ).strip().upper()

        changed_fields = [
            str(item).strip()
            for item in (
                value.get("changed_fields") or []
            )
            if str(item).strip()
        ]

        experiment_mapping = str(
            value.get("experiment_mapping") or ""
        ).strip().upper()

        if not variant_set_id:
            raise ValueError(
                "CREATIVE_VARIANT_SET_ID_REQUIRED"
            )

        if not variant_set_hash:
            raise ValueError(
                "CREATIVE_VARIANT_SET_HASH_REQUIRED"
            )

        if not selected_variant_id:
            raise ValueError(
                "CREATIVE_VARIANT_SELECTED_ID_REQUIRED"
            )

        if not selected_variant_hash:
            raise ValueError(
                "CREATIVE_VARIANT_SELECTED_HASH_REQUIRED"
            )

        if selected_role not in {
            "CONTROL",
            "TREATMENT",
        }:
            raise ValueError(
                "CREATIVE_VARIANT_SELECTED_ROLE_INVALID"
            )

        expected_field = (
            DIMENSION_CHANGED_FIELDS[
                dimension
            ][0]
        )

        if selected_role == "CONTROL":
            if changed_fields:
                raise ValueError(
                    "CREATIVE_VARIANT_CONTROL_CHANGED_FIELDS_INVALID"
                )
        else:
            if changed_fields != [
                expected_field
            ]:
                raise ValueError(
                    "CREATIVE_VARIANT_SINGLE_VARIABLE_GUARD_FAILED:"
                    + ",".join(
                        changed_fields
                    )
                )

        source = value.get(
            "source_binding"
        )

        if not isinstance(source, dict):
            raise ValueError(
                "CREATIVE_VARIANT_SOURCE_BINDING_REQUIRED"
            )

        source_content_id = str(
            source.get("content_id") or ""
        ).strip()

        source_version = int(
            source.get(
                "source_content_version"
            )
            or 0
        )

        source_hash = str(
            source.get(
                "source_content_hash"
            )
            or ""
        ).strip()

        if source_content_id != str(content_id):
            raise ValueError(
                "CREATIVE_VARIANT_SOURCE_CONTENT_MISMATCH"
            )

        if source_version != int(base_version):
            raise ValueError(
                "CREATIVE_VARIANT_SOURCE_VERSION_MISMATCH"
            )

        if not source_hash:
            raise ValueError(
                "CREATIVE_VARIANT_SOURCE_HASH_REQUIRED"
            )

        return {
            "contract_version":
                contract_version,
            "variant_set_id":
                variant_set_id,
            "variant_set_hash":
                variant_set_hash,
            "dimension":
                dimension,
            "experiment_mapping":
                experiment_mapping,
            "selected_variant_id":
                selected_variant_id,
            "selected_variant_hash":
                selected_variant_hash,
            "selected_label":
                selected_label,
            "selected_role":
                selected_role,
            "changed_fields":
                changed_fields,
            "source_binding": {
                "content_id":
                    source_content_id,
                "source_content_version":
                    source_version,
                "source_content_hash":
                    source_hash,
            },
            "loaded_from_preview":
                bool(
                    value.get(
                        "loaded_from_preview",
                        True,
                    )
                ),
            "human_editable":
                True,
            "experiment_authority":
                False,
            "winner_auto_deployment":
                False,
        }

    @staticmethod
    def _row_dict(row):
        return dict(row) if row is not None else None

    def save_draft(
        self,
        content_id,
        *,
        base_version,
        master_content,
        channels,
        repurposing_provenance=None,
        creative_variant_provenance=None,
        created_by="COMPOSER_UI",
    ):
        content_id = str(content_id or "").strip()

        if not content_id:
            raise ValueError("CONTENT_ID_REQUIRED")

        base_version = int(base_version or 0)
        if base_version < 1:
            raise ValueError("COMPOSER_BASE_VERSION_REQUIRED")

        master = self._normalize_master_content(master_content)
        channel_payloads = self._normalize_channels(channels)

        provenance = self._normalize_repurposing_provenance(
            repurposing_provenance,
            content_id=content_id,
            base_version=base_version,
        )

        creative_variant = (
            self._normalize_creative_variant_provenance(
                creative_variant_provenance,
                content_id=content_id,
                base_version=base_version,
            )
        )

        with self.store._connect() as conn:
            workflow_row = conn.execute(
                '''
                SELECT *
                FROM marketing_content_workflows
                WHERE content_id = ?
                LIMIT 1
                ''',
                (content_id,),
            ).fetchone()

            if workflow_row is None:
                raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

            workflow = self._row_dict(workflow_row)
            current_version = int(
                workflow.get("current_version", 0) or 0
            )

            if current_version != base_version:
                raise ValueError(
                    "STALE_CONTENT_BASE_VERSION: "
                    f"base={base_version}, "
                    f"current={current_version}"
                )

            latest_row = conn.execute(
                '''
                SELECT *
                FROM content_objects
                WHERE content_id = ?
                ORDER BY content_version DESC
                LIMIT 1
                ''',
                (content_id,),
            ).fetchone()

            if latest_row is None:
                raise ValueError("CONTENT_VERSION_NOT_FOUND")

            latest = self._row_dict(latest_row)
            latest_version = int(latest["content_version"])

            if latest_version != base_version:
                raise ValueError(
                    "STALE_CONTENT_BASE_VERSION: "
                    f"base={base_version}, "
                    f"latest={latest_version}"
                )

            if provenance is not None:
                source_hash = str(
                    provenance[
                        "source_binding"
                    ][
                        "source_content_hash"
                    ]
                    or ""
                ).strip()

                current_source_hash = str(
                    latest.get(
                        "content_hash",
                        "",
                    )
                    or ""
                ).strip()

                if source_hash != current_source_hash:
                    raise ValueError(
                        "REPURPOSING_SOURCE_HASH_MISMATCH"
                    )

            if creative_variant is not None:
                variant_source_hash = str(
                    creative_variant[
                        "source_binding"
                    ][
                        "source_content_hash"
                    ]
                    or ""
                ).strip()

                current_source_hash = str(
                    latest.get(
                        "content_hash",
                        "",
                    )
                    or ""
                ).strip()

                if (
                    variant_source_hash
                    != current_source_hash
                ):
                    raise ValueError(
                        "CREATIVE_VARIANT_SOURCE_HASH_MISMATCH"
                    )

            publisher_job = conn.execute(
                '''
                SELECT job_id, status
                FROM marketing_publisher_jobs
                WHERE content_id = ?
                  AND content_version = ?
                LIMIT 1
                ''',
                (content_id, base_version),
            ).fetchone()

            if publisher_job is not None:
                raise ValueError(
                    "COMPOSER_DRAFT_PUBLISHER_JOB_EXISTS"
                )

            next_version = base_version + 1

            snapshot = {
                "schema_version": self.SCHEMA_VERSION,
                "content_id": content_id,
                "base_version": base_version,
                "saved_version": next_version,
                "master_content": master,
                "channels": channel_payloads,
            }

            if provenance is not None:
                snapshot[
                    "repurposing_provenance"
                ] = provenance

            if creative_variant is not None:
                snapshot[
                    "creative_variant_provenance"
                ] = creative_variant

            snapshot_hash = self._sha256_json(snapshot)

            try:
                existing_metadata = json.loads(
                    workflow.get("metadata_json") or "{}"
                )
            except Exception as exc:
                raise ValueError(
                    "CONTENT_METADATA_INVALID"
                ) from exc

            if not isinstance(existing_metadata, dict):
                raise ValueError("CONTENT_METADATA_INVALID")

            metadata = dict(existing_metadata)
            metadata.update({
                "composer_snapshot": snapshot,
                "composer_snapshot_hash": snapshot_hash,
                "composer_snapshot_schema": self.SCHEMA_VERSION,
            })

            if provenance is not None:
                metadata["repurposing"] = provenance
            else:
                metadata.pop(
                    "repurposing",
                    None,
                )

            if creative_variant is not None:
                metadata[
                    "creative_variant"
                ] = creative_variant
            else:
                metadata.pop(
                    "creative_variant",
                    None,
                )

            content_body = master["body"]
            content_hash = self._sha256_text(content_body)
            now = self.store._now()

            conn.execute(
                '''
                UPDATE content_objects
                SET status = 'SUPERSEDED'
                WHERE content_id = ?
                  AND content_version < ?
                ''',
                (content_id, next_version),
            )

            conn.execute(
                '''
                INSERT INTO content_objects (
                    content_id,
                    content_version,
                    content_body,
                    content_hash,
                    hash_algorithm,
                    created_by,
                    created_at,
                    status
                )
                VALUES (?, ?, ?, ?, 'SHA-256', ?, ?, 'CURRENT')
                ''',
                (
                    content_id,
                    next_version,
                    content_body,
                    content_hash,
                    str(created_by or "COMPOSER_UI"),
                    now,
                ),
            )

            conn.execute(
                '''
                UPDATE marketing_content_workflows
                SET workflow_status = 'DRAFT',
                    current_version = ?,
                    metadata_json = ?,
                    updated_at = ?
                WHERE content_id = ?
                ''',
                (
                    next_version,
                    json.dumps(
                        metadata,
                        ensure_ascii=False,
                    ),
                    now,
                    content_id,
                ),
            )

            conn.commit()

        return {
            "content_id": content_id,
            "base_version": base_version,
            "saved_version": next_version,
            "content_hash": content_hash,
            "composer_snapshot_hash": snapshot_hash,
            "workflow_status": "DRAFT",
            "snapshot": snapshot,
            "repurposing": provenance,
            "creative_variant": creative_variant,
            "governance": {
                "qa_created": False,
                "ceo_approval_created": False,
                "publisher_job_created": False,
                "provider_write_requested": False,
                "publisher_execution_requested": False,
            },
        }
