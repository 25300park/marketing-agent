# -*- coding: utf-8 -*-
"""
Phase 2-F — Claim-Level Fact Binding

Connects REVIEW_READY content claims to immutable Fact versions with
provenance. This service does not approve or publish content. It prepares
evidence that Phase 2-G QA can inspect.
"""

from __future__ import annotations


class FactBindingService:
    def __init__(self, store):
        self.store = store

    def create_claim(
        self,
        content_id,
        payload,
    ):
        workflow = self.store.get_content_workflow(
            content_id
        )

        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        if workflow.get(
            "workflow_status"
        ) != "REVIEW_READY":
            raise ValueError(
                "FACT_BINDING_REQUIRES_REVIEW_READY_CONTENT"
            )

        current_version = int(
            workflow.get(
                "current_version",
                0,
            )
            or 0
        )

        if current_version < 1:
            raise ValueError(
                "FACT_BINDING_CONTENT_VERSION_REQUIRED"
            )

        item = dict(
            payload or {}
        )

        item[
            "content_id"
        ] = content_id

        item[
            "content_version"
        ] = current_version

        return self.store.create_content_claim(
            item
        )

    def bind_fact(
        self,
        claim_id,
        fact_id,
        fact_version,
    ):
        return (
            self.store
            .bind_fact_to_content_claim(
                claim_id,
                fact_id,
                fact_version,
            )
        )

    def _evaluate_binding(
        self,
        binding,
    ):
        fact = self.store.get_fact_version(
            binding["fact_id"],
            binding["fact_version"],
        )

        if fact is None:
            return {
                "valid": False,
                "reason": "FACT_NOT_FOUND",
                "binding": binding,
                "fact": None,
                "provenance": [],
            }

        if (
            str(
                fact.get(
                    "fact_hash",
                    "",
                )
            )
            != str(
                binding.get(
                    "fact_hash",
                    "",
                )
            )
        ):
            return {
                "valid": False,
                "reason": "FACT_HASH_MISMATCH",
                "binding": binding,
                "fact": fact,
                "provenance": [],
            }

        verification_status = str(
            fact.get(
                "verification_status",
                "",
            )
        ).strip().upper()

        if verification_status not in {
            "PROVIDED",
            "VERIFIED",
        }:
            return {
                "valid": False,
                "reason":
                    "FACT_VERIFICATION_NOT_ACCEPTABLE",
                "binding": binding,
                "fact": fact,
                "provenance": [],
            }

        provenance = (
            self.store.list_fact_provenance(
                binding["fact_id"],
                binding["fact_version"],
            )
        )

        acceptable = [
            item
            for item in provenance
            if (
                str(
                    item.get(
                        "fact_hash",
                        "",
                    )
                )
                == str(
                    fact.get(
                        "fact_hash",
                        "",
                    )
                )
                and
                str(
                    item.get(
                        "verification_status",
                        "",
                    )
                ).strip().upper()
                in {
                    "PROVIDED",
                    "VERIFIED",
                }
            )
        ]

        if not acceptable:
            return {
                "valid": False,
                "reason": "FACT_PROVENANCE_REQUIRED",
                "binding": binding,
                "fact": fact,
                "provenance": provenance,
            }

        return {
            "valid": True,
            "reason": "OK",
            "binding": binding,
            "fact": fact,
            "provenance": acceptable,
        }

    def evaluate_claim(
        self,
        claim_id,
    ):
        claim = self.store.get_content_claim(
            claim_id
        )

        if claim is None:
            raise ValueError(
                "CONTENT_CLAIM_NOT_FOUND"
            )

        workflow = self.store.get_content_workflow(
            claim["content_id"]
        )

        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get(
                "current_version",
                0,
            )
            or 0
        )

        stale = (
            int(
                claim["content_version"]
            )
            != current_version
        )

        bindings = (
            self.store
            .list_content_claim_fact_bindings(
                claim_id
            )
        )

        evidence = [
            self._evaluate_binding(
                binding
            )
            for binding in bindings
        ]

        requires_evidence = bool(
            claim.get(
                "requires_evidence"
            )
        )

        evidence_valid = (
            bool(
                evidence
            )
            and all(
                item["valid"]
                for item in evidence
            )
        )

        ready = (
            not stale
            and (
                evidence_valid
                if requires_evidence
                else True
            )
            and claim.get(
                "status"
            ) != "REJECTED"
        )

        return {
            "claim": claim,
            "stale": stale,
            "requires_evidence":
                requires_evidence,
            "binding_count":
                len(bindings),
            "evidence_valid":
                evidence_valid
                if requires_evidence
                else True,
            "ready": ready,
            "evidence": evidence,
        }

    def mark_claim_ready(
        self,
        claim_id,
    ):
        result = self.evaluate_claim(
            claim_id
        )

        if not result["ready"]:
            if result["stale"]:
                raise ValueError(
                    "CONTENT_CLAIM_STALE_CONTENT_VERSION"
                )

            if result[
                "requires_evidence"
            ]:
                if result[
                    "binding_count"
                ] < 1:
                    raise ValueError(
                        "CONTENT_CLAIM_EVIDENCE_REQUIRED"
                    )
                raise ValueError(
                    "CONTENT_CLAIM_EVIDENCE_INVALID"
                )

            raise ValueError(
                "CONTENT_CLAIM_NOT_READY"
            )

        claim = (
            self.store
            .update_content_claim_status(
                claim_id,
                "READY",
            )
        )

        result[
            "claim"
        ] = claim

        return result

    def evaluate_content(
        self,
        content_id,
        content_version=None,
    ):
        workflow = self.store.get_content_workflow(
            content_id
        )

        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get(
                "current_version",
                0,
            )
            or 0
        )

        if content_version is None:
            content_version = current_version

        content_version = int(
            content_version
        )

        if (
            content_version < 1
            or
            content_version != current_version
        ):
            raise ValueError(
                "FACT_BINDING_STALE_CONTENT_VERSION"
            )

        claims = self.store.list_content_claims(
            content_id,
            content_version,
        )

        results = [
            self.evaluate_claim(
                claim["claim_id"]
            )
            for claim in claims
        ]

        factual = [
            item
            for item in results
            if item[
                "requires_evidence"
            ]
        ]

        covered = [
            item
            for item in factual
            if item[
                "ready"
            ]
        ]

        all_claims_ready = (
            bool(
                results
            )
            and all(
                item["ready"]
                for item in results
            )
        )

        coverage_ratio = (
            len(
                covered
            )
            /
            len(
                factual
            )
            if factual
            else 1.0
        )

        return {
            "content_id": content_id,
            "content_version":
                content_version,
            "claim_count":
                len(results),
            "factual_claim_count":
                len(factual),
            "covered_factual_claim_count":
                len(covered),
            "coverage_ratio":
                coverage_ratio,
            "all_claims_ready":
                all_claims_ready,
            "ready_for_qa":
                all_claims_ready,
            "claims":
                results,
        }

    def prepare_for_qa(
        self,
        content_id,
        content_version=None,
    ):
        result = self.evaluate_content(
            content_id,
            content_version,
        )

        for item in result[
            "claims"
        ]:
            if (
                item["ready"]
                and
                item[
                    "claim"
                ].get(
                    "status"
                )
                != "READY"
            ):
                self.store.update_content_claim_status(
                    item[
                        "claim"
                    ][
                        "claim_id"
                    ],
                    "READY",
                )

        return self.evaluate_content(
            content_id,
            result[
                "content_version"
            ],
        )
