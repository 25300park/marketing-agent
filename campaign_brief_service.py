# -*- coding: utf-8 -*-
"""
Phase 2-C Campaign Brief System.

Creates structured campaign briefs from CMO/CEO workflow output while
preserving the Phase 1 rule that market facts are not automatically verified.
"""

from __future__ import annotations


class CampaignBriefService:
    REQUIRED_READY_FIELDS = (
        "objective",
        "target_audience",
        "key_message",
        "channels",
    )

    def __init__(self, store):
        self.store = store

    def create_brief(self, campaign_id, payload):
        if not isinstance(payload, dict):
            raise ValueError("CAMPAIGN_BRIEF_PAYLOAD_INVALID")

        data = dict(payload)
        data["campaign_id"] = str(campaign_id)

        if "verification_required" not in data:
            data["verification_required"] = True

        if data.get("verification_required") is not True:
            raise ValueError(
                "CAMPAIGN_BRIEF_VERIFICATION_REQUIRED"
            )

        requested_status = str(
            data.get("status", "DRAFT")
        ).strip().upper()
        if requested_status != "DRAFT":
            raise ValueError(
                "CAMPAIGN_BRIEF_CREATE_STATUS_DRAFT_ONLY"
            )
        data["status"] = "DRAFT"

        return self.store.create_campaign_brief(data)

    def validate_ready(self, brief):
        if brief is None:
            raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")

        missing = []

        if not str(brief.get("objective", "")).strip():
            missing.append("objective")

        audience = brief.get("target_audience")
        if not isinstance(audience, dict) or not audience:
            missing.append("target_audience")

        if not str(brief.get("key_message", "")).strip():
            missing.append("key_message")

        channels = brief.get("channels")
        if not isinstance(channels, list) or not channels:
            missing.append("channels")

        if brief.get("verification_required") is not True:
            missing.append("verification_required")

        if missing:
            raise ValueError(
                "CAMPAIGN_BRIEF_NOT_READY:"
                + ",".join(missing)
            )

        return True

    def mark_ready(self, brief_id):
        brief = self.store.get_campaign_brief(brief_id)
        self.validate_ready(brief)

        campaign_id = brief["campaign_id"]
        ready_briefs = self.store.list_campaign_briefs(
            campaign_id,
            status="READY",
            limit=100,
        )

        for previous in ready_briefs:
            if previous["brief_id"] == brief_id:
                continue
            self.store.update_campaign_brief_status(
                previous["brief_id"],
                "SUPERSEDED",
            )

        return self.store.update_campaign_brief_status(
            brief_id,
            "READY",
        )

    def create_from_cmo_output(
        self,
        campaign_id,
        cmo_output,
        *,
        brief_id,
        source_task_id=None,
    ):
        if not isinstance(cmo_output, dict):
            raise ValueError("CMO_BRIEF_OUTPUT_INVALID")

        if source_task_id:
            source_task = self.store.get_campaign_task(
                source_task_id
            )
            if source_task is None:
                raise ValueError("BRIEF_SOURCE_TASK_NOT_FOUND")
            if source_task.get("campaign_id") != str(campaign_id):
                raise ValueError(
                    "BRIEF_SOURCE_TASK_CAMPAIGN_MISMATCH"
                )
            if source_task.get("status") != "DONE":
                raise ValueError("CMO_SOURCE_TASK_NOT_DONE")
            if str(
                source_task.get("assigned_agent_id", "")
            ).zfill(2) != "01":
                raise ValueError("CMO_SOURCE_TASK_AGENT_INVALID")

        payload = {
            "brief_id": brief_id,
            "title": cmo_output.get("title", ""),
            "objective": cmo_output.get("objective", ""),
            "target_audience": cmo_output.get(
                "target_audience",
                {},
            ),
            "key_message": cmo_output.get("key_message", ""),
            "channels": cmo_output.get("channels", []),
            "offer": cmo_output.get("offer", ""),
            "call_to_action": cmo_output.get(
                "call_to_action",
                "",
            ),
            "constraints": cmo_output.get("constraints", {}),
            "success_metrics": cmo_output.get(
                "success_metrics",
                {},
            ),
            "verification_required": True,
            "source_task_id": source_task_id,
            "created_by_agent_id": "01",
            "status": "DRAFT",
        }

        return self.create_brief(
            campaign_id,
            payload,
        )

    def get_latest_ready(self, campaign_id):
        return self.store.get_latest_campaign_brief(
            campaign_id,
            status="READY",
        )

# Phase 4-A extensions -------------------------------------------------
import hashlib as _hashlib
import re as _re
import unicodedata as _unicodedata


def _phase4a_normalize_instruction(text):
    value = _unicodedata.normalize('NFKC', str(text or ''))
    value = _re.sub(r'\s+', ' ', value).strip()
    if not value:
        raise ValueError('CAMPAIGN_INSTRUCTION_REQUIRED')
    return value


def _phase4a_instruction_hash(text):
    return _hashlib.sha256(_phase4a_normalize_instruction(text).encode('utf-8')).hexdigest()


def _create_from_ceo_instruction(self, instruction, cmo_structurer, *, ops_store):
    normalized = _phase4a_normalize_instruction(instruction)
    digest = _phase4a_instruction_hash(normalized)
    with ops_store._connect() as conn:
        row = conn.execute(
            'SELECT campaign_id FROM marketing_campaign_operations WHERE instruction_hash=?',
            (digest,),
        ).fetchone()
    if row:
        campaign = self.store.get_campaign(row['campaign_id'])
        if campaign is None:
            raise ValueError('CAMPAIGN_IDEMPOTENT_STATE_INVALID')
        brief = self.store.get_latest_campaign_brief(
            campaign['campaign_id'],
            status='READY',
        )
        if brief is None:
            raise ValueError('CAMPAIGN_IDEMPOTENT_BRIEF_MISSING')
        return {
            'campaign': campaign,
            'brief': brief,
            'idempotent': True,
        }

    structured = cmo_structurer(normalized)
    if not isinstance(structured, dict):
        raise ValueError('CMO_BRIEF_OUTPUT_INVALID')
    campaign_id = 'CMP-' + digest[:16].upper()
    campaign = self.store.create_campaign({
        'campaign_id': campaign_id,
        'title': str(structured.get('title') or normalized[:80]),
        'objective': str(structured.get('objective') or ''),
        'status': 'DRAFT',
        'priority': str(structured.get('priority') or 'NORMAL'),
        'owner_agent_id': '01',
        'created_by': 'CEO',
        'metadata': {'phase': '4-A', 'instruction_hash': digest},
    })
    ops_store.initialize_campaign(campaign_id, instruction=normalized, instruction_hash=digest)
    brief_id = f'BRIEF-{campaign_id}-V1'
    payload = {
        'brief_id': brief_id,
        'title': structured.get('title', campaign['title']),
        'objective': structured.get('objective', ''),
        'target_audience': structured.get('target_audience', {}),
        'key_message': structured.get('key_message', ''),
        'channels': [str(x).upper() for x in structured.get('channels', [])],
        'constraints': {
            'recommended_agent_ids': [str(x).zfill(2) for x in structured.get('recommended_agent_ids', [])],
            'external_delivery': 'NO_EXTERNAL_DELIVERY',
        },
        'success_metrics': structured.get('success_metrics', {}),
        'verification_required': True,
        'created_by_agent_id': '01',
        'status': 'DRAFT',
    }
    brief = self.create_brief(campaign_id, payload)
    brief = self.mark_ready(brief['brief_id'])
    ops_store.append_audit_event(campaign_id, 'CAMPAIGN_CREATED', 'CEO', 'CEO', {'instruction_hash': digest})
    ops_store.append_audit_event(campaign_id, 'BRIEF_STRUCTURED', 'AGENT', '01', {'brief_id': brief['brief_id']})
    return {'campaign': campaign, 'brief': brief, 'idempotent': False}

CampaignBriefService.normalize_instruction = staticmethod(_phase4a_normalize_instruction)
CampaignBriefService.instruction_hash = staticmethod(_phase4a_instruction_hash)
CampaignBriefService.create_from_ceo_instruction = _create_from_ceo_instruction

# Phase 4-B deterministic duplicate helpers ----------------------------------
def _phase4b_idempotency_key(self,payload):
    import hashlib, json
    normalized={str(k):str(v).strip().lower() for k,v in sorted(dict(payload or {}).items())}
    return hashlib.sha256(json.dumps(normalized,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def _phase4b_similarity(self,a,b):
    keys=('goal','region','audience','product')
    score=0.0
    for k in keys:
        av=str((a or {}).get(k,'')).strip().lower(); bv=str((b or {}).get(k,'')).strip().lower()
        if not av or not bv: continue
        if av==bv or av in bv or bv in av: score+=0.25
    return round(score,2)
CampaignBriefService.phase4b_idempotency_key=_phase4b_idempotency_key
CampaignBriefService.phase4b_similarity=_phase4b_similarity


def _phase4b_duplicate_check(self,payload,*,ops_store,exclude_campaign_id=None):
    key=self.phase4b_idempotency_key(payload)
    for row in ops_store.list_campaign_signatures():
        if exclude_campaign_id is not None and row['campaign_id']==str(exclude_campaign_id):
            continue
        if row['idempotency_key']==key:
            return {'kind':'EXACT','campaign_id':row['campaign_id'],'score':1.0,'idempotency_key':key}
    best=None
    for row in ops_store.list_campaign_signatures():
        if exclude_campaign_id is not None and row['campaign_id']==str(exclude_campaign_id):
            continue
        op=ops_store.get_campaign_operation(row['campaign_id'])
        if not op or op.get('status') in {'COMPLETED','CANCELLED','FAILED'}:
            continue
        score=self.phase4b_similarity(payload,row['signature'])
        if score>=0.75 and (best is None or score>best['score']):
            best={'kind':'SIMILAR','campaign_id':row['campaign_id'],'score':score,'idempotency_key':key}
    return best or {'kind':'NONE','campaign_id':None,'score':0.0,'idempotency_key':key}
CampaignBriefService.phase4b_duplicate_check=_phase4b_duplicate_check
