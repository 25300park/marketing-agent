# -*- coding: utf-8 -*-
from __future__ import annotations
from src.foundations.optimization_contracts import validate_action_type, validate_impact_level

_ROLE_RANK = {'SYSTEM':0,'OPERATOR':1,'QA':1,'MARKETING_MANAGER':2,'CEO':3}


def resolve_required_authority(action_type, impact_level):
    action = validate_action_type(action_type)
    impact = validate_impact_level(impact_level)
    if impact == 'CRITICAL_IMPACT':
        return 'BLOCKED'
    if action == 'BUDGET_REVIEW_PROPOSAL' or impact == 'HIGH_IMPACT':
        return 'CEO'
    return 'MARKETING_MANAGER'


def validate_approver_identity(*, requester_id, approver_id, risk_level):
    risk = str(risk_level or '').upper()
    if risk in {'HIGH','HIGH_IMPACT','CRITICAL','CRITICAL_IMPACT'} and str(requester_id) == str(approver_id):
        return {'ok':False,'reason':'SELF_APPROVAL_BLOCKED'}
    return {'ok':True,'reason':''}


def evaluate_authority_decision(*, required_role, actor_role, explicit_denies=None):
    denies = [str(x) for x in (explicit_denies or []) if x]
    if denies:
        return {'allowed':False,'reason':denies[0],'deny_precedence':True}
    required = str(required_role or '').upper()
    actor = str(actor_role or '').upper()
    if required == 'BLOCKED':
        return {'allowed':False,'reason':'AUTHORITY_DENIED','deny_precedence':True}
    if _ROLE_RANK.get(actor, -1) < _ROLE_RANK.get(required, 999):
        return {'allowed':False,'reason':'CEO_APPROVAL_REQUIRED' if required == 'CEO' else 'AUTHORITY_DENIED','deny_precedence':False}
    return {'allowed':True,'reason':'','deny_precedence':False}
