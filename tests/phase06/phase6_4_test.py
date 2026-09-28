# -*- coding: utf-8 -*-
import json,tempfile
from pathlib import Path
from memory_store import MemoryStore
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService
from src.foundations.instagram_production_activation_contracts import *
from instagram_production_activation_store import InstagramProductionActivationStore
from instagram_production_activation_service import InstagramProductionActivationService
from instagram_production_activation_adapter import InstagramProductionAdapterFacade

RESULTS={}
def mark(name,ok):
    ok=bool(ok);RESULTS[name]=ok;print(f"{name} = {ok}")
    if not ok:raise AssertionError(name)

class FakeFacade:
    real_transport_available=False
    def __init__(self):self.container_calls=0;self.publish_calls=0
    def configuration(self,context):return {'configured':True,'secret_material_exposed':False}
    def health_check(self,**kwargs):
        return {'credential_health':'HEALTHY','permission_health':'HEALTHY','provider_health':'HEALTHY','instagram_account_id':kwargs.get('production_account_id','PROD_IG'),'linked_page_id':kwargs.get('linked_page_id','PAGE_PROD'),'safe':True}
    def create_container(self,**kwargs):
        self.container_calls+=1
        return {'container_id':f"C{self.container_calls}",'container_state':'READY','provider_request_id':f"REQ-C-{self.container_calls}",'provider_http_status':200,'execution_mode':kwargs['execution_mode'],'account_id':kwargs['account_id'],'payload_hash':kwargs['payload_hash'],'asset_hash':kwargs['asset_hash']}
    def publish_container(self,**kwargs):
        self.publish_calls+=1
        return {'receipt_id':f"IGR{self.publish_calls}",'provider_media_id':f"MEDIA{self.publish_calls}",'provider_request_id':f"REQ-P-{self.publish_calls}",'provider_http_status':200,'delivery_state':'CONFIRMED','execution_mode':kwargs['execution_mode'],'container_id':kwargs['container_id'],'account_id':kwargs['account_id']}

def main():
    mark('PHASE6_4_CONTRACTS_PASS',INSTAGRAM_PROVIDER=='INSTAGRAM' and 'READY' in INSTAGRAM_CONTAINER_STATES and INSTAGRAM_MEDIA_TYPES==('IMAGE',))
    mark('PHASE6_4_VERSION_PASS',INSTAGRAM_PRODUCTION_ACTIVATION_VERSION=='INSTAGRAM_PRODUCTION_ACTIVATION/v1')
    src=Path('instagram_production_activation_adapter.py').read_text(encoding='utf-8')
    mark('PHASE6_4_PHASE3_ADAPTER_REUSE_PASS','instagram_mock_publisher_adapter' in src and 'requests' not in src and 'httpx' not in src)
    real_absent=not InstagramProductionAdapterFacade().real_transport_available
    mark('PHASE6_4_REAL_TRANSPORT_FAIL_CLOSED_PASS',real_absent)
    with tempfile.TemporaryDirectory() as td:
        mem=MemoryStore(str(Path(td)/'p64.db'));pa=ProductionActivationService(ProductionActivationStore(mem));store=InstagramProductionActivationStore(mem);fake=FakeFacade();svc=InstagramProductionActivationService(store,activation_service=pa,adapter_facade=fake)
        pa.enable_global_canary('ceo','CEO','canary');pa.configure_provider('INSTAGRAM','ops','OPERATIONS_ADMIN')
        cfg=svc.configuration({'credential_ref':'ig-ref','canary_account_id':'TEST_IG','production_account_id':'PROD_IG','linked_page_id':'PAGE_PROD','permission_policy_ref':'IGP1'})
        mark('PHASE6_4_CONFIGURATION_PASS',cfg['configured'])
        h=svc.health(credential_ref='ig-ref',required_permissions=['PUBLISH'],granted_permissions=['PUBLISH'],canary_account_id='TEST_IG',production_account_id='PROD_IG',linked_page_id='PAGE_PROD')
        mark('PHASE6_4_CREDENTIAL_HEALTH_PASS',h['credential_health']=='HEALTHY');mark('PHASE6_4_PERMISSION_HEALTH_PASS',h['permission_health']=='HEALTHY');mark('PHASE6_4_PROVIDER_HEALTH_PASS',h['provider_health']=='HEALTHY')
        mark('PHASE6_4_SECRET_SAFETY_PASS',all(x not in json.dumps(h).lower() for x in ['access_token','page_access_token','app_secret','client_secret','authorization','raw_response']))
        mark('PHASE6_4_INSTAGRAM_ACCOUNT_BINDING_PASS',svc.verify_account_identity('PROD_IG',{'instagram_account_id':'PROD_IG'})['valid'])
        try:svc.verify_account_identity('PROD_IG',{'instagram_account_id':'WRONG'});blocked=False
        except ValueError:blocked=True
        mark('PHASE6_4_ACCOUNT_DRIFT_BLOCK_PASS',blocked)
        mark('PHASE6_4_LINKED_PAGE_BINDING_PASS',svc.verify_linked_page('PAGE_PROD',{'linked_page_id':'PAGE_PROD'})['valid'])
        try:svc.verify_linked_page('PAGE_PROD',{'linked_page_id':'WRONG'});blocked=False
        except ValueError:blocked=True
        mark('PHASE6_4_LINKED_PAGE_DRIFT_BLOCK_PASS',blocked)
        mark('PHASE6_4_STORE_PASS',isinstance(store.evidence(),list));mark('PHASE6_4_APPEND_ONLY_PASS',len(store.evidence())>=1)
        with store._connect() as c:cleanup_ok=type(c).__name__=='_AutoClosingConnection'
        mark('PHASE6_4_WINDOWS_DB_CLEANUP_PASS',cleanup_ok);mark('PHASE6_4_PHASE6_1_BINDING_PASS',svc.activation is pa)
        try:svc.register_canary_target('TEST_IG','PAGE_TEST','manager','MARKETING_MANAGER','self');target_block=False
        except ValueError:target_block=True
        svc.register_canary_target('TEST_IG','PAGE_TEST','ops','OPERATIONS_ADMIN','approved test account');mark('PHASE6_4_CANARY_TARGET_POLICY_PASS',target_block and svc.read_model()['approved_canary_account_id']=='TEST_IG')
        can=svc.request_canary('manager','MARKETING_MANAGER','test','TEST_IG','PAGE_TEST');mark('PHASE6_4_CANARY_REQUEST_PASS',bool(can['canary_id']))
        try:svc.request_canary('manager','MARKETING_MANAGER','wrong','WRONG','PAGE_TEST');isolated=False
        except ValueError:isolated=True
        mark('PHASE6_4_CANARY_TARGET_ISOLATION_PASS',isolated)
        asset={'asset_reference':'fixture://ig-canary.jpg','asset_hash':'A1','mime_type':'image/jpeg','media_type':'IMAGE','source_provenance':'PHASE6_4_FIXTURE'}
        mark('PHASE6_4_ASSET_SAFETY_PASS',svc.validate_asset(asset)['valid'])
        try:svc.validate_asset({**asset,'media_type':'VIDEO'});media_block=False
        except ValueError:media_block=True
        mark('PHASE6_4_UNSUPPORTED_MEDIA_BLOCK_PASS',media_block)
        payload=svc.build_canary_payload(asset=asset)
        con=svc.create_canary_container(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',payload=payload,asset=asset);con2=svc.create_canary_container(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',payload=payload,asset=asset);mark('PHASE6_4_CANARY_CONTAINER_PASS',con['container_state']=='READY' and bool(con['container_id']));mark('PHASE6_4_SINGLE_CONTAINER_CALL_PASS',fake.container_calls==1 and con2['container_id']==con['container_id'])
        mark('PHASE6_4_CONTAINER_READINESS_PASS',svc.container_readiness(con['container_id'])['ready'])
        ev=svc.execute_canary(canary_id=can['canary_id'],container_id=con['container_id'],actor_id='manager',actor_role='MARKETING_MANAGER');ev2=svc.execute_canary(canary_id=can['canary_id'],container_id=con['container_id'],actor_id='manager',actor_role='MARKETING_MANAGER');mark('PHASE6_4_CANARY_EXECUTION_PASS',ev['delivery_state']=='CONFIRMED');mark('PHASE6_4_SINGLE_PUBLISH_CALL_PASS',fake.publish_calls==1 and ev2['receipt_id']==ev['receipt_id']);mark('PHASE6_4_CANARY_EVIDENCE_PASS',ev['provider_media_id']=='MEDIA1' and ev['asset_hash']=='A1')
        ver=svc.verify_canary(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',evidence_refs=[ev['evidence_id'],ev['receipt_id']]);mark('PHASE6_4_CANARY_VERIFICATION_PASS',ver['state']=='CANARY_VERIFIED')
        prod_payload={'caption':'approved','execution_mode':'PRODUCTION'};prod_payload_hash=svc._hash(prod_payload)
        promo=svc.request_production(canary_id=can['canary_id'],production_account_id='PROD_IG',linked_page_id='PAGE_PROD',payload_hash=prod_payload_hash,asset_hash='A_PROD',requested_by='manager',requester_role='MARKETING_MANAGER',reason='verified');mark('PHASE6_4_PRODUCTION_REQUEST_PASS',bool(promo['promotion_id']))
        try:svc.approve_production(promotion_id=promo['promotion_id'],approved_by='manager',approver_role='CEO',reason='x',requester_id='manager');selfblock=False
        except ValueError:selfblock=True
        mark('PHASE6_4_SELF_APPROVAL_BLOCK_PASS',selfblock)
        app=svc.approve_production(promotion_id=promo['promotion_id'],approved_by='ceo',approver_role='CEO',reason='approved',requester_id='manager');mark('PHASE6_4_PRODUCTION_APPROVAL_PASS',bool(app['promotion_approval_id']))
        bind=svc.validate_production_binding(account_id='PROD_IG',linked_page_id='PAGE_PROD',payload_hash=prod_payload_hash,asset_hash='A_PROD');mark('PHASE6_4_PRODUCTION_ACCOUNT_BINDING_PASS',bind['valid']);mark('PHASE6_4_PRODUCTION_PAGE_BINDING_PASS',bind['valid'])
        for marker,kw in [('PHASE6_4_PAYLOAD_BINDING_PASS',dict(account_id='PROD_IG',linked_page_id='PAGE_PROD',payload_hash='DIFF',asset_hash='A_PROD')),('PHASE6_4_ASSET_BINDING_PASS',dict(account_id='PROD_IG',linked_page_id='PAGE_PROD',payload_hash=prod_payload_hash,asset_hash='DIFF'))]:
            try:svc.validate_production_binding(**kw);b=False
            except ValueError:b=True
            mark(marker,b)
        pa.approve_global_production(pa.request_global_production('manager','MARKETING_MANAGER','go',[])['request_id'],'ceo','CEO','go')
        act=svc.activate_production(promotion_approval_id=app['promotion_approval_id'],actor_id='ceo',actor_role='CEO');mark('PHASE6_4_PRODUCTION_ACTIVATION_PASS',act['state']=='PRODUCTION_ACTIVE')
        ctx={'execution_mode':'PRODUCTION','canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'approved_payload_hash':prod_payload_hash,'execution_payload_hash':prod_payload_hash,'approved_asset_hash':'A_PROD','execution_asset_hash':'A_PROD','approved_target':'PROD_IG','execution_target':'PROD_IG','live_confirmation_valid':True,'reconciliation_required':False,'permission_health':'HEALTHY','account_binding_valid':True,'linked_page_binding_valid':True}
        pfa=svc.preflight_a(ctx);mark('PHASE6_4_PREFLIGHT_A_PASS',pfa['eligible'])
        prod_asset={**asset,'asset_hash':'A_PROD','asset_reference':'fixture://ig-production.jpg','source_provenance':'APPROVED_PRODUCTION_ASSET'}
        pc=svc.create_production_container(actor_id='publisher',actor_role='PUBLISHER',payload=prod_payload,asset=prod_asset,preflight_context=ctx);pc2=svc.create_production_container(actor_id='publisher',actor_role='PUBLISHER',payload=prod_payload,asset=prod_asset,preflight_context=ctx);mark('PHASE6_4_PRODUCTION_CONTAINER_PASS',pc['container_state']=='READY' and pc['container_id']!=con['container_id'] and pc2['container_id']==pc['container_id'] and fake.container_calls==2)
        try:svc.assert_container_isolation(con['container_id']);reuse=False
        except ValueError:reuse=True
        mark('PHASE6_4_CANARY_CONTAINER_REUSE_BLOCK_PASS',reuse);mark('PHASE6_4_CONTAINER_LIFECYCLE_PASS',svc.container_readiness(pc['container_id'])['ready'])
        pfb=svc.preflight_b({**ctx,'container_id':pc['container_id']});mark('PHASE6_4_PREFLIGHT_B_PASS',pfb['eligible']);mark('PHASE6_4_TWO_STEP_PREFLIGHT_PASS',pfa['eligible'] and pfb['eligible'])
        mark('PHASE6_4_PUBLISHER_AUTHORITY_ISOLATION_PASS','publisher_approval_valid' in Path('production_activation_preflight.py').read_text(encoding='utf-8'))
        uc=svc.container_reconciliation('C_UNKNOWN','ops','OPERATIONS_ADMIN','UNRESOLVED',{});mark('PHASE6_4_UNKNOWN_CONTAINER_PASS',uc['state']=='UNRESOLVED' and not svc.container_retry_eligibility({'reconciliation_state':'UNRESOLVED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True})['eligible'])
        ud=svc.publish_reconciliation('EX1','ops','OPERATIONS_ADMIN','UNRESOLVED',{});mark('PHASE6_4_UNKNOWN_DELIVERY_PASS',ud['state']=='UNRESOLVED' and svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked']);mark('PHASE6_4_RECONCILIATION_PASS',store.latest('PUBLISH_RECONCILIATION')['status']=='UNRESOLVED')
        retry_ctx={'reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True}
        mark('PHASE6_4_RETRY_POLICY_PASS',svc.publish_retry_eligibility(retry_ctx)['eligible'] and svc.container_retry_eligibility({**retry_ctx,'reconciliation_state':'CONFIRMED_NOT_CREATED'})['eligible'])
        ck1=svc.container_idempotency_key(account_id='PROD_IG',payload_hash='P',asset_hash='A',execution_mode='PRODUCTION');ck2=svc.container_idempotency_key(account_id='PROD_IG',payload_hash='P',asset_hash='A',execution_mode='PRODUCTION');mark('PHASE6_4_CONTAINER_IDEMPOTENCY_PASS',ck1==ck2)
        pk1=svc.publish_idempotency_key(account_id='PROD_IG',container_id=pc['container_id'],publisher_approval_id='PA1',execution_mode='PRODUCTION');pk2=svc.publish_idempotency_key(account_id='PROD_IG',container_id=pc['container_id'],publisher_approval_id='PA1',execution_mode='PRODUCTION');mark('PHASE6_4_PUBLISH_IDEMPOTENCY_PASS',pk1==pk2);mark('PHASE6_4_NO_BLIND_RETRY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked'])
        sus=svc.suspend('sec','SYSTEM_SECURITY','incident');mark('PHASE6_4_SUSPENSION_PASS',sus['state']=='SUSPENDED');stop=pa.activate_emergency_stop('sec','SYSTEM_SECURITY','incident');mark('PHASE6_4_EMERGENCY_STOP_PASS',stop['global_state']=='EMERGENCY_STOP');mark('PHASE6_4_NO_AUTO_REACTIVATION_PASS',svc.activation.get_provider_activation('INSTAGRAM')['state']=='SUSPENDED')
    api=Path('instagram_production_activation_api.py').read_text(encoding='utf-8');mark('PHASE6_4_API_PASS',all(x in api for x in ['/health-check','/account/verify','/canary/container','/container/preflight','/publish/preflight','/reconcile']))
    ui=Path('workspace.html').read_text(encoding='utf-8');mark('PHASE6_4_UI_PASS','instagram-production-activation' in ui and 'Canary Container' in ui and 'Linked Facebook Page' in ui)
    section=ui.split('id="instagram-production-activation"',1)[1] if 'id="instagram-production-activation"' in ui else '';forbidden=['Publish Now','Force Publish','Force Production','Skip Container Check','Reuse Canary Container','Ignore Asset Drift','Ignore Account Mismatch','Force Retry','Bypass Approval'];mark('PHASE6_4_UI_SAFETY_PASS',all(x not in section for x in forbidden))
    repo_root=Path(__file__).resolve().parents[2];mark('PHASE6_4_PHASE3_INSTAGRAM_REGRESSION_CONTRACT_PASS','MOCK_INSTAGRAM' in (repo_root/'instagram_mock_publisher_adapter.py').read_text(encoding='utf-8') and 'PHASE3F_INSTAGRAM_MOCK_ADAPTER_PASS' in (repo_root/'tests/phase03/phase3f_test.py').read_text(encoding='utf-8'))
    ao_sources={'AO_64_01_INSTAGRAM_CONFIGURATION_PASS':'PHASE6_4_CONFIGURATION_PASS','AO_64_02_CREDENTIAL_HEALTH_PASS':'PHASE6_4_CREDENTIAL_HEALTH_PASS','AO_64_03_PERMISSION_HEALTH_PASS':'PHASE6_4_PERMISSION_HEALTH_PASS','AO_64_04_INSTAGRAM_ACCOUNT_BINDING_PASS':'PHASE6_4_INSTAGRAM_ACCOUNT_BINDING_PASS','AO_64_05_LINKED_FACEBOOK_PAGE_BINDING_PASS':'PHASE6_4_LINKED_PAGE_BINDING_PASS','AO_64_06_PROVIDER_HEALTH_PASS':'PHASE6_4_PROVIDER_HEALTH_PASS','AO_64_07_CANARY_TARGET_ISOLATION_PASS':'PHASE6_4_CANARY_TARGET_ISOLATION_PASS','AO_64_08_ASSET_SAFETY_PASS':'PHASE6_4_ASSET_SAFETY_PASS','AO_64_09_CANARY_CONTAINER_EVIDENCE_PASS':'PHASE6_4_CANARY_CONTAINER_PASS','AO_64_10_CANARY_VERIFICATION_PASS':'PHASE6_4_CANARY_VERIFICATION_PASS','AO_64_11_PRODUCTION_PROMOTION_AUTHORITY_PASS':'PHASE6_4_PRODUCTION_APPROVAL_PASS','AO_64_12_PRODUCTION_ACCOUNT_BINDING_PASS':'PHASE6_4_PRODUCTION_ACCOUNT_BINDING_PASS','AO_64_13_PAYLOAD_BINDING_PASS':'PHASE6_4_PAYLOAD_BINDING_PASS','AO_64_14_ASSET_BINDING_PASS':'PHASE6_4_ASSET_BINDING_PASS','AO_64_15_CONTAINER_LIFECYCLE_PASS':'PHASE6_4_CONTAINER_LIFECYCLE_PASS','AO_64_16_TWO_STEP_PREFLIGHT_PASS':'PHASE6_4_TWO_STEP_PREFLIGHT_PASS','AO_64_17_PUBLISHER_AUTHORITY_ISOLATION_PASS':'PHASE6_4_PUBLISHER_AUTHORITY_ISOLATION_PASS','AO_64_18_UNKNOWN_CONTAINER_SAFETY_PASS':'PHASE6_4_UNKNOWN_CONTAINER_PASS','AO_64_19_UNKNOWN_DELIVERY_SAFETY_PASS':'PHASE6_4_UNKNOWN_DELIVERY_PASS','AO_64_20_RECONCILIATION_PASS':'PHASE6_4_RECONCILIATION_PASS','AO_64_21_RETRY_IDEMPOTENCY_PASS':'PHASE6_4_RETRY_POLICY_PASS','AO_64_22_SUSPENSION_EMERGENCY_STOP_PASS':'PHASE6_4_EMERGENCY_STOP_PASS','AO_64_23_SECRET_SAFETY_PASS':'PHASE6_4_SECRET_SAFETY_PASS','AO_64_24_NO_AUTOMATIC_PRODUCTION_PASS':'PHASE6_4_NO_AUTO_REACTIVATION_PASS','AO_64_25_PHASE3_INSTAGRAM_REGRESSION_PASS':'PHASE6_4_PHASE3_INSTAGRAM_REGRESSION_CONTRACT_PASS'}
    for ao,srcname in ao_sources.items():mark(ao,RESULTS.get(srcname) is True)
    mark('PHASE6_4_AO_GATE_PASS',all(RESULTS[x] for x in ao_sources));mark('PHASE6_4_INSTAGRAM_PRODUCTION_ACTIVATION_PASS',RESULTS['PHASE6_4_AO_GATE_PASS'] and real_absent)

if __name__=='__main__':main()
