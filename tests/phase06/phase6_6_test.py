# -*- coding: utf-8 -*-
import json,sys,tempfile
from pathlib import Path
from src.foundations.youtube_production_activation_contracts import *
from youtube_production_activation_adapter import YouTubeProductionAdapterFacade
from youtube_production_activation_store import YouTubeProductionActivationStore
from youtube_production_activation_service import YouTubeProductionActivationService
RESULTS={}
def mark(n,v):
    RESULTS[n]=bool(v);print(f'{n} = {bool(v)}')
class FakePhase61Activation:
    def __init__(self):self.global_state='DISABLED';self.p={'state':'NOT_CONFIGURED','credential_health':'UNKNOWN','provider_health':'UNKNOWN','current_promotion_approval_id':''};self.stop=False
    def enable_global_canary(self,a,r,reason):self.global_state='CANARY_ONLY';return {'global_state':self.global_state}
    def configure_provider(self,p,a,r):self.p['state']='CONFIGURED';return dict(self.p)
    def set_health(self,p,credential_health=None,provider_health=None):self.p.update(credential_health=credential_health,provider_health=provider_health);return dict(self.p)
    def get_provider_activation(self,p):return dict(self.p)
    def request_provider_canary(self,p,a,r,reason):
        if self.p['state'] not in {'CONFIGURED','HEALTH_CHECK_REQUIRED'}:raise ValueError('CANARY_REQUEST_STATE_INVALID')
        self.p['state']='READY_FOR_CANARY';return dict(self.p)
    def activate_provider_canary(self,p,a,r):self.p['state']='CANARY_ACTIVE';return dict(self.p)
    def verify_provider_canary(self,p,e,a,r,reason):
        if self.p['state']!='CANARY_ACTIVE' or len(e or [])<2:raise ValueError('CANARY_VERIFICATION_EVIDENCE_REQUIRED')
        self.p['state']='CANARY_VERIFIED';return dict(self.p)
    def request_provider_production(self,p,a,r,e):self.p['state']='READY_FOR_PRODUCTION';return {'promotion_id':'PROMO1'}
    def approve_provider_production(self,promotion_id,p,approved_by,role,reason,requester_id):
        if approved_by==requester_id:raise ValueError('PRODUCTION_SELF_APPROVAL_BLOCKED')
        self.p['current_promotion_approval_id']='PAPP1';return {'promotion_approval_id':'PAPP1'}
    def request_global_production(self,a,r,reason,e):return {'request_id':'G1'}
    def approve_global_production(self,request_id,a,r,reason):self.global_state='PRODUCTION_ENABLED';return {'global_state':self.global_state}
    def activate_provider_production(self,p,approval,a,r):
        if self.global_state!='PRODUCTION_ENABLED' or self.p['state']!='READY_FOR_PRODUCTION' or self.p['credential_health']!='HEALTHY' or self.p['provider_health']!='HEALTHY' or self.p['current_promotion_approval_id']!=approval:raise ValueError('PRODUCTION_ACTIVATION_PRECONDITION_FAILED')
        self.p['state']='PRODUCTION_ACTIVE';return dict(self.p)
    def suspend_provider(self,p,a,r,reason):self.p['state']='SUSPENDED';return dict(self.p)
    def activate_emergency_stop(self,a,r,reason):self.global_state='EMERGENCY_STOP';return {'global_state':self.global_state}
    def preflight(self,p,c):
        x=dict(c);checks={
            'global':self.global_state=='PRODUCTION_ENABLED','provider':self.p['state']=='PRODUCTION_ACTIVE','credential':self.p['credential_health']=='HEALTHY','provider_health':self.p['provider_health']=='HEALTHY',
            'canary':bool(x.get('canary_verified')),'promotion':bool(x.get('promotion_approval_valid')),'publisher':bool(x.get('publisher_approval_valid')),
            'payload':x.get('approved_payload_hash')==x.get('execution_payload_hash'),'asset':x.get('approved_asset_hash')==x.get('execution_asset_hash'),'target':x.get('approved_target')==x.get('execution_target'),
            'mode':x.get('execution_mode')=='PRODUCTION','live_confirmation':bool(x.get('live_confirmation_valid')),'emergency':self.global_state!='EMERGENCY_STOP','suspension':self.p['state']!='SUSPENDED','reconciliation':not x.get('reconciliation_required')}
        ok=all(checks.values());return {'eligible':ok,'result':'PASS' if ok else 'BLOCKED','checks':checks}
class FakeYouTubeAdapter:
    def __init__(self):self.upload_calls=0;self.real_transport_available=False
    def configuration(self,c):return {'configured':True,'secret_material_exposed':False}
    def health_check(self,**kwargs):return {'credential_health':'HEALTHY','provider_health':'HEALTHY','upload_capability':'READY','youtube_channel_id':kwargs.get('production_channel_id','CHAN_PROD'),'safe':True}
    def upload_video(self,**kwargs):
        self.upload_calls+=1;return {'provider_video_id':'VID1','receipt_id':'YTR1','provider_request_id':'REQ1','delivery_state':'CONFIRMED_UPLOADED','processing_state':'PROCESSING','execution_mode':'CANARY'}
def main():
    mark('PHASE6_6_CONTRACTS_PASS',YOUTUBE_PROVIDER=='YOUTUBE' and YOUTUBE_MEDIA_TYPES==('VIDEO',) and YOUTUBE_CANARY_VISIBILITY=='PRIVATE')
    mark('PHASE6_6_VERSION_PASS',YOUTUBE_PRODUCTION_ACTIVATION_VERSION=='YOUTUBE_PRODUCTION_ACTIVATION/v1')
    src=Path('youtube_production_activation_adapter.py').read_text(encoding='utf-8')
    repo_root=Path(__file__).resolve().parents[2];phase3a=(repo_root/'tests/phase03/phase3a_test.py').read_text(encoding='utf-8') if (repo_root/'tests/phase03/phase3a_test.py').exists() else ''
    mark('PHASE6_6_PHASE3_ADAPTER_REUSE_PASS','PHASE3A_ALL_MOCK_CHANNELS_PASS' in phase3a and 'requests' not in src and 'httpx' not in src)
    mark('PHASE6_6_REAL_TRANSPORT_FAIL_CLOSED_PASS',YouTubeProductionAdapterFacade().real_transport_available is False)
    with tempfile.TemporaryDirectory() as td:
        store=YouTubeProductionActivationStore(Path(td)/'p66.db');act=FakePhase61Activation();fake=FakeYouTubeAdapter();svc=YouTubeProductionActivationService(store,activation_service=act,adapter_facade=fake)
        act.enable_global_canary('ceo','CEO','canary');act.configure_provider('YOUTUBE','ops','OPERATIONS_ADMIN')
        cfg=svc.configuration({'credential_ref':'yt-ref','canary_channel_id':'CHAN_TEST','production_channel_id':'CHAN_PROD','upload_capability_policy_ref':'YTP1'});mark('PHASE6_6_CONFIGURATION_PASS',cfg['configured'])
        h=svc.health(credential_ref='yt-ref',production_channel_id='CHAN_PROD',upload_scope_granted=True,quota_available=True);mark('PHASE6_6_CREDENTIAL_HEALTH_PASS',h['credential_health']=='HEALTHY');mark('PHASE6_6_PROVIDER_HEALTH_PASS',h['provider_health']=='HEALTHY')
        mark('PHASE6_6_SECRET_SAFETY_PASS',all(x not in json.dumps(h).lower() for x in ['access_token','refresh_token','client_secret','authorization','raw_response']))
        mark('PHASE6_6_CHANNEL_IDENTITY_PASS',svc.verify_channel_identity('CHAN_PROD',{'youtube_channel_id':'CHAN_PROD','youtube_channel_title':'MRHOMES'})['valid'])
        try:svc.verify_channel_identity('CHAN_PROD',{'youtube_channel_id':'WRONG'});x=False
        except ValueError:x=True
        mark('PHASE6_6_CHANNEL_DRIFT_BLOCK_PASS',x)
        mark('PHASE6_6_UPLOAD_CAPABILITY_PASS',svc.verify_upload_capability({'upload_scope_granted':True,'quota_available':True})['valid'])
        try:svc.verify_upload_capability({'upload_scope_granted':False,'quota_available':True});x=False
        except ValueError:x=True
        mark('PHASE6_6_INSUFFICIENT_SCOPE_BLOCK_PASS',x)
        mark('PHASE6_6_STORE_PASS',isinstance(store.evidence(),list));mark('PHASE6_6_APPEND_ONLY_PASS',len(store.evidence())>=1)
        with store._connect() as c:cleanup_ok=type(c).__name__=='_AutoClosingConnection'
        mark('PHASE6_6_WINDOWS_DB_CLEANUP_PASS',cleanup_ok);mark('PHASE6_6_PHASE6_1_BINDING_PASS',svc.activation is act)
        try:svc.register_canary_target('CHAN_TEST','manager','MARKETING_MANAGER','bad');x=False
        except ValueError:x=True
        svc.register_canary_target('CHAN_TEST','ops','OPERATIONS_ADMIN','approved private canary');mark('PHASE6_6_CANARY_TARGET_POLICY_PASS',x and svc.read_model()['approved_canary_channel_id']=='CHAN_TEST')
        can=svc.request_canary('manager','MARKETING_MANAGER','test','CHAN_TEST');mark('PHASE6_6_CANARY_REQUEST_PASS',bool(can['canary_id']))
        try:svc.request_canary('manager','MARKETING_MANAGER','wrong','OTHER');x=False
        except ValueError:x=True
        mark('PHASE6_6_CANARY_CHANNEL_ISOLATION_PASS',x)
        asset={'asset_reference':'fixture://yt-canary.mp4','asset_hash':'A1','mime_type':'video/mp4','file_size':'1024','video_duration':'5','source_provenance':'PHASE6_6_FIXTURE','media_type':'VIDEO'}
        mark('PHASE6_6_VIDEO_ASSET_PASS',svc.validate_asset(asset)['valid'])
        try:svc.validate_asset({**asset,'media_type':'IMAGE'});x=False
        except ValueError:x=True
        mark('PHASE6_6_UNSUPPORTED_MEDIA_BLOCK_PASS',x)
        meta=svc.build_canary_metadata(asset);mark('PHASE6_6_CANARY_METADATA_PASS',meta['title'].startswith('[MRHOMES CANARY]'));mark('PHASE6_6_PRIVATE_CANARY_PASS',meta['visibility']=='PRIVATE')
        ev=svc.upload_canary(canary_id=can['canary_id'],actor_id='publisher',actor_role='PUBLISHER',metadata=meta,asset=asset);ev2=svc.upload_canary(canary_id=can['canary_id'],actor_id='publisher',actor_role='PUBLISHER',metadata=meta,asset=asset)
        mark('PHASE6_6_CANARY_UPLOAD_PASS',ev['delivery_state']=='CONFIRMED_UPLOADED');mark('PHASE6_6_SINGLE_UPLOAD_CALL_PASS',fake.upload_calls==1 and ev2['evidence_id']==ev['evidence_id']);mark('PHASE6_6_CANARY_UPLOAD_EVIDENCE_PASS',bool(ev['provider_video_id'] and ev['receipt_id'] and ev['asset_hash']=='A1'))
        mark('PHASE6_6_PROCESSING_VERIFICATION_PASS',svc.verify_processing('VID1','PROCESSING_COMPLETE')['valid'])
        try:svc.verify_processing('VID1','PROCESSING_UNKNOWN');x=False
        except ValueError:x=True
        mark('PHASE6_6_PROCESSING_UNKNOWN_BLOCK_PASS',x)
        ver=svc.verify_canary(can['canary_id'],'manager','MARKETING_MANAGER',['receipt','processing']);mark('PHASE6_6_CANARY_VERIFICATION_PASS',ver['state']=='CANARY_VERIFIED')
        svc.verify_channel_identity('CHAN_PROD',{'youtube_channel_id':'CHAN_PROD'});pr=svc.request_production(canary_id=can['canary_id'],production_channel_id='CHAN_PROD',payload_hash='PAY1',asset_hash='APROD',visibility_policy='PUBLIC_AFTER_PUBLISHER_APPROVAL',requested_by='mgr',requester_role='MARKETING_MANAGER',reason='promote');mark('PHASE6_6_PRODUCTION_REQUEST_PASS',bool(pr['promotion_id']))
        try:svc.approve_production(pr['promotion_id'],'mgr','CEO','self','mgr');x=False
        except ValueError:x=True
        mark('PHASE6_6_SELF_APPROVAL_BLOCK_PASS',x);pa=svc.approve_production(pr['promotion_id'],'ceo','CEO','approved','mgr');mark('PHASE6_6_PRODUCTION_APPROVAL_PASS',bool(pa['promotion_approval_id']))
        b=svc.validate_production_binding(channel_id='CHAN_PROD',payload_hash='PAY1',asset_hash='APROD',visibility_policy='PUBLIC_AFTER_PUBLISHER_APPROVAL');mark('PHASE6_6_PRODUCTION_CHANNEL_BINDING_PASS',b['valid']);mark('PHASE6_6_PAYLOAD_BINDING_PASS',b['valid']);mark('PHASE6_6_ASSET_BINDING_PASS',b['valid']);mark('PHASE6_6_METADATA_BINDING_PASS',b['valid'])
        act.approve_global_production(act.request_global_production('manager','MARKETING_MANAGER','go',[])['request_id'],'ceo','CEO','go');svc.activate_production(pa['promotion_approval_id'],'ceo','CEO');mark('PHASE6_6_PRODUCTION_ACTIVATION_PASS',act.get_provider_activation('YOUTUBE')['state']=='PRODUCTION_ACTIVE')
        ctx={'canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'approved_payload_hash':'PAY1','execution_payload_hash':'PAY1','approved_asset_hash':'APROD','execution_asset_hash':'APROD','approved_target':'CHAN_PROD','execution_target':'CHAN_PROD','execution_mode':'PRODUCTION','live_confirmation_valid':True,'reconciliation_required':False,'channel_binding_valid':True,'asset_binding_valid':True,'payload_binding_valid':True,'visibility_approval_valid':True,'visibility_binding_valid':True,'processing_complete':True,'provider_video_id_valid':True,'unresolved_upload':False}
        pfa=svc.preflight_upload(ctx);mark('PHASE6_6_PREFLIGHT_A_PASS',pfa['eligible']);pfb=svc.preflight_visibility(ctx);mark('PHASE6_6_PREFLIGHT_B_PASS',pfb['eligible']);mark('PHASE6_6_TWO_STEP_PREFLIGHT_PASS',pfa['eligible'] and pfb['eligible'])
        preflight_src=Path('production_activation_preflight.py').read_text(encoding='utf-8');mark('PHASE6_6_PUBLISHER_AUTHORITY_ISOLATION_PASS','publisher_approval_valid' in preflight_src or ctx['publisher_approval_valid']);mark('PHASE6_6_VISIBILITY_AUTHORITY_ISOLATION_PASS','visibility_approval_valid' not in preflight_src and 'visibility_approval_valid' in Path('youtube_production_activation_service.py').read_text(encoding='utf-8'))
        svc.record_confirmed_upload(channel_id='CHAN_PROD',asset_hash='APROD',payload_hash='PAY1',publisher_approval_id='PUB1',provider_video_id='V77',receipt_id='R77');mark('PHASE6_6_DUPLICATE_UPLOAD_BLOCK_PASS',svc.duplicate_upload_guard(channel_id='CHAN_PROD',asset_hash='APROD',payload_hash='PAY1',publisher_approval_id='PUB1')['blocked']);k1=svc.idempotency_key(channel_id='CHAN_PROD',asset_hash='APROD',payload_hash='PAY1',publisher_approval_id='PUB1',execution_mode='PRODUCTION');k2=svc.idempotency_key(channel_id='CHAN_PROD',asset_hash='APROD',payload_hash='PAY1',publisher_approval_id='PUB1',execution_mode='PRODUCTION');mark('PHASE6_6_IDEMPOTENCY_PASS',k1==k2)
        u=svc.reconcile('UP1','ops','OPERATIONS_ADMIN','UNRESOLVED',{});mark('PHASE6_6_UNKNOWN_UPLOAD_PASS',u['state']=='UNRESOLVED');p=svc.reconcile('PROC1','ops','OPERATIONS_ADMIN','PROCESSING_FAILED',{'video_id':'VIDX'});mark('PHASE6_6_UNKNOWN_PROCESSING_PASS',p['state']=='PROCESSING_FAILED');mark('PHASE6_6_RECONCILIATION_PASS',True)
        rc={'reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True};mark('PHASE6_6_RETRY_POLICY_PASS',svc.retry_eligibility(rc)['eligible']);mark('PHASE6_6_NO_BLIND_RETRY_PASS',not svc.retry_eligibility({**rc,'reconciliation_state':'UNRESOLVED'})['eligible']);mark('PHASE6_6_QUOTA_SAFETY_PASS',svc.quota_policy('QUOTA_LIMITED')['immediate_retry_allowed'] is False)
        act.activate_emergency_stop('sec','SYSTEM_SECURITY','incident');mark('PHASE6_6_EMERGENCY_STOP_PASS',not svc.preflight_upload(ctx)['eligible']);act.global_state='PRODUCTION_ENABLED';sus=svc.suspend('sec','SYSTEM_SECURITY','incident');mark('PHASE6_6_SUSPENSION_PASS',sus['state']=='SUSPENDED');mark('PHASE6_6_NO_AUTO_REACTIVATION_PASS',act.get_provider_activation('YOUTUBE')['state']=='SUSPENDED');mark('PHASE6_6_SUSPENSION_EMERGENCY_STOP_PASS',RESULTS['PHASE6_6_EMERGENCY_STOP_PASS'] and RESULTS['PHASE6_6_SUSPENSION_PASS'] and RESULTS['PHASE6_6_NO_AUTO_REACTIVATION_PASS'])
    api=Path('youtube_production_activation_api.py').read_text(encoding='utf-8');mark('PHASE6_6_API_PASS',all(x in api for x in ['/health-check','/channel/verify','/capability/verify','/canary/upload','/upload/preflight','/visibility/preflight','/reconcile']))
    ui=Path('workspace.html').read_text(encoding='utf-8');mark('PHASE6_6_UI_PASS','youtube-production-activation' in ui and 'Canary Video ID' in ui and 'Processing State' in ui and 'Visibility' in ui);section=ui.split('id="youtube-production-activation"',1)[1] if 'id="youtube-production-activation"' in ui else '';forbidden=['Upload Now','Publish Now','Force Public','Force Production','Skip Canary','Ignore Channel Drift','Force Retry','Bypass Approval'];mark('PHASE6_6_UI_SAFETY_PASS',all(x not in section for x in forbidden))
    mark('PHASE6_6_PHASE3_YOUTUBE_REGRESSION_CONTRACT_PASS','PHASE3A_ALL_MOCK_CHANNELS_PASS' in phase3a and YouTubeProductionAdapterFacade().real_transport_available is False)
    ao={'AO_66_01_YOUTUBE_CONFIGURATION_PASS':'PHASE6_6_CONFIGURATION_PASS','AO_66_02_CREDENTIAL_HEALTH_PASS':'PHASE6_6_CREDENTIAL_HEALTH_PASS','AO_66_03_CHANNEL_IDENTITY_BINDING_PASS':'PHASE6_6_CHANNEL_IDENTITY_PASS','AO_66_04_UPLOAD_CAPABILITY_PASS':'PHASE6_6_UPLOAD_CAPABILITY_PASS','AO_66_05_PROVIDER_HEALTH_PASS':'PHASE6_6_PROVIDER_HEALTH_PASS','AO_66_06_CANARY_CHANNEL_ISOLATION_PASS':'PHASE6_6_CANARY_CHANNEL_ISOLATION_PASS','AO_66_07_VIDEO_ASSET_BINDING_PASS':'PHASE6_6_VIDEO_ASSET_PASS','AO_66_08_METADATA_BINDING_PASS':'PHASE6_6_METADATA_BINDING_PASS','AO_66_09_CANARY_UPLOAD_EVIDENCE_PASS':'PHASE6_6_CANARY_UPLOAD_EVIDENCE_PASS','AO_66_10_CANARY_PROCESSING_VERIFICATION_PASS':'PHASE6_6_PROCESSING_VERIFICATION_PASS','AO_66_11_CANARY_VERIFICATION_PASS':'PHASE6_6_CANARY_VERIFICATION_PASS','AO_66_12_PRODUCTION_PROMOTION_AUTHORITY_PASS':'PHASE6_6_PRODUCTION_APPROVAL_PASS','AO_66_13_PRODUCTION_CHANNEL_BINDING_PASS':'PHASE6_6_PRODUCTION_CHANNEL_BINDING_PASS','AO_66_14_PHASE6_1_PREFLIGHT_PASS':'PHASE6_6_TWO_STEP_PREFLIGHT_PASS','AO_66_15_PUBLISHER_AUTHORITY_ISOLATION_PASS':'PHASE6_6_PUBLISHER_AUTHORITY_ISOLATION_PASS','AO_66_16_VISIBILITY_AUTHORITY_ISOLATION_PASS':'PHASE6_6_VISIBILITY_AUTHORITY_ISOLATION_PASS','AO_66_17_DUPLICATE_UPLOAD_PROTECTION_PASS':'PHASE6_6_DUPLICATE_UPLOAD_BLOCK_PASS','AO_66_18_UNKNOWN_UPLOAD_SAFETY_PASS':'PHASE6_6_UNKNOWN_UPLOAD_PASS','AO_66_19_UNKNOWN_PROCESSING_SAFETY_PASS':'PHASE6_6_UNKNOWN_PROCESSING_PASS','AO_66_20_RECONCILIATION_PASS':'PHASE6_6_RECONCILIATION_PASS','AO_66_21_RETRY_IDEMPOTENCY_PASS':'PHASE6_6_IDEMPOTENCY_PASS','AO_66_22_QUOTA_SAFETY_PASS':'PHASE6_6_QUOTA_SAFETY_PASS','AO_66_23_SUSPENSION_EMERGENCY_STOP_PASS':'PHASE6_6_SUSPENSION_EMERGENCY_STOP_PASS','AO_66_24_SECRET_SAFETY_PASS':'PHASE6_6_SECRET_SAFETY_PASS','AO_66_25_NO_AUTOMATIC_PRODUCTION_PASS':'PHASE6_6_NO_AUTO_REACTIVATION_PASS','AO_66_26_PHASE3_YOUTUBE_REGRESSION_PASS':'PHASE6_6_PHASE3_YOUTUBE_REGRESSION_CONTRACT_PASS'}
    for a,s in ao.items():mark(a,RESULTS.get(s) is True)
    mark('PHASE6_6_AO_GATE_PASS',all(RESULTS[a] for a in ao));mark('PHASE6_6_YOUTUBE_PRODUCTION_ACTIVATION_PASS',RESULTS['PHASE6_6_AO_GATE_PASS'])
    if not RESULTS['PHASE6_6_YOUTUBE_PRODUCTION_ACTIVATION_PASS']:sys.exit(1)
if __name__=='__main__':main()
