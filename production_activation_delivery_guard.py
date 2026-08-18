# -*- coding: utf-8 -*-
import hashlib
def evaluate_delivery_safety(delivery_state,reconciliation_state=''):
 d=str(delivery_state or 'NOT_ATTEMPTED').upper(); r=str(reconciliation_state or '').upper()
 blocked=d in {'UNKNOWN','RECONCILIATION_REQUIRED'} and r!='CONFIRMED_NOT_DELIVERED'
 return {'blocked':blocked,'reconciliation_required':blocked,'delivery_state':d}
def evaluate_retry_eligibility(context):
 c=context or {}; ok=str(c.get('reconciliation_state') or '').upper()=='CONFIRMED_NOT_DELIVERED' and all(bool(c.get(k)) for k in ('approval_valid','activation_valid','credential_healthy','provider_healthy','binding_valid','retry_budget_available'))
 return {'eligible':ok,'decision':'ALLOW' if ok else 'BLOCK'}
def build_live_idempotency_key(provider,target_ref,payload_hash,approval_id,execution_mode):
 raw='|'.join(map(str,(provider,target_ref,payload_hash,approval_id,execution_mode))); return hashlib.sha256(raw.encode()).hexdigest()
