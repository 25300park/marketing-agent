# -*- coding: utf-8 -*-
import hashlib,json,uuid
from src.foundations.youtube_production_activation_contracts import *
from youtube_production_activation_adapter import YouTubeProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_retry_eligibility
class YouTubeProductionActivationService:
    def __init__(self,store,*,activation_service=None,adapter_facade=None):
        self.store=store;self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path));self.adapter=adapter_facade or YouTubeProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip():raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self,context):
        r=self.adapter.configuration(context);self.store.append_evidence('CONFIGURATION',status='READY' if r.get('configured') else 'BLOCKED',configured=bool(r.get('configured')));return r
    def health(self,**kwargs):
        r=self.adapter.health_check(**kwargs);self.activation.set_health(YOUTUBE_PROVIDER,credential_health=r.get('credential_health','UNKNOWN'),provider_health=r.get('provider_health','UNKNOWN'));self.store.append_evidence('HEALTH_CHECK',status=r.get('provider_health'),channel_id=r.get('youtube_channel_id',''),credential_health=r.get('credential_health'),upload_capability=r.get('upload_capability'));return {k:v for k,v in r.items() if k.lower() not in {'access_token','refresh_token','client_secret','authorization','raw_response'}}
    def verify_channel_identity(self,expected,identity):
        actual=str((identity or {}).get('youtube_channel_id') or '')
        if self._need(expected,'YOUTUBE_CHANNEL_ID_REQUIRED')!=actual:raise ValueError('YOUTUBE_CHANNEL_DRIFT')
        row=self.store.append_evidence('CHANNEL_VERIFICATION',status='VERIFIED',channel_id=actual,channel_title=str((identity or {}).get('youtube_channel_title') or ''));return {'valid':True,'channel_id':actual,'evidence_id':row['evidence_id']}
    def verify_upload_capability(self,capability):
        c=dict(capability or {})
        if not bool(c.get('upload_scope_granted')):raise ValueError('YOUTUBE_INSUFFICIENT_SCOPE')
        if not bool(c.get('quota_available',True)):raise ValueError('YOUTUBE_QUOTA_LIMITED')
        row=self.store.append_evidence('CAPABILITY_VERIFICATION',status='VERIFIED',upload_scope_granted=True,quota_available=True);return {'valid':True,'evidence_id':row['evidence_id']}
    def register_canary_target(self,channel_id,actor_id,actor_role,reason):
        if str(actor_role or '').upper() not in {'CEO','OPERATIONS_ADMIN'}:raise ValueError('YOUTUBE_CANARY_TARGET_APPROVAL_DENIED')
        return self.store.append_evidence('CANARY_TARGET',status='APPROVED',channel_id=self._need(channel_id,'YOUTUBE_CANARY_CHANNEL_REQUIRED'),approved_by=self._need(actor_id,'ACTOR_ID_REQUIRED'),approver_role=str(actor_role).upper(),reason=self._need(reason,'REASON_REQUIRED'))
    def _target(self):return self.store.latest('CANARY_TARGET') or {}
    def request_canary(self,actor_id,actor_role,reason,channel_id):
        t=self._target()
        if channel_id!=t.get('channel_id'):raise ValueError('YOUTUBE_CANARY_CHANNEL_MISMATCH')
        p=self.activation.get_provider_activation(YOUTUBE_PROVIDER)
        if p.get('credential_health')!='HEALTHY' or p.get('provider_health')!='HEALTHY':raise ValueError('YOUTUBE_HEALTH_REQUIRED')
        if not self.store.latest('CAPABILITY_VERIFICATION'):raise ValueError('YOUTUBE_UPLOAD_CAPABILITY_REQUIRED')
        self.activation.request_provider_canary(YOUTUBE_PROVIDER,actor_id,actor_role,reason);cid='YTC-'+uuid.uuid4().hex;self.store.append_evidence('CANARY_REQUEST',status='READY_FOR_CANARY',canary_id=cid,channel_id=channel_id,requested_by=actor_id);return {'canary_id':cid}
    def build_canary_metadata(self,asset):
        self.validate_asset(asset)
        return {'provider':YOUTUBE_PROVIDER,'execution_mode':'CANARY','title':YOUTUBE_CANARY_TITLE,'description':'Controlled activation verification only','visibility':YOUTUBE_CANARY_VISIBILITY,'asset_hash':asset['asset_hash'],'media_type':'VIDEO','pii':False}
    def validate_asset(self,asset):
        a=dict(asset or {})
        for k in ('asset_reference','asset_hash','mime_type','file_size','video_duration','source_provenance'):self._need(a.get(k),f'YOUTUBE_{k.upper()}_REQUIRED')
        if str(a.get('media_type') or 'VIDEO').upper()!='VIDEO':raise ValueError('YOUTUBE_UNSUPPORTED_MEDIA_TYPE')
        if not str(a.get('mime_type')).lower().startswith('video/'):raise ValueError('YOUTUBE_VIDEO_MIME_REQUIRED')
        return {'valid':True,'asset_hash':a['asset_hash']}
    @staticmethod
    def idempotency_key(*,channel_id,asset_hash,payload_hash,publisher_approval_id,execution_mode):return hashlib.sha256('|'.join(['YOUTUBE',channel_id,asset_hash,payload_hash,publisher_approval_id,execution_mode]).encode()).hexdigest()
    def upload_canary(self,*,canary_id,actor_id,actor_role,metadata,asset):
        req=self.store.latest('CANARY_REQUEST');self.validate_asset(asset)
        if not req or req.get('canary_id')!=canary_id:raise ValueError('YOUTUBE_CANARY_REQUEST_REQUIRED')
        if metadata.get('execution_mode')!='CANARY' or metadata.get('visibility')!='PRIVATE':raise ValueError('YOUTUBE_CANARY_VISIBILITY_REQUIRED')
        if metadata.get('asset_hash')!=asset.get('asset_hash'):raise ValueError('YOUTUBE_VIDEO_ASSET_DRIFT')
        ph=self._hash(metadata);key=self.idempotency_key(channel_id=req['channel_id'],asset_hash=asset['asset_hash'],payload_hash=ph,publisher_approval_id='CANARY',execution_mode='CANARY');prior=self.store.latest('CANARY_UPLOAD')
        if prior and prior.get('idempotency_key')==key:return prior
        r=self.adapter.upload_video(channel_id=req['channel_id'],metadata=metadata,asset=asset,execution_mode='CANARY',idempotency_key=key)
        vid=self._need(r.get('provider_video_id'),'YOUTUBE_VIDEO_ID_REQUIRED');receipt=self._need(r.get('receipt_id'),'YOUTUBE_RECEIPT_REQUIRED')
        return self.store.append_evidence('CANARY_UPLOAD',status=str(r.get('delivery_state') or 'UPLOAD_UNKNOWN'),delivery_state=str(r.get('delivery_state') or 'UPLOAD_UNKNOWN'),processing_state=str(r.get('processing_state') or 'PROCESSING_UNKNOWN'),canary_id=canary_id,channel_id=req['channel_id'],provider_video_id=vid,provider_request_id=r.get('provider_request_id',''),receipt_id=receipt,payload_hash=ph,asset_hash=asset['asset_hash'],visibility=metadata['visibility'],execution_mode='CANARY',idempotency_key=key)
    def verify_processing(self,provider_video_id,state):
        s=str(state or '').upper()
        if s!='PROCESSING_COMPLETE':raise ValueError('YOUTUBE_PROCESSING_NOT_COMPLETE')
        row=self.store.append_evidence('PROCESSING_VERIFICATION',status='PROCESSING_COMPLETE',provider_video_id=self._need(provider_video_id,'YOUTUBE_VIDEO_ID_REQUIRED'));return {'valid':True,'evidence_id':row['evidence_id']}
    def verify_canary(self,canary_id,actor_id,actor_role,evidence_refs):
        e=self.store.latest('CANARY_UPLOAD');t=self._target();p=self.store.latest('PROCESSING_VERIFICATION')
        if not e or e.get('canary_id')!=canary_id or e.get('channel_id')!=t.get('channel_id') or e.get('visibility')!='PRIVATE' or e.get('execution_mode')!='CANARY':raise ValueError('YOUTUBE_CANARY_EVIDENCE_INVALID')
        if not p or p.get('provider_video_id')!=e.get('provider_video_id'):raise ValueError('YOUTUBE_PROCESSING_VERIFICATION_REQUIRED')
        if len(evidence_refs or [])<2:raise ValueError('YOUTUBE_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        state=self.activation.get_provider_activation(YOUTUBE_PROVIDER).get('state')
        if state=='READY_FOR_CANARY':self.activation.activate_provider_canary(YOUTUBE_PROVIDER,actor_id,actor_role)
        out=self.activation.verify_provider_canary(YOUTUBE_PROVIDER,evidence_refs,actor_id,actor_role,'YOUTUBE_CANARY_VERIFIED');self.store.append_evidence('CANARY_VERIFICATION',status='VERIFIED',canary_id=canary_id,channel_id=e['channel_id'],provider_video_id=e['provider_video_id'],receipt_id=e['receipt_id'],payload_hash=e['payload_hash'],asset_hash=e['asset_hash']);return out
    def request_production(self,*,canary_id,production_channel_id,payload_hash,asset_hash,visibility_policy,requested_by,requester_role,reason):
        v=self.store.latest('CANARY_VERIFICATION');ch=self.store.latest('CHANNEL_VERIFICATION')
        if not v or v.get('canary_id')!=canary_id:raise ValueError('YOUTUBE_CANARY_VERIFICATION_REQUIRED')
        if not ch or ch.get('channel_id')!=production_channel_id:raise ValueError('YOUTUBE_PRODUCTION_CHANNEL_VERIFICATION_REQUIRED')
        promo=self.activation.request_provider_production(YOUTUBE_PROVIDER,requested_by,requester_role,[v['evidence_id'],v['receipt_id']]);self.store.append_evidence('PRODUCTION_REQUEST',status='REQUESTED',promotion_id=promo['promotion_id'],canary_id=canary_id,channel_id=production_channel_id,payload_hash=self._need(payload_hash,'YOUTUBE_PAYLOAD_HASH_REQUIRED'),asset_hash=self._need(asset_hash,'YOUTUBE_ASSET_HASH_REQUIRED'),visibility_policy=self._need(visibility_policy,'YOUTUBE_VISIBILITY_POLICY_REQUIRED'),requested_by=requested_by,reason=reason);return promo
    def approve_production(self,promotion_id,approved_by,approver_role,reason,requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req:raise ValueError('YOUTUBE_PRODUCTION_REQUEST_REQUIRED')
        app=self.activation.approve_provider_production(promotion_id,YOUTUBE_PROVIDER,approved_by,approver_role,reason,requester_id);self.store.append_evidence('PRODUCTION_APPROVAL',status='APPROVED',promotion_approval_id=app['promotion_approval_id'],channel_id=req['channel_id'],payload_hash=req['payload_hash'],asset_hash=req['asset_hash'],visibility_policy=req['visibility_policy'],approved_by=approved_by);return app
    def validate_production_binding(self,*,channel_id,payload_hash,asset_hash,visibility_policy):
        a=self.store.latest('PRODUCTION_APPROVAL')
        if not a:raise ValueError('YOUTUBE_PRODUCTION_APPROVAL_REQUIRED')
        if channel_id!=a['channel_id']:raise ValueError('YOUTUBE_CHANNEL_DRIFT')
        if payload_hash!=a['payload_hash']:raise ValueError('YOUTUBE_PAYLOAD_DRIFT')
        if asset_hash!=a['asset_hash']:raise ValueError('YOUTUBE_VIDEO_ASSET_DRIFT')
        if visibility_policy!=a['visibility_policy']:raise ValueError('YOUTUBE_VISIBILITY_DRIFT')
        return {'valid':True,'approval_evidence_id':a['evidence_id']}
    def activate_production(self,approval_id,actor_id,actor_role):return self.activation.activate_provider_production(YOUTUBE_PROVIDER,approval_id,actor_id,actor_role)
    def preflight_upload(self,context):
        c=dict(context or {});extra=all(bool(c.get(k)) for k in ('channel_binding_valid','asset_binding_valid','payload_binding_valid','visibility_approval_valid')) and not bool(c.get('unresolved_upload'));p=self.activation.preflight(YOUTUBE_PROVIDER,c);p['youtube_upload_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def preflight_visibility(self,context):
        c=dict(context or {});extra=all(bool(c.get(k)) for k in ('channel_binding_valid','asset_binding_valid','payload_binding_valid','visibility_binding_valid','processing_complete','provider_video_id_valid'));p=self.activation.preflight(YOUTUBE_PROVIDER,c);p['youtube_visibility_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def record_confirmed_upload(self,*,channel_id,asset_hash,payload_hash,publisher_approval_id,provider_video_id,receipt_id):return self.store.append_evidence('CONFIRMED_UPLOAD',status='CONFIRMED_UPLOADED',channel_id=channel_id,asset_hash=asset_hash,payload_hash=payload_hash,publisher_approval_id=publisher_approval_id,provider_video_id=provider_video_id,receipt_id=receipt_id)
    def duplicate_upload_guard(self,*,channel_id,asset_hash,payload_hash,publisher_approval_id):
        d=self.store.latest('CONFIRMED_UPLOAD') or {};blocked=all([d.get('channel_id')==channel_id,d.get('asset_hash')==asset_hash,d.get('payload_hash')==payload_hash,d.get('publisher_approval_id')==publisher_approval_id,d.get('status')=='CONFIRMED_UPLOADED']);return {'blocked':blocked,'reason':'DUPLICATE_VIDEO_UPLOAD' if blocked else ''}
    def reconcile(self,execution_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in YOUTUBE_RECONCILIATION_STATES:raise ValueError('YOUTUBE_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('RECONCILIATION',status=s,execution_id=execution_id,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});return {'execution_id':execution_id,'state':s}
    def retry_eligibility(self,c):return evaluate_retry_eligibility(c)
    @staticmethod
    def quota_policy(state):return {'state':str(state or '').upper(),'immediate_retry_allowed':False,'fresh_authority_required':True}
    def suspend(self,actor_id,actor_role,reason):return self.activation.suspend_provider(YOUTUBE_PROVIDER,actor_id,actor_role,reason)
    def read_model(self):
        t=self._target();e=self.store.latest('CANARY_UPLOAD') or {};return {'version':YOUTUBE_PRODUCTION_ACTIVATION_VERSION,'provider':self.activation.get_provider_activation(YOUTUBE_PROVIDER),'approved_canary_channel_id':t.get('channel_id',''),'last_canary_video_id':e.get('provider_video_id',''),'processing_state':e.get('processing_state',''),'visibility':e.get('visibility',''),'real_transport_available':bool(getattr(self.adapter,'real_transport_available',False)),'real_production_automatically_enabled':False}
