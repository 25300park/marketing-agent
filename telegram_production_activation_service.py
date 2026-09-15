# -*- coding: utf-8 -*-
import hashlib,json,uuid
from src.foundations.telegram_production_activation_contracts import *
from telegram_production_activation_adapter import TelegramProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_delivery_safety,evaluate_retry_eligibility
class TelegramProductionActivationService:
    def __init__(self,store,*,activation_service=None,adapter_facade=None):
        self.store=store;self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path));self.adapter=adapter_facade or TelegramProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip():raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self,context):
        r=self.adapter.configuration(context);self.store.append_evidence('CONFIGURATION',status='READY' if r.get('configured') else 'BLOCKED',configured=bool(r.get('configured')));return r
    def health(self,**kwargs):
        r=self.adapter.health_check(**kwargs);self.activation.set_health(TELEGRAM_PROVIDER,credential_health=r.get('credential_health','UNKNOWN'),provider_health=r.get('provider_health','UNKNOWN'));self.store.append_evidence('HEALTH_CHECK',status=r.get('provider_health'),bot_id=r.get('bot_id',''),chat_id=r.get('chat_id',''),credential_health=r.get('credential_health'));return {k:v for k,v in r.items() if k.lower() not in {'bot_token','authorization','raw_response'}}
    def verify_bot_identity(self,expected,identity):
        actual=str((identity or {}).get('bot_id') or '')
        if self._need(expected,'TELEGRAM_BOT_ID_REQUIRED')!=actual:raise ValueError('TELEGRAM_BOT_IDENTITY_DRIFT')
        row=self.store.append_evidence('BOT_VERIFICATION',status='VERIFIED',bot_id=actual,bot_username=str((identity or {}).get('bot_username') or ''));return {'valid':True,'bot_id':actual,'evidence_id':row['evidence_id']}
    def verify_chat_target(self,expected,identity):
        actual=str((identity or {}).get('chat_id') or '')
        if self._need(expected,'TELEGRAM_CHAT_ID_REQUIRED')!=actual:raise ValueError('TELEGRAM_CHAT_TARGET_DRIFT')
        row=self.store.append_evidence('CHAT_VERIFICATION',status='VERIFIED',chat_id=actual,chat_type=str((identity or {}).get('chat_type') or ''));return {'valid':True,'chat_id':actual,'evidence_id':row['evidence_id']}
    def register_canary_target(self,chat_id,bot_id,actor_id,actor_role,reason):
        if str(actor_role or '').upper() not in {'CEO','OPERATIONS_ADMIN'}:raise ValueError('TELEGRAM_CANARY_TARGET_APPROVAL_DENIED')
        return self.store.append_evidence('CANARY_TARGET',status='APPROVED',chat_id=self._need(chat_id,'TELEGRAM_CANARY_CHAT_REQUIRED'),bot_id=self._need(bot_id,'TELEGRAM_BOT_ID_REQUIRED'),approved_by=self._need(actor_id,'ACTOR_ID_REQUIRED'),approver_role=str(actor_role).upper(),reason=self._need(reason,'REASON_REQUIRED'))
    def _target(self):return self.store.latest('CANARY_TARGET') or {}
    def request_canary(self,actor_id,actor_role,reason,chat_id,bot_id):
        t=self._target()
        if chat_id!=t.get('chat_id') or bot_id!=t.get('bot_id'):raise ValueError('TELEGRAM_CANARY_CHAT_MISMATCH')
        p=self.activation.get_provider_activation(TELEGRAM_PROVIDER)
        if p.get('credential_health')!='HEALTHY' or p.get('provider_health')!='HEALTHY':raise ValueError('TELEGRAM_HEALTH_REQUIRED')
        self.activation.request_provider_canary(TELEGRAM_PROVIDER,actor_id,actor_role,reason);cid='TGC-'+uuid.uuid4().hex;self.store.append_evidence('CANARY_REQUEST',status='READY_FOR_CANARY',canary_id=cid,chat_id=chat_id,bot_id=bot_id,requested_by=actor_id);return {'canary_id':cid}
    def build_canary_payload(self,message=TELEGRAM_CANARY_MESSAGE):
        if not str(message).startswith('[MRHOMES CANARY]'):raise ValueError('TELEGRAM_CANARY_LABEL_REQUIRED')
        return {'provider':TELEGRAM_PROVIDER,'execution_mode':'CANARY','message_type':'TEXT','message':message,'asset_binding':self.text_asset_binding(),'pii':False}
    @staticmethod
    def text_asset_binding():return {'asset_type':'NONE','asset_hash':''}
    def execute_canary(self,*,canary_id,actor_id,actor_role,payload):
        req=self.store.latest('CANARY_REQUEST')
        if not req or req.get('canary_id')!=canary_id:raise ValueError('TELEGRAM_CANARY_REQUEST_REQUIRED')
        if str(payload.get('message_type') or '').upper()!='TEXT' or payload.get('execution_mode')!='CANARY':raise ValueError('TELEGRAM_CANARY_PAYLOAD_INVALID')
        ph=self._hash(payload);key=self.idempotency_key(bot_id=req['bot_id'],chat_id=req['chat_id'],payload_hash=ph,publisher_approval_id='CANARY',execution_mode='CANARY');prior=self.store.latest('CANARY_EXECUTION')
        if prior and prior.get('idempotency_key')==key:return prior
        r=self.adapter.send_message(bot_id=req['bot_id'],chat_id=req['chat_id'],message=payload['message'],execution_mode='CANARY',idempotency_key=key)
        if str(r.get('execution_mode') or '')!='CANARY':raise ValueError('TELEGRAM_CANARY_MODE_REQUIRED')
        mid=self._need(r.get('provider_message_id'),'TELEGRAM_MESSAGE_ID_REQUIRED');receipt=self._need(r.get('receipt_id'),'TELEGRAM_RECEIPT_REQUIRED')
        return self.store.append_evidence('CANARY_EXECUTION',status=str(r.get('delivery_state') or 'UNKNOWN'),delivery_state=str(r.get('delivery_state') or 'UNKNOWN'),canary_id=canary_id,bot_id=req['bot_id'],chat_id=req['chat_id'],provider_message_id=mid,provider_request_id=r.get('provider_request_id',''),receipt_id=receipt,payload_hash=ph,asset_hash='',execution_mode='CANARY',idempotency_key=key,attempt_count=1,provider_status=r.get('provider_status'))
    def verify_canary(self,canary_id,actor_id,actor_role,evidence_refs):
        e=self.store.latest('CANARY_EXECUTION');t=self._target()
        if not e or e.get('canary_id')!=canary_id or not e.get('provider_message_id') or e.get('chat_id')!=t.get('chat_id') or e.get('bot_id')!=t.get('bot_id'):raise ValueError('TELEGRAM_CANARY_EVIDENCE_INVALID')
        if len(evidence_refs or [])<2:raise ValueError('TELEGRAM_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        p=self.activation.get_provider_activation(TELEGRAM_PROVIDER)
        if p.get('state')=='READY_FOR_CANARY':self.activation.activate_provider_canary(TELEGRAM_PROVIDER,actor_id,actor_role)
        out=self.activation.verify_provider_canary(TELEGRAM_PROVIDER,evidence_refs,actor_id,actor_role,'TELEGRAM_CANARY_VERIFIED');self.store.append_evidence('CANARY_VERIFICATION',status='VERIFIED',canary_id=canary_id,bot_id=e['bot_id'],chat_id=e['chat_id'],provider_message_id=e['provider_message_id'],receipt_id=e['receipt_id'],payload_hash=e['payload_hash']);return out
    def request_production(self,*,canary_id,production_chat_id,bot_id,payload_hash,requested_by,requester_role,reason):
        v=self.store.latest('CANARY_VERIFICATION')
        if not v or v.get('canary_id')!=canary_id:raise ValueError('TELEGRAM_CANARY_VERIFICATION_REQUIRED')
        c=self.store.latest('CHAT_VERIFICATION');b=self.store.latest('BOT_VERIFICATION')
        if not c or c.get('chat_id')!=production_chat_id or not b or b.get('bot_id')!=bot_id:raise ValueError('TELEGRAM_PRODUCTION_IDENTITY_VERIFICATION_REQUIRED')
        promo=self.activation.request_provider_production(TELEGRAM_PROVIDER,requested_by,requester_role,[v['evidence_id'],v['receipt_id']]);self.store.append_evidence('PRODUCTION_REQUEST',status='REQUESTED',promotion_id=promo['promotion_id'],canary_id=canary_id,chat_id=production_chat_id,bot_id=bot_id,payload_hash=self._need(payload_hash,'TELEGRAM_PAYLOAD_HASH_REQUIRED'),requested_by=requested_by,reason=reason);return promo
    def approve_production(self,promotion_id,approved_by,approver_role,reason,requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req:raise ValueError('TELEGRAM_PRODUCTION_REQUEST_REQUIRED')
        app=self.activation.approve_provider_production(promotion_id,TELEGRAM_PROVIDER,approved_by,approver_role,reason,requester_id);self.store.append_evidence('PRODUCTION_APPROVAL',status='APPROVED',promotion_approval_id=app['promotion_approval_id'],chat_id=req['chat_id'],bot_id=req['bot_id'],payload_hash=req['payload_hash'],approved_by=approved_by);return app
    def validate_production_binding(self,*,chat_id,bot_id,payload_hash):
        a=self.store.latest('PRODUCTION_APPROVAL')
        if not a:raise ValueError('TELEGRAM_PRODUCTION_APPROVAL_REQUIRED')
        if chat_id!=a['chat_id']:raise ValueError('TELEGRAM_CHAT_TARGET_DRIFT')
        if bot_id!=a['bot_id']:raise ValueError('TELEGRAM_BOT_IDENTITY_DRIFT')
        if payload_hash!=a['payload_hash']:raise ValueError('TELEGRAM_PAYLOAD_DRIFT')
        return {'valid':True,'approval_evidence_id':a['evidence_id']}
    def activate_production(self,approval_id,actor_id,actor_role):return self.activation.activate_provider_production(TELEGRAM_PROVIDER,approval_id,actor_id,actor_role)
    def preflight(self,context):
        c=dict(context or {});extra=bool(c.get('bot_binding_valid')) and bool(c.get('chat_binding_valid')) and bool(c.get('payload_binding_valid'));p=self.activation.preflight(TELEGRAM_PROVIDER,c);p['telegram_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def record_confirmed_delivery(self,*,chat_id,bot_id,payload_hash,publisher_approval_id,provider_message_id,receipt_id):return self.store.append_evidence('CONFIRMED_DELIVERY',status='CONFIRMED_DELIVERED',chat_id=chat_id,bot_id=bot_id,payload_hash=payload_hash,publisher_approval_id=publisher_approval_id,provider_message_id=provider_message_id,receipt_id=receipt_id)
    def duplicate_send_guard(self,*,chat_id,bot_id,payload_hash,publisher_approval_id):
        d=self.store.latest('CONFIRMED_DELIVERY') or {};blocked=all([d.get('chat_id')==chat_id,d.get('bot_id')==bot_id,d.get('payload_hash')==payload_hash,d.get('publisher_approval_id')==publisher_approval_id,d.get('status')=='CONFIRMED_DELIVERED']);return {'blocked':blocked,'reason':'DUPLICATE_CONFIRMED_SEND' if blocked else ''}
    def reconcile(self,execution_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in TELEGRAM_RECONCILIATION_STATES:raise ValueError('TELEGRAM_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('RECONCILIATION',status=s,execution_id=execution_id,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});return {'execution_id':execution_id,'state':s}
    def retry_eligibility(self,c):return evaluate_retry_eligibility(c)
    def delivery_guard(self,d,r):return evaluate_delivery_safety(d,r)
    @staticmethod
    def rate_limit_policy(state):return {'state':str(state or '').upper(),'immediate_retry_allowed':False,'fresh_authority_required':True}
    @staticmethod
    def idempotency_key(*,bot_id,chat_id,payload_hash,publisher_approval_id,execution_mode):return hashlib.sha256('|'.join(['TELEGRAM',bot_id,chat_id,payload_hash,publisher_approval_id,execution_mode]).encode()).hexdigest()
    def suspend(self,actor_id,actor_role,reason):return self.activation.suspend_provider(TELEGRAM_PROVIDER,actor_id,actor_role,reason)
    def read_model(self):
        t=self._target();e=self.store.latest('CANARY_EXECUTION') or {};return {'version':TELEGRAM_PRODUCTION_ACTIVATION_VERSION,'provider':self.activation.get_provider_activation(TELEGRAM_PROVIDER),'approved_canary_chat_id':t.get('chat_id',''),'approved_canary_bot_id':t.get('bot_id',''),'last_canary_message_id':e.get('provider_message_id',''),'real_transport_available':bool(getattr(self.adapter,'real_transport_available',False)),'real_production_automatically_enabled':False}
