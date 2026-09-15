# -*- coding: utf-8 -*-
import hashlib, json, uuid
from src.foundations.wordpress_production_activation_contracts import *
from wordpress_production_activation_adapter import WordPressProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_delivery_safety, evaluate_retry_eligibility

class WordPressProductionActivationService:
    def __init__(self, store, *, activation_service=None, adapter_facade=None):
        self.store=store
        self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path))
        self.adapter=adapter_facade or WordPressProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip(): raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(payload):
        return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self, context):
        c=dict(context or {}); base=str(c.get('base_url') or c.get('site_reference') or '').strip()
        ok=bool(base.startswith('https://') and c.get('credential_ref') and c.get('credential_metadata'))
        return {'provider':WORDPRESS_PROVIDER,'configured':ok,'site_reference':base,'secret_material_exposed':False}
    def health(self, *, runtime_store, credential_ref, credential_metadata, site_reference=''):
        cfg=self.configuration({'base_url':site_reference,'credential_ref':credential_ref,'credential_metadata':credential_metadata})
        if not cfg['configured']: raise ValueError('WORDPRESS_CONFIGURATION_REQUIRED')
        result=self.adapter.health_check(store=runtime_store,credential_ref=credential_ref,credential_metadata=credential_metadata)
        state='HEALTHY' if result.get('healthy') is True else ('AUTH_FAILURE' if str(result.get('failure_class','')).upper()=='AUTH_FAILURE' else 'UNAVAILABLE')
        credential='HEALTHY' if state=='HEALTHY' else ('INVALID' if state=='AUTH_FAILURE' else 'UNKNOWN')
        self.activation.set_health(WORDPRESS_PROVIDER,credential_health=credential,provider_health=state)
        self.store.append_evidence('HEALTH_CHECK',site_reference=site_reference,status=state,http_status=result.get('http_status'),provider_user_id=result.get('provider_user_id',''),safe_error_code=result.get('safe_error_code',''))
        self.store.audit('WORDPRESS_HEALTH_CHECKED',{'state':state})
        return {'provider_health':state,'credential_health':credential,'safe_result':{k:v for k,v in result.items() if k not in {'secret','authorization','password','application_password'}}}
    def request_canary(self, actor_id, actor_role, reason, site_reference):
        self._need(site_reference,'WORDPRESS_SITE_REFERENCE_REQUIRED')
        state=self.activation.get_provider_activation(WORDPRESS_PROVIDER)
        if state.get('credential_health')!='HEALTHY' or state.get('provider_health')!='HEALTHY': raise ValueError('WORDPRESS_HEALTH_REQUIRED')
        provider=self.activation.request_provider_canary(WORDPRESS_PROVIDER,actor_id,actor_role,reason)
        canary_id=str(uuid.uuid4()); self.store.append_evidence('CANARY_REQUEST',site_reference=site_reference,canary_id=canary_id,status='READY_FOR_CANARY',requested_by=actor_id)
        self.store.audit('WORDPRESS_CANARY_REQUESTED',{'canary_id':canary_id}); return {'canary_id':canary_id,'provider':provider}
    def build_canary_payload(self, *, title=WORDPRESS_CANARY_TITLE, content=WORDPRESS_CANARY_CONTENT, status='draft'):
        if str(status).lower()!=WORDPRESS_CANARY_STATUS: raise ValueError('WORDPRESS_CANARY_DRAFT_REQUIRED')
        return {'title':str(title),'content':str(content),'status':'draft'}
    def record_canary_execution(self, *, canary_id, site_reference, receipt):
        if str(receipt.get('wordpress_status','')).lower()!='draft': raise ValueError('WORDPRESS_CANARY_NOT_DRAFT')
        post_id=self._need(receipt.get('provider_reference'),'WORDPRESS_POST_ID_REQUIRED')
        payload_hash=self._need(receipt.get('payload_hash') or receipt.get('request_hash'),'WORDPRESS_PAYLOAD_HASH_REQUIRED')
        row=self.store.append_evidence('CANARY_EXECUTION',site_reference=site_reference,canary_id=canary_id,receipt_id=receipt.get('receipt_id',''),post_id=post_id,payload_hash=payload_hash,status='draft',permalink=receipt.get('permalink',''),provider_http_status=receipt.get('provider_http_status'),provider_request_id=receipt.get('provider_request_id',''))
        self.store.audit('WORDPRESS_CANARY_EXECUTED',{'canary_id':canary_id,'post_id':post_id}); return row
    def verify_canary(self, *, canary_id, actor_id, actor_role, evidence_refs):
        row=self.store.latest('CANARY_EXECUTION')
        if not row or row.get('canary_id')!=canary_id or row.get('status')!='draft' or not row.get('post_id'): raise ValueError('WORDPRESS_CANARY_EVIDENCE_INVALID')
        if len(evidence_refs or [])<2: raise ValueError('WORDPRESS_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        p=self.activation.get_provider_activation(WORDPRESS_PROVIDER)
        if p.get('state')=='READY_FOR_CANARY': self.activation.activate_provider_canary(WORDPRESS_PROVIDER,actor_id,actor_role)
        provider=self.activation.verify_provider_canary(WORDPRESS_PROVIDER,evidence_refs,actor_id,actor_role,'WORDPRESS_CANARY_VERIFIED')
        self.store.append_evidence('CANARY_VERIFICATION',site_reference=row['site_reference'],canary_id=canary_id,receipt_id=row['receipt_id'],post_id=row['post_id'],payload_hash=row['payload_hash'],status='VERIFIED',verified_by=actor_id,evidence_refs=evidence_refs)
        self.store.audit('WORDPRESS_CANARY_VERIFIED',{'canary_id':canary_id}); return provider
    def request_production(self, *, canary_id, requested_by, requester_role, reason):
        row=self.store.latest('CANARY_VERIFICATION')
        if not row or row.get('canary_id')!=canary_id: raise ValueError('WORDPRESS_CANARY_VERIFICATION_REQUIRED')
        promo=self.activation.request_provider_production(WORDPRESS_PROVIDER,requested_by,requester_role,[row['evidence_id'],row['receipt_id']])
        self.store.append_evidence('PRODUCTION_REQUEST',site_reference=row['site_reference'],canary_id=canary_id,receipt_id=row['receipt_id'],post_id=row['post_id'],payload_hash=row['payload_hash'],status='REQUESTED',promotion_id=promo['promotion_id'],requested_by=requested_by,reason=reason)
        self.store.audit('WORDPRESS_PRODUCTION_REQUESTED',{'promotion_id':promo['promotion_id']}); return promo
    def approve_production(self, *, promotion_id, approved_by, approver_role, reason, requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req: raise ValueError('WORDPRESS_PRODUCTION_REQUEST_REQUIRED')
        approval=self.activation.approve_provider_production(promotion_id,WORDPRESS_PROVIDER,approved_by,approver_role,reason,requester_id)
        self.store.append_evidence('PRODUCTION_APPROVAL',site_reference=req['site_reference'],canary_id=req['canary_id'],receipt_id=req['receipt_id'],post_id=req['post_id'],payload_hash=req['payload_hash'],status='APPROVED',promotion_approval_id=approval['promotion_approval_id'],approved_by=approved_by)
        self.store.audit('WORDPRESS_PRODUCTION_APPROVED',{'promotion_approval_id':approval['promotion_approval_id']}); return approval
    def validate_production_binding(self, *, post_id, payload_hash, site_reference):
        approved=self.store.latest('PRODUCTION_APPROVAL')
        if not approved: raise ValueError('WORDPRESS_PRODUCTION_APPROVAL_REQUIRED')
        if str(post_id)!=approved['post_id']: raise ValueError('WORDPRESS_POST_ID_DRIFT')
        if str(payload_hash)!=approved['payload_hash']: raise ValueError('WORDPRESS_PAYLOAD_DRIFT')
        if str(site_reference)!=approved['site_reference']: raise ValueError('WORDPRESS_TARGET_DRIFT')
        return {'valid':True,'approval_evidence_id':approved['evidence_id']}
    def activate_production(self, *, promotion_approval_id, actor_id, actor_role):
        provider=self.activation.activate_provider_production(WORDPRESS_PROVIDER,promotion_approval_id,actor_id,actor_role)
        self.store.audit('WORDPRESS_PRODUCTION_ACTIVATED',{'actor_id':actor_id}); return provider
    def preflight(self, context): return self.activation.preflight(WORDPRESS_PROVIDER,context)
    def delivery_guard(self, delivery_state, reconciliation_state): return evaluate_delivery_safety(delivery_state,reconciliation_state)
    def retry_eligibility(self, context): return evaluate_retry_eligibility(context)
    def suspend(self, actor_id, actor_role, reason):
        p=self.activation.suspend_provider(WORDPRESS_PROVIDER,actor_id,actor_role,reason); self.store.audit('WORDPRESS_SUSPENDED',{'reason':reason}); return p
    def read_model(self):
        p=self.activation.get_provider_activation(WORDPRESS_PROVIDER); ev=self.store.evidence(); last_canary=next((x for x in reversed(ev) if x['evidence_type']=='CANARY_EXECUTION'),None)
        return {'version':WORDPRESS_PRODUCTION_ACTIVATION_VERSION,'provider':p,'canary_post_id':(last_canary or {}).get('post_id',''),'evidence_count':len(ev),'real_production_automatically_enabled':False}
