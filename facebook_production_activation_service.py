# -*- coding: utf-8 -*-
import hashlib,json,uuid
from src.foundations.facebook_production_activation_contracts import *
from facebook_production_activation_adapter import FacebookProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_delivery_safety,evaluate_retry_eligibility
class FacebookProductionActivationService:
    def __init__(self,store,*,activation_service=None,adapter_facade=None):
        self.store=store;self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path));self.adapter=adapter_facade or FacebookProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip():raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self,context):
        r=self.adapter.configuration(context);self.store.append_evidence('CONFIGURATION',status='READY' if r.get('configured') else 'BLOCKED',configured=bool(r.get('configured')));self.store.audit('FACEBOOK_CONFIGURATION_CHECKED',{'configured':bool(r.get('configured'))});return r
    def health(self,*,credential_ref,required_permissions,granted_permissions,canary_page_id,production_page_id):
        r=self.adapter.health_check(credential_ref=credential_ref,required_permissions=required_permissions,granted_permissions=granted_permissions,canary_page_id=canary_page_id,production_page_id=production_page_id)
        self.activation.set_health(FACEBOOK_PROVIDER,credential_health=r.get('credential_health','UNKNOWN'),provider_health=r.get('provider_health','UNKNOWN'))
        safe={k:v for k,v in r.items() if k.lower() not in {'access_token','page_access_token','app_secret','client_secret','authorization','raw_response'}}
        self.store.append_evidence('HEALTH_CHECK',page_id=production_page_id,status=r.get('provider_health','UNKNOWN'),credential_health=r.get('credential_health'),permission_health=r.get('permission_health'))
        self.store.audit('FACEBOOK_CREDENTIAL_HEALTH_CHECKED',{'state':r.get('credential_health')});self.store.audit('FACEBOOK_PERMISSION_CHECKED',{'state':r.get('permission_health')});return safe
    def verify_page_identity(self,expected_page_id,provider_identity):
        actual=str((provider_identity or {}).get('page_id') or '')
        if self._need(expected_page_id,'FACEBOOK_PAGE_ID_REQUIRED')!=actual:raise ValueError('FACEBOOK_PAGE_IDENTITY_MISMATCH')
        self.store.audit('FACEBOOK_PAGE_VERIFIED',{'page_id':actual});return {'valid':True,'page_id':actual}
    def register_canary_target(self,page_id,actor_id,actor_role,reason):
        role=str(actor_role or '').upper()
        if role not in {'CEO','OPERATIONS_ADMIN'}:raise ValueError('FACEBOOK_CANARY_TARGET_APPROVAL_DENIED')
        p=self._need(page_id,'FACEBOOK_CANARY_PAGE_REQUIRED');self._need(actor_id,'ACTOR_ID_REQUIRED');self._need(reason,'REASON_REQUIRED')
        row=self.store.append_evidence('CANARY_TARGET',page_id=p,status='APPROVED',approved_by=actor_id,approver_role=role,reason=reason);self.store.audit('FACEBOOK_CANARY_TARGET_APPROVED',{'page_id':p,'approved_by':actor_id});return row
    def _approved_canary_page(self):
        r=self.store.latest('CANARY_TARGET');return (r or {}).get('page_id','')
    def request_canary(self,actor_id,actor_role,reason,canary_page_id):
        if self._need(canary_page_id,'FACEBOOK_CANARY_PAGE_REQUIRED')!=self._approved_canary_page():raise ValueError('FACEBOOK_CANARY_TARGET_MISMATCH')
        s=self.activation.get_provider_activation(FACEBOOK_PROVIDER)
        if s.get('credential_health')!='HEALTHY' or s.get('provider_health')!='HEALTHY':raise ValueError('FACEBOOK_HEALTH_REQUIRED')
        p=self.activation.request_provider_canary(FACEBOOK_PROVIDER,actor_id,actor_role,reason);cid=str(uuid.uuid4());self.store.append_evidence('CANARY_REQUEST',page_id=canary_page_id,canary_id=cid,status='READY_FOR_CANARY',requested_by=actor_id);self.store.audit('FACEBOOK_CANARY_REQUESTED',{'canary_id':cid});return {'canary_id':cid,'provider':p}
    def build_canary_payload(self,message=FACEBOOK_CANARY_MESSAGE,asset_hash=''):
        if not str(message).startswith('[MRHOMES CANARY]'):raise ValueError('FACEBOOK_CANARY_LABEL_REQUIRED')
        return {'provider':FACEBOOK_PROVIDER,'execution_mode':'CANARY','message':str(message),'asset_hash':str(asset_hash or ''),'pii':False}
    def execute_canary(self,*,canary_id,actor_id,actor_role,payload):
        req=self.store.latest('CANARY_REQUEST')
        if not req or req.get('canary_id')!=canary_id:raise ValueError('FACEBOOK_CANARY_REQUEST_REQUIRED')
        if req.get('page_id')!=self._approved_canary_page():raise ValueError('FACEBOOK_CANARY_TARGET_MISMATCH')
        ph=self._hash(payload);ah=str(payload.get('asset_hash') or '')
        result=self.adapter.execute_canary(canary_id=canary_id,page_id=req['page_id'],payload=payload,payload_hash=ph,asset_hash=ah,idempotency_key=self.idempotency_key(page_id=req['page_id'],payload_hash=ph,asset_hash=ah,publisher_approval_id='CANARY',execution_mode='CANARY'))
        if str(result.get('execution_mode'))!='CANARY':raise ValueError('FACEBOOK_CANARY_MODE_REQUIRED')
        post=self._need(result.get('provider_post_id'),'FACEBOOK_PROVIDER_POST_ID_REQUIRED');receipt=self._need(result.get('receipt_id'),'FACEBOOK_RECEIPT_REQUIRED')
        row=self.store.append_evidence('CANARY_EXECUTION',page_id=req['page_id'],canary_id=canary_id,receipt_id=receipt,provider_post_id=post,payload_hash=ph,asset_hash=ah,status=str(result.get('delivery_state') or 'UNKNOWN'),provider_request_id=result.get('provider_request_id',''),provider_http_status=result.get('provider_http_status'),execution_mode='CANARY',attempt_count=1)
        row.update({'delivery_state':str(result.get('delivery_state') or 'UNKNOWN'),'attempt_count':1});self.store.audit('FACEBOOK_CANARY_EXECUTED',{'canary_id':canary_id,'provider_post_id':post});return row
    def verify_canary(self,*,canary_id,actor_id,actor_role,evidence_refs):
        row=self.store.latest('CANARY_EXECUTION')
        if not row or row.get('canary_id')!=canary_id or not row.get('provider_post_id') or row.get('page_id')!=self._approved_canary_page():raise ValueError('FACEBOOK_CANARY_EVIDENCE_INVALID')
        if len(evidence_refs or [])<2:raise ValueError('FACEBOOK_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        p=self.activation.get_provider_activation(FACEBOOK_PROVIDER)
        if p.get('state')=='READY_FOR_CANARY':self.activation.activate_provider_canary(FACEBOOK_PROVIDER,actor_id,actor_role)
        provider=self.activation.verify_provider_canary(FACEBOOK_PROVIDER,evidence_refs,actor_id,actor_role,'FACEBOOK_CANARY_VERIFIED');self.store.append_evidence('CANARY_VERIFICATION',page_id=row['page_id'],canary_id=canary_id,receipt_id=row['receipt_id'],provider_post_id=row['provider_post_id'],payload_hash=row['payload_hash'],asset_hash=row['asset_hash'],status='VERIFIED',evidence_refs=evidence_refs,verified_by=actor_id);self.store.audit('FACEBOOK_CANARY_VERIFIED',{'canary_id':canary_id});return provider
    def record_canary_cleanup(self,*,canary_id,state,safe_error_code=''):
        s=str(state or '').upper()
        if s not in FACEBOOK_CLEANUP_STATES:raise ValueError('FACEBOOK_CLEANUP_STATE_INVALID')
        r=self.store.append_evidence('CANARY_CLEANUP',canary_id=canary_id,status=s,cleanup_state=s,safe_error_code=safe_error_code);r['cleanup_state']=s;self.store.audit('FACEBOOK_CANARY_CLEANUP_'+s,{'canary_id':canary_id});return r
    def request_production(self,*,canary_id,production_page_id,requested_by,requester_role,reason):
        v=self.store.latest('CANARY_VERIFICATION')
        if not v or v.get('canary_id')!=canary_id:raise ValueError('FACEBOOK_CANARY_VERIFICATION_REQUIRED')
        pp=self._need(production_page_id,'FACEBOOK_PRODUCTION_PAGE_REQUIRED');promo=self.activation.request_provider_production(FACEBOOK_PROVIDER,requested_by,requester_role,[v['evidence_id'],v['receipt_id']]);self.store.append_evidence('PRODUCTION_REQUEST',page_id=pp,canary_id=canary_id,receipt_id=v['receipt_id'],provider_post_id=v['provider_post_id'],payload_hash=v['payload_hash'],asset_hash=v['asset_hash'],status='REQUESTED',promotion_id=promo['promotion_id'],requested_by=requested_by,reason=reason);self.store.audit('FACEBOOK_PRODUCTION_REQUESTED',{'promotion_id':promo['promotion_id']});return promo
    def approve_production(self,*,promotion_id,approved_by,approver_role,reason,requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req:raise ValueError('FACEBOOK_PRODUCTION_REQUEST_REQUIRED')
        app=self.activation.approve_provider_production(promotion_id,FACEBOOK_PROVIDER,approved_by,approver_role,reason,requester_id);self.store.append_evidence('PRODUCTION_APPROVAL',page_id=req['page_id'],canary_id=req['canary_id'],receipt_id=req['receipt_id'],provider_post_id=req['provider_post_id'],payload_hash=req['payload_hash'],asset_hash=req['asset_hash'],status='APPROVED',promotion_approval_id=app['promotion_approval_id'],approved_by=approved_by);self.store.audit('FACEBOOK_PRODUCTION_APPROVED',{'promotion_approval_id':app['promotion_approval_id']});return app
    def validate_production_binding(self,*,page_id,payload_hash,asset_hash):
        a=self.store.latest('PRODUCTION_APPROVAL')
        if not a:raise ValueError('FACEBOOK_PRODUCTION_APPROVAL_REQUIRED')
        if str(page_id)!=a['page_id']:raise ValueError('FACEBOOK_TARGET_DRIFT')
        if str(payload_hash)!=a['payload_hash']:raise ValueError('FACEBOOK_PAYLOAD_DRIFT')
        if str(asset_hash)!=a['asset_hash']:raise ValueError('FACEBOOK_ASSET_DRIFT')
        return {'valid':True,'approval_evidence_id':a['evidence_id']}
    def activate_production(self,*,promotion_approval_id,actor_id,actor_role):
        p=self.activation.activate_provider_production(FACEBOOK_PROVIDER,promotion_approval_id,actor_id,actor_role);self.store.audit('FACEBOOK_PRODUCTION_ACTIVATED',{'actor_id':actor_id});return p
    def preflight(self,context):return self.activation.preflight(FACEBOOK_PROVIDER,context)
    def delivery_guard(self,delivery_state,reconciliation_state):return evaluate_delivery_safety(delivery_state,reconciliation_state)
    def reconcile(self,execution_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in {'CONFIRMED_DELIVERED','CONFIRMED_NOT_DELIVERED','UNRESOLVED'}:raise ValueError('FACEBOOK_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('RECONCILIATION',status=s,execution_id=execution_id,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});self.store.audit('FACEBOOK_RECONCILED' if s!='UNRESOLVED' else 'FACEBOOK_RECONCILIATION_REQUIRED',{'execution_id':execution_id,'state':s});return {'execution_id':execution_id,'state':s}
    def retry_eligibility(self,context):return evaluate_retry_eligibility(context)
    @staticmethod
    def idempotency_key(*,page_id,payload_hash,asset_hash,publisher_approval_id,execution_mode):return hashlib.sha256('|'.join(['FACEBOOK',str(page_id),str(payload_hash),str(asset_hash),str(publisher_approval_id),str(execution_mode)]).encode()).hexdigest()
    def suspend(self,actor_id,actor_role,reason):
        p=self.activation.suspend_provider(FACEBOOK_PROVIDER,actor_id,actor_role,reason);self.store.audit('FACEBOOK_SUSPENDED',{'reason':reason});return p
    def read_model(self):
        p=self.activation.get_provider_activation(FACEBOOK_PROVIDER);ev=self.store.evidence();can=self.store.latest('CANARY_EXECUTION');target=self.store.latest('CANARY_TARGET')
        return {'version':FACEBOOK_PRODUCTION_ACTIVATION_VERSION,'provider':p,'approved_canary_page_id':(target or {}).get('page_id',''),'last_canary_post_id':(can or {}).get('provider_post_id',''),'evidence_count':len(ev),'real_transport_available':bool(getattr(self.adapter,'real_transport_available',False)),'real_production_automatically_enabled':False}
