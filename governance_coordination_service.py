from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from typing import Any, Iterable

from src.foundations.governance_coordination_contracts import (
    GOVERNANCE_COORDINATION_AUTHORITY,
    GOVERNANCE_QUEUE_DOMAINS,
    GOVERNANCE_QUEUE_REQUIRED_FIELDS,
    OPS011_GOVERNANCE_COORDINATION_CONTRACT_VERSION,
)


def _string(value: Any) -> str:
    return "" if value is None else str(value)


def _first(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = record.get(key)
        if value not in (None, "", [], {}):
            return value
    return None


def _canonical_status(value: Any) -> str:
    raw = _string(value).strip().upper()
    mapping = {
        "PENDING": "PENDING",
        "PENDING_REVIEW": "PENDING",
        "AWAITING_APPROVAL": "PENDING",
        "PROPOSED": "PENDING",
        "UNDER_REVIEW": "PENDING",
        "READY": "READY",
        "REVIEW_READY": "READY",
        "IMPACT_PREVIEW_READY": "READY",
        "EXECUTION_READY": "READY",
        "PREVIEW_READY": "READY",
        "PASS": "READY",
        "APPROVED": "APPROVED",
        "APPROVED_FOR_FUTURE_PROMOTION": "APPROVED",
        "REJECTED": "REJECTED",
        "REVISE": "REJECTED",
        "REVOKED": "REVOKED",
        "BLOCK": "BLOCKED",
        "BLOCKED": "BLOCKED",
        "FAILED": "BLOCKED",
        "VERIFIED": "COMPLETED",
        "COMPLETED": "COMPLETED",
        "DELIVERED": "COMPLETED",
        "CANCELLED": "CANCELLED",
        "DISMISSED": "DISMISSED",
        "SUPERSEDED": "SUPERSEDED",
    }
    if raw in mapping:
        return mapping[raw]
    return "PENDING" if not raw else "READY"


def _safe_evidence_refs(record: dict[str, Any]) -> list[str]:
    refs = _first(
        record,
        "evidence_refs",
        "evidence_snapshot_ids",
        "evidence_ids",
        "source_refs",
    )
    if refs is None:
        return []
    if isinstance(refs, (str, int, float)):
        refs = [refs]
    if not isinstance(refs, (list, tuple, set)):
        return []

    output = []
    for item in refs:
        if isinstance(item, dict):
            candidate = _first(
                item,
                "evidence_ref",
                "evidence_id",
                "snapshot_id",
                "source_ref",
                "id",
            )
        else:
            candidate = item
        value = _string(candidate).strip()
        if value and value not in output:
            output.append(value)
    return output[:20]


def _iter_dicts(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from _iter_dicts(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from _iter_dicts(nested)


def _records_by_id(
    payload: Any,
    id_keys: tuple[str, ...],
) -> list[dict[str, Any]]:
    records = []
    seen = set()
    for record in _iter_dicts(payload):
        source_ref = _first(record, *id_keys)
        if source_ref in (None, ""):
            continue
        key = _string(source_ref)
        if key in seen:
            continue
        seen.add(key)
        records.append(record)
    return records


def _decision_id(domain: str, source_ref: str) -> str:
    raw = f"{domain}:{source_ref}"
    return "GOV-" + sha256(
        raw.encode("utf-8")
    ).hexdigest()[:20]


def _item(
    *,
    domain: str,
    source_ref: Any,
    status: Any,
    required_role: str,
    actions: list[str],
    record: dict[str, Any],
    summary: str,
) -> dict[str, Any]:
    source = _string(source_ref).strip()
    item = {
        "decision_id": _decision_id(domain, source),
        "domain": domain,
        "source_ref": source,
        "status": _canonical_status(status),
        "required_role": required_role,
        "available_actions": list(dict.fromkeys(actions)),
        "evidence_refs": _safe_evidence_refs(record),
        "created_at": _string(_first(
            record,
            "created_at",
            "observed_at",
            "requested_at",
            "proposed_at",
        )),
        "updated_at": _string(_first(
            record,
            "updated_at",
            "decided_at",
            "reviewed_at",
            "last_updated",
            "created_at",
            "observed_at",
        )),
        "campaign_id": _string(
            _first(record, "campaign_id")
        ),
        "content_id": _string(
            _first(record, "content_id", "content_ref")
        ),
        "content_version": _first(
            record, "content_version", "version"
        ),
        "channel": _string(_first(record, "channel")),
        "priority": _string(
            _first(record, "priority", "urgency")
        ),
        "summary": summary,
        "blocking_reason": _string(_first(
            record,
            "blocking_reason",
            "reason",
            "error",
        )),
        "source_version": _string(_first(
            record,
            "source_version",
            "analysis_version",
            "contract_version",
        )),
    }

    for field in GOVERNANCE_QUEUE_REQUIRED_FIELDS:
        assert field in item

    return item


class GovernanceCoordinationService:
    contract_version = (
        OPS011_GOVERNANCE_COORDINATION_CONTRACT_VERSION
    )

    @staticmethod
    def authority() -> dict[str, bool]:
        return deepcopy(GOVERNANCE_COORDINATION_AUTHORITY)

    def build_decision_queue(
        self,
        *,
        campaign_dashboard: Any = None,
        optimization_dashboard: Any = None,
        comments: Any = None,
        lead_candidates: Any = None,
    ) -> dict[str, Any]:
        items: list[dict[str, Any]] = []

        for record in _records_by_id(
            campaign_dashboard,
            ("review_id",),
        ):
            raw = _string(
                _first(record, "status", "qa_status", "decision")
            ).upper()
            actions = ["VIEW"] if raw in {
                "PASS", "BLOCK", "REVISE", "COMPLETED"
            } else ["VIEW", "RUN_QA"]
            items.append(_item(
                domain="QA_REVIEW",
                source_ref=_first(record, "review_id"),
                status=raw,
                required_role="QA",
                actions=actions,
                record=record,
                summary="QA review for canonical content workflow",
            ))

        for record in _records_by_id(
            campaign_dashboard,
            ("approval_id",),
        ):
            raw = _string(_first(record, "status")).upper()
            actions = ["VIEW"]
            if raw == "PENDING":
                actions += ["APPROVE", "REJECT"]
            elif raw == "APPROVED":
                actions += ["REVOKE", "CREATE_PUBLISHER_JOB"]
            items.append(_item(
                domain="CEO_APPROVAL",
                source_ref=_first(record, "approval_id"),
                status=raw,
                required_role="CEO",
                actions=actions,
                record=record,
                summary="CEO approval bound to QA/content evidence",
            ))

        for record in _records_by_id(
            campaign_dashboard,
            ("job_id", "publisher_job_id"),
        ):
            raw = _string(_first(record, "status")).upper()
            actions = ["VIEW"]
            if raw == "READY":
                actions += ["VALIDATE", "CANCEL"]
            elif raw == "PREVIEW_READY":
                actions += ["CANCEL"]
            items.append(_item(
                domain="PUBLISHER_JOB",
                source_ref=_first(
                    record,
                    "job_id",
                    "publisher_job_id",
                ),
                status=raw,
                required_role="PUBLISHER",
                actions=actions,
                record=record,
                summary="Publisher job using existing approval gate",
            ))

        for record in _records_by_id(
            optimization_dashboard,
            ("optimization_id",),
        ):
            raw = _string(_first(record, "status")).upper()
            actions = ["VIEW"]
            if raw == "IMPACT_PREVIEW_READY":
                actions += ["REQUEST_APPROVAL"]
            elif raw == "AWAITING_APPROVAL":
                actions += ["APPROVE", "REJECT"]
            elif raw in {"APPROVED", "EXECUTION_READY"}:
                actions += ["REVOKE", "EXECUTE"]
            elif raw == "VERIFICATION_REQUIRED":
                actions += ["VERIFY"]
            elif raw == "ROLLBACK_REQUIRED":
                actions += ["ROLLBACK"]

            items.append(_item(
                domain="OPTIMIZATION_APPROVAL",
                source_ref=_first(record, "optimization_id"),
                status=raw,
                required_role=_string(
                    _first(
                        record,
                        "required_authority",
                        "required_role",
                    )
                    or "MARKETING_MANAGER"
                ).upper(),
                actions=actions,
                record=record,
                summary="Governed internal optimization decision",
            ))

        for record in _records_by_id(
            comments,
            ("comment_id",),
        ):
            items.append(_item(
                domain="COMMENT_REVIEW",
                source_ref=_first(record, "comment_id"),
                status=_first(
                    record,
                    "moderation_state",
                    "state",
                    "status",
                ),
                required_role="HUMAN_REVIEW",
                actions=["VIEW", "CREATE_REPLY_DRAFT"],
                record=record,
                summary="Comment review metadata; raw text excluded",
            ))

        for record in _records_by_id(
            lead_candidates,
            ("candidate_id",),
        ):
            raw = _string(
                _first(record, "state", "status")
            ).upper()
            actions = ["VIEW"]
            if raw == "PENDING_REVIEW":
                actions += [
                    "REVIEW_LEAD_CANDIDATE",
                    "DISMISS",
                ]
            items.append(_item(
                domain="LEAD_CANDIDATE_REVIEW",
                source_ref=_first(record, "candidate_id"),
                status=raw,
                required_role="HUMAN_REVIEW",
                actions=actions,
                record=record,
                summary="Lead candidate human-review boundary",
            ))

        rank = {
            domain: index
            for index, domain in enumerate(
                GOVERNANCE_QUEUE_DOMAINS
            )
        }
        items.sort(key=lambda item: (
            rank.get(item["domain"], 999),
            item["status"],
            item["source_ref"],
        ))

        return {
            "ok": True,
            "contract_version": self.contract_version,
            "mode": "READ_MODEL_COORDINATION_ONLY",
            "authority": self.authority(),
            "queue": {
                "items": items,
                "count": len(items),
                "domains": list(GOVERNANCE_QUEUE_DOMAINS),
            },
        }
