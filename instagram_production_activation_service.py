# -*- coding: utf-8 -*-
import hashlib,json,uuid
from src.foundations.instagram_production_activation_contracts import *
from instagram_production_activation_adapter import InstagramProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_delivery_safety,evaluate_retry_eligibility
class InstagramProductionActivationService:
    def __init__(self,store,*,activation_service=None,adapter_facade=None):
        self.store=store;self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path));self.adapter=adapter_facade or InstagramProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip():raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self,context):
        r=self.adapter.configuration(context);self.store.append_evidence('CONFIGURATION',status='READY' if r.get('configured') else 'BLOCKED',configured=bool(r.get('configured')));self.store.audit('INSTAGRAM_CONFIGURATION_CHECKED',{'configured':bool(r.get('configured'))});return r
    def health(self,**kwargs):
        r=self.adapter.health_check(**kwargs);self.activation.set_health(INSTAGRAM_PROVIDER,credential_health=r.get('credential_health','UNKNOWN'),provider_health=r.get('provider_health','UNKNOWN'))
        safe={k:v for k,v in r.items() if k.lower() not in {'access_token','page_access_token','app_secret','client_secret','authorization','raw_response'}}
        self.store.append_evidence('HEALTH_CHECK',account_id=kwargs.get('production_account_id',''),linked_page_id=kwargs.get('linked_page_id',''),status=r.get('provider_health','UNKNOWN'),credential_health=r.get('credential_health'),permission_health=r.get('permission_health'));return safe
    def verify_account_identity(self,expected,identity):
        actual=str((identity or {}).get('instagram_account_id') or '')
        if self._need(expected,'INSTAGRAM_ACCOUNT_ID_REQUIRED')!=actual:raise ValueError('INSTAGRAM_ACCOUNT_DRIFT')
        self.store.append_evidence('ACCOUNT_VERIFICATION',account_id=actual,status='VERIFIED');self.store.audit('INSTAGRAM_ACCOUNT_VERIFIED',{'account_id':actual});return {'valid':True,'account_id':actual}
    def verify_linked_page(self,expected,identity):
        actual=str((identity or {}).get('linked_page_id') or '')
        if self._need(expected,'INSTAGRAM_LINKED_PAGE_REQUIRED')!=actual:raise ValueError('INSTAGRAM_LINKED_PAGE_DRIFT')
        self.store.append_evidence('LINKED_PAGE_VERIFICATION',linked_page_id=actual,status='VERIFIED');return {'valid':True,'linked_page_id':actual}
    def register_canary_target(self,account_id,linked_page_id,actor_id,actor_role,reason):
        if str(actor_role or '').upper() not in {'CEO','OPERATIONS_ADMIN'}:raise ValueError('INSTAGRAM_CANARY_TARGET_APPROVAL_DENIED')
        a=self._need(account_id,'INSTAGRAM_CANARY_ACCOUNT_REQUIRED');p=self._need(linked_page_id,'INSTAGRAM_LINKED_PAGE_REQUIRED');self._need(actor_id,'ACTOR_ID_REQUIRED');self._need(reason,'REASON_REQUIRED')
        return self.store.append_evidence('CANARY_TARGET',account_id=a,linked_page_id=p,status='APPROVED',approved_by=actor_id,approver_role=str(actor_role).upper(),reason=reason)
    def _target(self):return self.store.latest('CANARY_TARGET') or {}
    def request_canary(self,actor_id,actor_role,reason,account_id,linked_page_id):
        t=self._target()
        if account_id!=t.get('account_id') or linked_page_id!=t.get('linked_page_id'):raise ValueError('INSTAGRAM_CANARY_TARGET_MISMATCH')
        s=self.activation.get_provider_activation(INSTAGRAM_PROVIDER)
        if s.get('credential_health')!='HEALTHY' or s.get('provider_health')!='HEALTHY':raise ValueError('INSTAGRAM_HEALTH_REQUIRED')
        p=self.activation.request_provider_canary(INSTAGRAM_PROVIDER,actor_id,actor_role,reason);cid=str(uuid.uuid4());self.store.append_evidence('CANARY_REQUEST',account_id=account_id,linked_page_id=linked_page_id,canary_id=cid,status='READY_FOR_CANARY',requested_by=actor_id);return {'canary_id':cid,'provider':p}
    def validate_asset(self,asset):
        a=dict(asset or {})
        if str(a.get('media_type') or '').upper() not in INSTAGRAM_MEDIA_TYPES:raise ValueError('INSTAGRAM_MEDIA_TYPE_UNSUPPORTED')
        for k in ('asset_reference','asset_hash','mime_type','source_provenance'):self._need(a.get(k),f'INSTAGRAM_{k.upper()}_REQUIRED')
        if not str(a['mime_type']).lower().startswith('image/'):raise ValueError('INSTAGRAM_MIME_UNSUPPORTED')
        return {'valid':True,**a}
    def build_canary_payload(self,*,asset,caption=INSTAGRAM_CANARY_CAPTION):
        self.validate_asset(asset)
        if not str(caption).startswith('[MRHOMES CANARY]'):raise ValueError('INSTAGRAM_CANARY_LABEL_REQUIRED')
        return {'provider':INSTAGRAM_PROVIDER,'execution_mode':'CANARY','caption':caption,'asset_reference':asset['asset_reference'],'asset_hash':asset['asset_hash'],'pii':False}
    def create_canary_container(self,*,canary_id,actor_id,actor_role,payload,asset):
        req=self.store.latest('CANARY_REQUEST');self.validate_asset(asset)
        if not req or req.get('canary_id')!=canary_id:raise ValueError('INSTAGRAM_CANARY_REQUEST_REQUIRED')
        ph=self._hash(payload);ah=asset['asset_hash'];key=self.container_idempotency_key(account_id=req['account_id'],payload_hash=ph,asset_hash=ah,execution_mode='CANARY')
        prior=self.store.latest('CANARY_CONTAINER')
        if prior and prior.get('canary_id')==canary_id and prior.get('idempotency_key')==key:return prior
        r=self.adapter.create_container(canary_id=canary_id,account_id=req['account_id'],linked_page_id=req['linked_page_id'],payload=payload,payload_hash=ph,asset_hash=ah,execution_mode='CANARY',idempotency_key=key)
        if r.get('execution_mode')!='CANARY':raise ValueError('INSTAGRAM_CANARY_MODE_REQUIRED')
        cid=self._need(r.get('container_id'),'INSTAGRAM_CONTAINER_ID_REQUIRED');state=str(r.get('container_state') or 'UNKNOWN').upper()
        return self.store.append_evidence('CANARY_CONTAINER',account_id=req['account_id'],linked_page_id=req['linked_page_id'],canary_id=canary_id,container_id=cid,payload_hash=ph,asset_hash=ah,status=state,container_state=state,execution_mode='CANARY',attempt_count=1,idempotency_key=key,provider_request_id=r.get('provider_request_id',''),provider_http_status=r.get('provider_http_status'))
    def container_readiness(self,container_id):
        r=self.store.by_container(container_id)
        state=str((r or {}).get('status') or 'UNKNOWN').upper();return {'container_id':container_id,'state':state,'ready':state=='READY','stale':state=='STALE'}
    def execute_canary(self,*,canary_id,container_id,actor_id,actor_role):
        c=self.store.latest('CANARY_CONTAINER')
        if not c or c.get('canary_id')!=canary_id or c.get('container_id')!=container_id or c.get('status')!='READY':raise ValueError('INSTAGRAM_CANARY_CONTAINER_NOT_READY')
        key=self.publish_idempotency_key(account_id=c['account_id'],container_id=container_id,publisher_approval_id='CANARY',execution_mode='CANARY')
        prior=self.store.latest('CANARY_EXECUTION')
        if prior and prior.get('container_id')==container_id and prior.get('idempotency_key')==key:return prior
        r=self.adapter.publish_container(canary_id=canary_id,account_id=c['account_id'],container_id=container_id,execution_mode='CANARY',idempotency_key=key)
        media=self._need(r.get('provider_media_id'),'INSTAGRAM_PROVIDER_MEDIA_ID_REQUIRED');receipt=self._need(r.get('receipt_id'),'INSTAGRAM_RECEIPT_REQUIRED')
        row=self.store.append_evidence('CANARY_EXECUTION',account_id=c['account_id'],linked_page_id=c['linked_page_id'],canary_id=canary_id,container_id=container_id,provider_media_id=media,receipt_id=receipt,payload_hash=c['payload_hash'],asset_hash=c['asset_hash'],status=str(r.get('delivery_state') or 'UNKNOWN'),delivery_state=str(r.get('delivery_state') or 'UNKNOWN'),execution_mode='CANARY',attempt_count=1,idempotency_key=key,provider_request_id=r.get('provider_request_id',''),provider_http_status=r.get('provider_http_status'));return row
    def verify_canary(self,*,canary_id,actor_id,actor_role,evidence_refs):
        e=self.store.latest('CANARY_EXECUTION');t=self._target()
        if not e or e.get('canary_id')!=canary_id or not e.get('provider_media_id') or e.get('account_id')!=t.get('account_id') or e.get('linked_page_id')!=t.get('linked_page_id'):raise ValueError('INSTAGRAM_CANARY_EVIDENCE_INVALID')
        if len(evidence_refs or [])<2:raise ValueError('INSTAGRAM_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        p=self.activation.get_provider_activation(INSTAGRAM_PROVIDER)
        if p.get('state')=='READY_FOR_CANARY':self.activation.activate_provider_canary(INSTAGRAM_PROVIDER,actor_id,actor_role)
        out=self.activation.verify_provider_canary(INSTAGRAM_PROVIDER,evidence_refs,actor_id,actor_role,'INSTAGRAM_CANARY_VERIFIED');self.store.append_evidence('CANARY_VERIFICATION',account_id=e['account_id'],linked_page_id=e['linked_page_id'],canary_id=canary_id,container_id=e['container_id'],provider_media_id=e['provider_media_id'],receipt_id=e['receipt_id'],payload_hash=e['payload_hash'],asset_hash=e['asset_hash'],status='VERIFIED');return out
    def request_production(self,*,canary_id,production_account_id,linked_page_id,payload_hash,asset_hash,requested_by,requester_role,reason):
        v=self.store.latest('CANARY_VERIFICATION')
        if not v or v.get('canary_id')!=canary_id:raise ValueError('INSTAGRAM_CANARY_VERIFICATION_REQUIRED')
        a=self._need(production_account_id,'INSTAGRAM_PRODUCTION_ACCOUNT_REQUIRED');p=self._need(linked_page_id,'INSTAGRAM_LINKED_PAGE_REQUIRED');self._need(payload_hash,'INSTAGRAM_PAYLOAD_HASH_REQUIRED');self._need(asset_hash,'INSTAGRAM_ASSET_HASH_REQUIRED')
        av=self.store.latest('ACCOUNT_VERIFICATION');pv=self.store.latest('LINKED_PAGE_VERIFICATION')
        if not av or av.get('account_id')!=a or not pv or pv.get('linked_page_id')!=p:raise ValueError('INSTAGRAM_PRODUCTION_IDENTITY_VERIFICATION_REQUIRED')
        promo=self.activation.request_provider_production(INSTAGRAM_PROVIDER,requested_by,requester_role,[v['evidence_id'],v['receipt_id']]);self.store.append_evidence('PRODUCTION_REQUEST',account_id=a,linked_page_id=p,canary_id=canary_id,payload_hash=payload_hash,asset_hash=asset_hash,status='REQUESTED',promotion_id=promo['promotion_id'],requested_by=requested_by,reason=reason);return promo
    def approve_production(self,*,promotion_id,approved_by,approver_role,reason,requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req:raise ValueError('INSTAGRAM_PRODUCTION_REQUEST_REQUIRED')
        app=self.activation.approve_provider_production(promotion_id,INSTAGRAM_PROVIDER,approved_by,approver_role,reason,requester_id);self.store.append_evidence('PRODUCTION_APPROVAL',account_id=req['account_id'],linked_page_id=req['linked_page_id'],canary_id=req['canary_id'],payload_hash=req['payload_hash'],asset_hash=req['asset_hash'],status='APPROVED',promotion_approval_id=app['promotion_approval_id'],approved_by=approved_by);return app
    def validate_production_binding(self,*,account_id,linked_page_id,payload_hash,asset_hash):
        a=self.store.latest('PRODUCTION_APPROVAL')
        if not a:raise ValueError('INSTAGRAM_PRODUCTION_APPROVAL_REQUIRED')
        if account_id!=a['account_id']:raise ValueError('INSTAGRAM_ACCOUNT_DRIFT')
        if linked_page_id!=a['linked_page_id']:raise ValueError('INSTAGRAM_LINKED_PAGE_DRIFT')
        if payload_hash!=a['payload_hash']:raise ValueError('INSTAGRAM_PAYLOAD_DRIFT')
        if asset_hash!=a['asset_hash']:raise ValueError('INSTAGRAM_ASSET_DRIFT')
        return {'valid':True,'approval_evidence_id':a['evidence_id']}
    def activate_production(self,*,promotion_approval_id,actor_id,actor_role):return self.activation.activate_provider_production(INSTAGRAM_PROVIDER,promotion_approval_id,actor_id,actor_role)
    def _preflight(self,context,container_required=False):
        c=dict(context or {});extra=(c.get('permission_health')=='HEALTHY' and bool(c.get('account_binding_valid')) and bool(c.get('linked_page_binding_valid')))
        if container_required:
            rd=self.container_readiness(str(c.get('container_id') or ''));extra=extra and rd['ready'] and not rd['stale']
        p=self.activation.preflight(INSTAGRAM_PROVIDER,c);p['instagram_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def preflight_a(self,context):return self._preflight(context,False)
    def preflight_b(self,context):return self._preflight(context,True)
    def create_production_container(self,*,actor_id,actor_role,payload,asset,preflight_context):
        pf=self.preflight_a(preflight_context)
        if not pf['eligible']:raise ValueError('INSTAGRAM_PREFLIGHT_A_BLOCKED')
        self.validate_asset(asset);a=self.store.latest('PRODUCTION_APPROVAL');actual_payload_hash=self._hash(payload)
        if actual_payload_hash!=preflight_context.get('execution_payload_hash'):raise ValueError('INSTAGRAM_EXECUTION_PAYLOAD_HASH_MISMATCH')
        self.validate_production_binding(account_id=a['account_id'],linked_page_id=a['linked_page_id'],payload_hash=actual_payload_hash,asset_hash=asset['asset_hash'])
        key=self.container_idempotency_key(account_id=a['account_id'],payload_hash=actual_payload_hash,asset_hash=asset['asset_hash'],execution_mode='PRODUCTION')
        prior=self.store.latest('PRODUCTION_CONTAINER')
        if prior and prior.get('idempotency_key')==key:return prior
        r=self.adapter.create_container(account_id=a['account_id'],linked_page_id=a['linked_page_id'],payload=payload,payload_hash=actual_payload_hash,asset_hash=asset['asset_hash'],execution_mode='PRODUCTION',idempotency_key=key)
        cid=self._need(r.get('container_id'),'INSTAGRAM_CONTAINER_ID_REQUIRED');self.assert_container_isolation(cid);state=str(r.get('container_state') or 'UNKNOWN').upper();return self.store.append_evidence('PRODUCTION_CONTAINER',account_id=a['account_id'],linked_page_id=a['linked_page_id'],container_id=cid,payload_hash=actual_payload_hash,asset_hash=asset['asset_hash'],status=state,container_state=state,execution_mode='PRODUCTION',attempt_count=1,idempotency_key=key)
    def assert_container_isolation(self,container_id):
        c=self.store.latest('CANARY_CONTAINER')
        if c and c.get('container_id')==container_id:raise ValueError('INSTAGRAM_CANARY_CONTAINER_REUSE_BLOCKED')
        return True
    def container_reconciliation(self,container_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in INSTAGRAM_RECONCILIATION_STATES:raise ValueError('INSTAGRAM_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('CONTAINER_RECONCILIATION',container_id=container_id,status=s,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});return {'container_id':container_id,'state':s}
    def publish_reconciliation(self,execution_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in INSTAGRAM_RECONCILIATION_STATES:raise ValueError('INSTAGRAM_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('PUBLISH_RECONCILIATION',status=s,execution_id=execution_id,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});return {'execution_id':execution_id,'state':s}
    def container_retry_eligibility(self,context):
        c=dict(context or {});c['reconciliation_state']='CONFIRMED_NOT_DELIVERED' if str(c.get('reconciliation_state')).upper()=='CONFIRMED_NOT_CREATED' else c.get('reconciliation_state');return evaluate_retry_eligibility(c)
    def publish_retry_eligibility(self,context):return evaluate_retry_eligibility(context)
    def delivery_guard(self,d,r):return evaluate_delivery_safety(d,r)
    @staticmethod
    def container_idempotency_key(*,account_id,payload_hash,asset_hash,execution_mode):return hashlib.sha256('|'.join(['INSTAGRAM',account_id,payload_hash,asset_hash,execution_mode,'CONTAINER']).encode()).hexdigest()
    @staticmethod
    def publish_idempotency_key(*,account_id,container_id,publisher_approval_id,execution_mode):return hashlib.sha256('|'.join(['INSTAGRAM',account_id,container_id,publisher_approval_id,execution_mode,'PUBLISH']).encode()).hexdigest()
    def suspend(self,actor_id,actor_role,reason):return self.activation.suspend_provider(INSTAGRAM_PROVIDER,actor_id,actor_role,reason)
    def read_model(self):
        t=self._target();c=self.store.latest('CANARY_CONTAINER');p=self.store.latest('PRODUCTION_CONTAINER');return {'version':INSTAGRAM_PRODUCTION_ACTIVATION_VERSION,'provider':self.activation.get_provider_activation(INSTAGRAM_PROVIDER),'approved_canary_account_id':t.get('account_id',''),'approved_canary_linked_page_id':t.get('linked_page_id',''),'last_canary_container_id':(c or {}).get('container_id',''),'last_production_container_id':(p or {}).get('container_id',''),'real_transport_available':bool(getattr(self.adapter,'real_transport_available',False)),'real_production_automatically_enabled':False}
