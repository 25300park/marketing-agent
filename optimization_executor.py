# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib
from src.foundations.optimization_contracts import validate_action_type

ALLOWLISTED_ACTIONS={
    'CAMPAIGN_PRIORITY_ADJUSTMENT','CHANNEL_PRIORITY_ADJUSTMENT','CONTENT_REVIEW_FLAG',
    'CAMPAIGN_REVIEW_FLAG','SCHEDULE_REVIEW_FLAG','BUDGET_REVIEW_PROPOSAL'
}


def build_execution_idempotency_key(optimization_id, action_hash, approval_id):
    raw=f'{optimization_id}|{action_hash}|{approval_id}'.encode()
    return hashlib.sha256(raw).hexdigest()


def _ensure_action(action_type):
    action=validate_action_type(action_type)
    if action not in ALLOWLISTED_ACTIONS: raise ValueError('UNSUPPORTED_ACTION')
    return action


def set_campaign_review_priority(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'campaign_review_priority':str(value)})

def set_channel_review_priority(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'channel_review_priority':str(value)})

def set_content_review_flag(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'content_review_flag':1 if value else 0})

def set_campaign_followup_flag(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'campaign_followup_flag':1 if value else 0})

def set_schedule_review_flag(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'schedule_review_flag':1 if value else 0})

def record_budget_review_proposal(store,campaign_id,scope_type,scope_ref,value):
    return store.set_internal_target_fields(campaign_id,scope_type,scope_ref,{'budget_review_proposal':1 if value else 0})


def apply_allowlisted_internal_action(store, optimization):
    action=_ensure_action(optimization['action_type'])
    cid=optimization['campaign_id']; st=optimization.get('scope_type') or 'CAMPAIGN'; sr=optimization.get('scope_ref') or 'CAMPAIGN'
    before=store.get_internal_target(cid,st,sr)
    proposed=dict(optimization.get('proposed_change') or {})
    if action=='CAMPAIGN_PRIORITY_ADJUSTMENT': after=set_campaign_review_priority(store,cid,st,sr,proposed.get('value','HIGH'))
    elif action=='CHANNEL_PRIORITY_ADJUSTMENT': after=set_channel_review_priority(store,cid,st,sr,proposed.get('value','HIGH'))
    elif action=='CONTENT_REVIEW_FLAG': after=set_content_review_flag(store,cid,st,sr,proposed.get('value',True))
    elif action=='CAMPAIGN_REVIEW_FLAG': after=set_campaign_followup_flag(store,cid,st,sr,proposed.get('value',True))
    elif action=='SCHEDULE_REVIEW_FLAG': after=set_schedule_review_flag(store,cid,st,sr,proposed.get('value',True))
    elif action=='BUDGET_REVIEW_PROPOSAL': after=record_budget_review_proposal(store,cid,st,sr,proposed.get('value',True))
    else: raise ValueError('UNSUPPORTED_ACTION')
    return {'before_state':before,'after_state':after,'rollback_available':True}


def restore_allowlisted_internal_action(store, optimization, before_state):
    action=_ensure_action(optimization['action_type']); cid=optimization['campaign_id']; st=optimization.get('scope_type') or 'CAMPAIGN'; sr=optimization.get('scope_ref') or 'CAMPAIGN'
    mapping={
        'CAMPAIGN_PRIORITY_ADJUSTMENT':'campaign_review_priority',
        'CHANNEL_PRIORITY_ADJUSTMENT':'channel_review_priority',
        'CONTENT_REVIEW_FLAG':'content_review_flag',
        'CAMPAIGN_REVIEW_FLAG':'campaign_followup_flag',
        'SCHEDULE_REVIEW_FLAG':'schedule_review_flag',
        'BUDGET_REVIEW_PROPOSAL':'budget_review_proposal',
    }
    field=mapping[action]
    return store.set_internal_target_fields(cid,st,sr,{field:before_state[field]})
