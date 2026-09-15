# -*- coding: utf-8 -*-
import hashlib,json,uuid
from src.foundations.tiktok_production_activation_contracts import *
from tiktok_production_activation_adapter import TikTokProductionAdapterFacade
from production_activation_service import ProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_delivery_guard import evaluate_retry_eligibility
class TikTokProductionActivationService:
    def __init__(self,store,*,activation_service=None,adapter_facade=None):
        self.store=store;self.activation=activation_service or ProductionActivationService(ProductionActivationStore(getattr(store,'base_store',None) or store.db_path));self.adapter=adapter_facade or TikTokProductionAdapterFacade()
    @staticmethod
    def _need(v,code):
        if not str(v or '').strip():raise ValueError(code)
        return str(v).strip()
    @staticmethod
    def _hash(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    def configuration(self,context):
        r=self.adapter.configuration(context);self.store.append_evidence('CONFIGURATION',status='READY' if r.get('configured') else 'BLOCKED',configured=bool(r.get('configured')));return r
    def health(self,**kwargs):
        r=self.adapter.health_check(**kwargs);self.activation.set_health(TIKTOK_PROVIDER,credential_health=r.get('credential_health','UNKNOWN'),provider_health=r.get('provider_health','UNKNOWN'));self.store.append_evidence('HEALTH_CHECK',status=r.get('provider_health'),creator_open_id=r.get('creator_open_id',''),credential_health=r.get('credential_health'),upload_capability=r.get('upload_capability'),direct_post_capability=r.get('direct_post_capability'));return {k:v for k,v in r.items() if k.lower() not in {'access_token','refresh_token','client_secret','authorization','raw_response'}}
    def verify_creator_identity(self,expected,identity):
        actual=str((identity or {}).get('creator_open_id') or '')
        if self._need(expected,'TIKTOK_CREATOR_OPEN_ID_REQUIRED')!=actual:raise ValueError('TIKTOK_CREATOR_IDENTITY_DRIFT')
        row=self.store.append_evidence('CREATOR_VERIFICATION',status='VERIFIED',creator_open_id=actual,creator_username=str((identity or {}).get('creator_username') or ''),creator_nickname=str((identity or {}).get('creator_nickname') or ''));return {'valid':True,'creator_open_id':actual,'evidence_id':row['evidence_id']}
    def verify_capability(self,c):
        x=dict(c or {});mode=str(x.get('posting_mode') or '').upper()
        if mode not in TIKTOK_POSTING_MODES:raise ValueError('TIKTOK_POSTING_MODE_INVALID')
        scope=bool(x.get('video_upload_scope_granted')) if mode=='MEDIA_UPLOAD' else bool(x.get('video_publish_scope_granted'))
        if not scope:raise ValueError('TIKTOK_INSUFFICIENT_SCOPE')
        audit=str(x.get('client_audit_state') or 'UNKNOWN').upper()
        if audit not in TIKTOK_CLIENT_AUDIT_STATES:raise ValueError('TIKTOK_CLIENT_AUDIT_STATE_INVALID')
        public='AVAILABLE' if mode=='DIRECT_POST' and audit=='AUDITED' and 'PUBLIC_TO_EVERYONE' in (x.get('privacy_level_options') or []) else 'RESTRICTED'
        row=self.store.append_evidence('CAPABILITY_VERIFICATION',status='VERIFIED',posting_mode=mode,upload_capability='AVAILABLE' if mode=='MEDIA_UPLOAD' else 'NOT_VERIFIED',direct_post_capability='AVAILABLE' if mode=='DIRECT_POST' else 'NOT_VERIFIED',public_post_capability=public,client_audit_state=audit,privacy_level_options=x.get('privacy_level_options') or [],max_video_post_duration_sec=int(x.get('max_video_post_duration_sec') or 0));return {'valid':True,**{k:row[k] for k in ('posting_mode','public_post_capability','client_audit_state')},'evidence_id':row['evidence_id']}
    def verify_privacy(self,privacy_level,options):
        p=self._need(privacy_level,'TIKTOK_PRIVACY_LEVEL_REQUIRED');opts=list(options or [])
        if p not in opts:raise ValueError('TIKTOK_PRIVACY_NOT_ALLOWED')
        row=self.store.append_evidence('PRIVACY_VERIFICATION',status='VERIFIED',privacy_level=p,privacy_level_options=opts);return {'valid':True,'privacy_level':p,'evidence_id':row['evidence_id']}
    def register_canary_creator(self,creator_open_id,actor_id,actor_role,reason):
        if str(actor_role or '').upper() not in {'CEO','OPERATIONS_ADMIN'}:raise ValueError('TIKTOK_CANARY_CREATOR_APPROVAL_DENIED')
        return self.store.append_evidence('CANARY_TARGET',status='APPROVED',creator_open_id=self._need(creator_open_id,'TIKTOK_CANARY_CREATOR_REQUIRED'),approved_by=self._need(actor_id,'ACTOR_ID_REQUIRED'),approver_role=str(actor_role).upper(),reason=self._need(reason,'REASON_REQUIRED'))
    def _target(self):return self.store.latest('CANARY_TARGET') or {}
    def request_canary(self,actor_id,actor_role,reason,creator_open_id,posting_mode):
        t=self._target();mode=str(posting_mode or '').upper()
        if creator_open_id!=t.get('creator_open_id'):raise ValueError('TIKTOK_CANARY_CREATOR_MISMATCH')
        cap=self.store.latest('CAPABILITY_VERIFICATION') or {}
        if cap.get('posting_mode')!=mode:raise ValueError('TIKTOK_POSTING_MODE_NOT_APPROVED')
        p=self.activation.get_provider_activation(TIKTOK_PROVIDER)
        if p.get('credential_health')!='HEALTHY' or p.get('provider_health')!='HEALTHY':raise ValueError('TIKTOK_HEALTH_REQUIRED')
        self.activation.request_provider_canary(TIKTOK_PROVIDER,actor_id,actor_role,reason);cid='TTC-'+uuid.uuid4().hex;self.store.append_evidence('CANARY_REQUEST',status='READY_FOR_CANARY',canary_id=cid,creator_open_id=creator_open_id,posting_mode=mode,requested_by=actor_id);return {'canary_id':cid}
    def validate_asset(self,a):
        x=dict(a or {})
        for k in ('asset_reference','asset_hash','mime_type','file_size','duration','width','height','frame_rate','source_provenance'):self._need(x.get(k),f'TIKTOK_{k.upper()}_REQUIRED')
        if str(x.get('media_type') or 'VIDEO').upper()!='VIDEO' or not str(x.get('mime_type')).lower().startswith('video/'):raise ValueError('TIKTOK_VIDEO_ONLY_REQUIRED')
        return {'valid':True,'asset_hash':x['asset_hash']}
    def build_canary_metadata(self,asset,posting_mode='DIRECT_POST'):
        self.validate_asset(asset);mode=str(posting_mode).upper()
        if mode not in TIKTOK_POSTING_MODES:raise ValueError('TIKTOK_POSTING_MODE_INVALID')
        return {'provider':TIKTOK_PROVIDER,'execution_mode':'CANARY','caption':TIKTOK_CANARY_CAPTION,'privacy_level':TIKTOK_CANARY_PRIVACY,'disable_comment':True,'disable_duet':True,'disable_stitch':True,'asset_hash':asset['asset_hash'],'media_type':'VIDEO','posting_mode':mode,'pii':False}
    @staticmethod
    def idempotency_key(*,creator_open_id,asset_hash,payload_hash,posting_mode,privacy_level,publisher_approval_id,execution_mode):return hashlib.sha256('|'.join(['TIKTOK',creator_open_id,asset_hash,payload_hash,posting_mode,privacy_level,publisher_approval_id,execution_mode]).encode()).hexdigest()
    def execute_canary(self,*,canary_id,actor_id,actor_role,metadata,asset):
        req=self.store.latest('CANARY_REQUEST');self.validate_asset(asset)
        if not req or req.get('canary_id')!=canary_id:raise ValueError('TIKTOK_CANARY_REQUEST_REQUIRED')
        if metadata.get('execution_mode')!='CANARY' or metadata.get('posting_mode')!=req.get('posting_mode') or metadata.get('privacy_level')!='SELF_ONLY':raise ValueError('TIKTOK_CANARY_BINDING_INVALID')
        if metadata.get('asset_hash')!=asset.get('asset_hash'):raise ValueError('TIKTOK_VIDEO_ASSET_DRIFT')
        ph=self._hash(metadata);key=self.idempotency_key(creator_open_id=req['creator_open_id'],asset_hash=asset['asset_hash'],payload_hash=ph,posting_mode=req['posting_mode'],privacy_level=metadata['privacy_level'],publisher_approval_id='CANARY',execution_mode='CANARY');prior=self.store.latest('CANARY_EXECUTION')
        if prior and prior.get('idempotency_key')==key:return prior
        r=self.adapter.post_video(creator_open_id=req['creator_open_id'],metadata=metadata,asset=asset,execution_mode='CANARY',idempotency_key=key,posting_mode=req['posting_mode'])
        pid=self._need(r.get('publish_id'),'TIKTOK_PUBLISH_ID_REQUIRED');receipt=self._need(r.get('receipt_id'),'TIKTOK_RECEIPT_REQUIRED')
        return self.store.append_evidence('CANARY_EXECUTION',status=str(r.get('delivery_state') or 'POSTING_UNKNOWN'),delivery_state=str(r.get('delivery_state') or 'POSTING_UNKNOWN'),processing_state=str(r.get('processing_state') or 'UNKNOWN'),canary_id=canary_id,creator_open_id=req['creator_open_id'],posting_mode=req['posting_mode'],publish_id=pid,provider_request_id=r.get('provider_request_id',''),receipt_id=receipt,payload_hash=ph,asset_hash=asset['asset_hash'],privacy_level=metadata['privacy_level'],execution_mode='CANARY',idempotency_key=key)
    def verify_status(self,publish_id,state,posting_mode):
        s=str(state or '').upper();mode=str(posting_mode or '').upper();allowed={'DIRECT_POST':{'PUBLISH_COMPLETE'},'MEDIA_UPLOAD':{'INBOX_READY'}}
        if s not in allowed.get(mode,set()):raise ValueError('TIKTOK_CANARY_STATUS_NOT_VERIFIED')
        row=self.store.append_evidence('STATUS_VERIFICATION',status=s,publish_id=self._need(publish_id,'TIKTOK_PUBLISH_ID_REQUIRED'),posting_mode=mode);return {'valid':True,'evidence_id':row['evidence_id'],'state':s}
    def verify_canary(self,canary_id,actor_id,actor_role,evidence_refs):
        e=self.store.latest('CANARY_EXECUTION');t=self._target();s=self.store.latest('STATUS_VERIFICATION')
        if not e or e.get('canary_id')!=canary_id or e.get('creator_open_id')!=t.get('creator_open_id') or e.get('privacy_level')!='SELF_ONLY' or e.get('execution_mode')!='CANARY':raise ValueError('TIKTOK_CANARY_EVIDENCE_INVALID')
        if not s or s.get('publish_id')!=e.get('publish_id') or s.get('posting_mode')!=e.get('posting_mode'):raise ValueError('TIKTOK_STATUS_VERIFICATION_REQUIRED')
        if len(evidence_refs or [])<2:raise ValueError('TIKTOK_CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        if self.activation.get_provider_activation(TIKTOK_PROVIDER).get('state')=='READY_FOR_CANARY':self.activation.activate_provider_canary(TIKTOK_PROVIDER,actor_id,actor_role)
        out=self.activation.verify_provider_canary(TIKTOK_PROVIDER,evidence_refs,actor_id,actor_role,'TIKTOK_CANARY_VERIFIED');self.store.append_evidence('CANARY_VERIFICATION',status='VERIFIED',canary_id=canary_id,creator_open_id=e['creator_open_id'],publish_id=e['publish_id'],posting_mode=e['posting_mode'],receipt_id=e['receipt_id'],payload_hash=e['payload_hash'],asset_hash=e['asset_hash'],privacy_level=e['privacy_level']);return out
    def request_production(self,*,canary_id,production_creator_open_id,payload_hash,asset_hash,posting_mode,privacy_level,requested_by,requester_role,reason):
        v=self.store.latest('CANARY_VERIFICATION');cr=self.store.latest('CREATOR_VERIFICATION');cap=self.store.latest('CAPABILITY_VERIFICATION') or {};pv=self.store.latest('PRIVACY_VERIFICATION') or {}
        if not v or v.get('canary_id')!=canary_id:raise ValueError('TIKTOK_CANARY_VERIFICATION_REQUIRED')
        if not cr or cr.get('creator_open_id')!=production_creator_open_id:raise ValueError('TIKTOK_PRODUCTION_CREATOR_VERIFICATION_REQUIRED')
        mode=str(posting_mode).upper();privacy=self._need(privacy_level,'TIKTOK_PRIVACY_LEVEL_REQUIRED')
        if cap.get('posting_mode')!=mode:raise ValueError('TIKTOK_POSTING_MODE_NOT_APPROVED')
        if pv.get('privacy_level')!=privacy:raise ValueError('TIKTOK_PRIVACY_NOT_APPROVED')
        promo=self.activation.request_provider_production(TIKTOK_PROVIDER,requested_by,requester_role,[v['evidence_id'],v['receipt_id']]);self.store.append_evidence('PRODUCTION_REQUEST',status='REQUESTED',promotion_id=promo['promotion_id'],canary_id=canary_id,creator_open_id=production_creator_open_id,payload_hash=self._need(payload_hash,'TIKTOK_PAYLOAD_HASH_REQUIRED'),asset_hash=self._need(asset_hash,'TIKTOK_ASSET_HASH_REQUIRED'),posting_mode=mode,privacy_level=privacy,public_post_capability=cap.get('public_post_capability','RESTRICTED'),client_audit_state=cap.get('client_audit_state','UNKNOWN'),requested_by=requested_by,reason=reason);return promo
    def approve_production(self,promotion_id,approved_by,approver_role,reason,requester_id):
        req=self.store.latest('PRODUCTION_REQUEST')
        if not req:raise ValueError('TIKTOK_PRODUCTION_REQUEST_REQUIRED')
        app=self.activation.approve_provider_production(promotion_id,TIKTOK_PROVIDER,approved_by,approver_role,reason,requester_id);self.store.append_evidence('PRODUCTION_APPROVAL',status='APPROVED',promotion_approval_id=app['promotion_approval_id'],creator_open_id=req['creator_open_id'],payload_hash=req['payload_hash'],asset_hash=req['asset_hash'],posting_mode=req['posting_mode'],privacy_level=req['privacy_level'],public_post_capability=req['public_post_capability'],client_audit_state=req['client_audit_state'],approved_by=approved_by);return app
    def validate_production_binding(self,*,creator_open_id,payload_hash,asset_hash,posting_mode,privacy_level):
        a=self.store.latest('PRODUCTION_APPROVAL')
        if not a:raise ValueError('TIKTOK_PRODUCTION_APPROVAL_REQUIRED')
        if creator_open_id!=a['creator_open_id']:raise ValueError('TIKTOK_CREATOR_IDENTITY_DRIFT')
        if payload_hash!=a['payload_hash']:raise ValueError('TIKTOK_PAYLOAD_DRIFT')
        if asset_hash!=a['asset_hash']:raise ValueError('TIKTOK_VIDEO_ASSET_DRIFT')
        if posting_mode!=a['posting_mode']:raise ValueError('TIKTOK_POSTING_MODE_DRIFT')
        if privacy_level!=a['privacy_level']:raise ValueError('TIKTOK_PRIVACY_DRIFT')
        return {'valid':True,'approval_evidence_id':a['evidence_id']}
    def activate_production(self,approval_id,actor_id,actor_role):return self.activation.activate_provider_production(TIKTOK_PROVIDER,approval_id,actor_id,actor_role)
    def public_visibility_authorized(self):
        a=self.store.latest('PRODUCTION_APPROVAL') or {};return bool(a.get('posting_mode')=='DIRECT_POST' and a.get('public_post_capability')=='AVAILABLE' and a.get('privacy_level')=='PUBLIC_TO_EVERYONE' and a.get('client_audit_state')=='AUDITED')
    def preflight_posting(self,c):
        x=dict(c or {});extra=all(bool(x.get(k)) for k in ('creator_binding_valid','asset_binding_valid','payload_binding_valid','posting_mode_binding_valid','privacy_binding_valid')) and not bool(x.get('unresolved_posting'));p=self.activation.preflight(TIKTOK_PROVIDER,x);p['tiktok_posting_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def preflight_visibility(self,c):
        x=dict(c or {});extra=all(bool(x.get(k)) for k in ('creator_binding_valid','asset_binding_valid','payload_binding_valid','posting_mode_binding_valid','privacy_binding_valid','publish_id_valid','status_verified')) and (not bool(x.get('public_visibility_requested')) or bool(x.get('public_capability_valid')));p=self.activation.preflight(TIKTOK_PROVIDER,x);p['tiktok_visibility_checks_pass']=extra;p['eligible']=bool(p['eligible'] and extra);p['result']='PASS' if p['eligible'] else 'BLOCKED';return p
    def record_confirmed_post(self,*,creator_open_id,asset_hash,payload_hash,posting_mode,privacy_level,publisher_approval_id,publish_id,receipt_id):return self.store.append_evidence('CONFIRMED_POST',status='CONFIRMED_PUBLISHED',creator_open_id=creator_open_id,asset_hash=asset_hash,payload_hash=payload_hash,posting_mode=posting_mode,privacy_level=privacy_level,publisher_approval_id=publisher_approval_id,publish_id=publish_id,receipt_id=receipt_id)
    def duplicate_post_guard(self,**k):
        d=self.store.latest('CONFIRMED_POST') or {};fields=('creator_open_id','asset_hash','payload_hash','posting_mode','privacy_level','publisher_approval_id');blocked=all(d.get(f)==k.get(f) for f in fields) and d.get('status')=='CONFIRMED_PUBLISHED';return {'blocked':blocked,'reason':'DUPLICATE_TIKTOK_POST' if blocked else ''}
    def reconcile(self,execution_id,actor_id,actor_role,state,evidence):
        s=str(state or '').upper()
        if s not in TIKTOK_RECONCILIATION_STATES:raise ValueError('TIKTOK_RECONCILIATION_STATE_INVALID')
        self.store.append_evidence('RECONCILIATION',status=s,execution_id=execution_id,actor_id=actor_id,actor_role=actor_role,safe_evidence=evidence or {});return {'execution_id':execution_id,'state':s}
    def retry_eligibility(self,c):return evaluate_retry_eligibility(c)
    @staticmethod
    def rate_quota_policy(state):return {'state':str(state or '').upper(),'immediate_retry_allowed':False,'fresh_authority_required':True}
    def verify_source_url(self,mode,ownership_verified):
        if str(mode or '').upper()=='PULL_FROM_URL' and not bool(ownership_verified):raise ValueError('TIKTOK_URL_OWNERSHIP_UNVERIFIED')
        return {'valid':True,'source_mode':str(mode or '').upper() or 'FILE_UPLOAD'}
    def suspend(self,a,r,reason):return self.activation.suspend_provider(TIKTOK_PROVIDER,a,r,reason)
    def read_model(self):
        t=self._target();e=self.store.latest('CANARY_EXECUTION') or {};cap=self.store.latest('CAPABILITY_VERIFICATION') or {};return {'version':TIKTOK_PRODUCTION_ACTIVATION_VERSION,'provider':self.activation.get_provider_activation(TIKTOK_PROVIDER),'approved_canary_creator_open_id':t.get('creator_open_id',''),'last_canary_publish_id':e.get('publish_id',''),'posting_mode':e.get('posting_mode',''),'processing_state':e.get('processing_state',''),'privacy_level':e.get('privacy_level',''),'upload_capability':cap.get('upload_capability','NOT_VERIFIED'),'direct_post_capability':cap.get('direct_post_capability','NOT_VERIFIED'),'public_post_capability':cap.get('public_post_capability','NOT_VERIFIED'),'client_audit_state':cap.get('client_audit_state','UNKNOWN'),'real_transport_available':bool(getattr(self.adapter,'real_transport_available',False)),'real_production_automatically_enabled':False}
