# -*- coding: utf-8 -*-
import json, tempfile
from pathlib import Path
from memory_store import MemoryStore
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService
from src.foundations.facebook_production_activation_contracts import FACEBOOK_PROVIDER,FACEBOOK_EXECUTION_MODES,FACEBOOK_PRODUCTION_ACTIVATION_VERSION
from facebook_production_activation_store import FacebookProductionActivationStore
from facebook_production_activation_service import FacebookProductionActivationService
from facebook_production_activation_adapter import FacebookProductionAdapterFacade

RESULTS={}
def mark(name, ok):
    ok=bool(ok); RESULTS[name]=ok; print(f"{name} = {ok}")
    if not ok: raise AssertionError(name)

class FakeFacade:
    real_transport_available=False
    def configuration(self, context): return {'configured':True,'secret_material_exposed':False}
    def health_check(self, **kwargs): return {'credential_health':'HEALTHY','permission_health':'HEALTHY','provider_health':'HEALTHY','page_id':kwargs.get('production_page_id','PROD456'),'safe':True}
    def execute_canary(self, **kwargs):
        return {'receipt_id':'FBR1','provider_post_id':'TEST123_9001','provider_request_id':'REQ-FB1','page_id':'TEST123','payload_hash':kwargs['payload_hash'],'asset_hash':kwargs.get('asset_hash',''),'provider_http_status':200,'execution_mode':'CANARY','delivery_state':'CONFIRMED'}

def main():
    mark('PHASE6_3_CONTRACTS_PASS', FACEBOOK_PROVIDER=='FACEBOOK' and 'CANARY' in FACEBOOK_EXECUTION_MODES)
    mark('PHASE6_3_VERSION_PASS', FACEBOOK_PRODUCTION_ACTIVATION_VERSION=='FACEBOOK_PRODUCTION_ACTIVATION/v1')
    src=Path('facebook_production_activation_adapter.py').read_text(encoding='utf-8')
    mark('PHASE6_3_PHASE3_ADAPTER_REUSE_PASS', 'facebook_mock_publisher_adapter' in src and 'requests' not in src and 'httpx' not in src)
    real_absent=not FacebookProductionAdapterFacade().real_transport_available
    mark('PHASE6_3_REAL_TRANSPORT_FAIL_CLOSED_PASS', real_absent)
    with tempfile.TemporaryDirectory() as td:
        mem=MemoryStore(str(Path(td)/'p63.db')); pa=ProductionActivationService(ProductionActivationStore(mem)); store=FacebookProductionActivationStore(mem)
        svc=FacebookProductionActivationService(store,activation_service=pa,adapter_facade=FakeFacade())
        pa.enable_global_canary('ceo','CEO','canary'); pa.configure_provider('FACEBOOK','ops','OPERATIONS_ADMIN')
        cfg=svc.configuration({'credential_ref':'fb-ref','canary_page_id':'TEST123','production_page_id':'PROD456','permission_policy_ref':'PP1'})
        mark('PHASE6_3_CONFIGURATION_PASS',cfg['configured'])
        h=svc.health(credential_ref='fb-ref',required_permissions=['PUBLISH'],granted_permissions=['PUBLISH'],canary_page_id='TEST123',production_page_id='PROD456')
        mark('PHASE6_3_CREDENTIAL_HEALTH_PASS',h['credential_health']=='HEALTHY'); mark('PHASE6_3_PERMISSION_HEALTH_PASS',h['permission_health']=='HEALTHY'); mark('PHASE6_3_PROVIDER_HEALTH_PASS',h['provider_health']=='HEALTHY')
        mark('PHASE6_3_SECRET_SAFETY_PASS',all(x not in json.dumps(h).lower() for x in ['access_token','page_access_token','app_secret','authorization']))
        mark('PHASE6_3_PAGE_IDENTITY_PASS',svc.verify_page_identity('PROD456',{'page_id':'PROD456'})['valid'])
        try: svc.verify_page_identity('PROD456',{'page_id':'WRONG'}); drift=False
        except ValueError: drift=True
        mark('PHASE6_3_PAGE_IDENTITY_DRIFT_BLOCK_PASS',drift)
        mark('PHASE6_3_STORE_PASS',isinstance(store.evidence(),list)); mark('PHASE6_3_APPEND_ONLY_PASS',len(store.evidence())>=1)
        with store._connect() as c: cleanup_ok=type(c).__name__=='_AutoClosingConnection'
        mark('PHASE6_3_WINDOWS_DB_CLEANUP_PASS',cleanup_ok); mark('PHASE6_3_PHASE6_1_BINDING_PASS',svc.activation is pa)
        try: svc.register_canary_target('TEST123','manager','MARKETING_MANAGER','self-approved'); target_block=False
        except ValueError: target_block=True
        svc.register_canary_target('TEST123','ops','OPERATIONS_ADMIN','approved test page'); mark('PHASE6_3_CANARY_TARGET_POLICY_PASS',target_block and svc.read_model()['approved_canary_page_id']=='TEST123')
        can=svc.request_canary('manager','MARKETING_MANAGER','test','TEST123'); mark('PHASE6_3_CANARY_REQUEST_PASS',bool(can['canary_id']))
        try: svc.request_canary('manager','MARKETING_MANAGER','wrong','WRONG'); isolated=False
        except ValueError: isolated=True
        mark('PHASE6_3_CANARY_TARGET_ISOLATION_PASS',isolated)
        payload=svc.build_canary_payload(); mark('PHASE6_3_CANARY_PAYLOAD_PASS',payload['execution_mode']=='CANARY' and 'CANARY' in payload['message'])
        ev=svc.execute_canary(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',payload=payload)
        mark('PHASE6_3_CANARY_EXECUTION_PASS',ev['delivery_state']=='CONFIRMED'); mark('PHASE6_3_SINGLE_NETWORK_CALL_PASS',ev['attempt_count']==1); mark('PHASE6_3_CANARY_EVIDENCE_PASS',bool(ev['provider_post_id']) and ev['page_id']=='TEST123')
        v=svc.verify_canary(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',evidence_refs=[ev['evidence_id'],ev['receipt_id']]); mark('PHASE6_3_CANARY_VERIFICATION_PASS',v['state']=='CANARY_VERIFIED')
        cl=svc.record_canary_cleanup(canary_id=can['canary_id'],state='FAILED',safe_error_code='DELETE_DENIED'); mark('PHASE6_3_CANARY_CLEANUP_EVIDENCE_PASS',cl['cleanup_state']=='FAILED'); mark('PHASE6_3_CANARY_EVIDENCE_IMMUTABILITY_PASS',store.latest('CANARY_EXECUTION')['provider_post_id']==ev['provider_post_id'])
        promo=svc.request_production(canary_id=can['canary_id'],production_page_id='PROD456',requested_by='manager',requester_role='MARKETING_MANAGER',reason='verified'); mark('PHASE6_3_PRODUCTION_REQUEST_PASS',bool(promo['promotion_id']))
        try: svc.approve_production(promotion_id=promo['promotion_id'],approved_by='manager',approver_role='CEO',reason='x',requester_id='manager'); selfblock=False
        except ValueError: selfblock=True
        mark('PHASE6_3_SELF_APPROVAL_BLOCK_PASS',selfblock)
        app=svc.approve_production(promotion_id=promo['promotion_id'],approved_by='ceo',approver_role='CEO',reason='approved',requester_id='manager'); mark('PHASE6_3_PRODUCTION_APPROVAL_PASS',bool(app['promotion_approval_id']))
        bind=svc.validate_production_binding(page_id='PROD456',payload_hash=ev['payload_hash'],asset_hash=ev['asset_hash']); mark('PHASE6_3_PRODUCTION_PAGE_BINDING_PASS',bind['valid'])
        for marker,kw in [('PHASE6_3_TARGET_DRIFT_BLOCK_PASS',dict(page_id='WRONG',payload_hash=ev['payload_hash'],asset_hash=ev['asset_hash'])),('PHASE6_3_PAYLOAD_BINDING_PASS',dict(page_id='PROD456',payload_hash='DIFF',asset_hash=ev['asset_hash'])),('PHASE6_3_ASSET_BINDING_PASS',dict(page_id='PROD456',payload_hash=ev['payload_hash'],asset_hash='DIFF'))]:
            try: svc.validate_production_binding(**kw); blocked=False
            except ValueError: blocked=True
            mark(marker,blocked)
        pa.approve_global_production(pa.request_global_production('manager','MARKETING_MANAGER','go',[])['request_id'],'ceo','CEO','go')
        act=svc.activate_production(promotion_approval_id=app['promotion_approval_id'],actor_id='ceo',actor_role='CEO'); mark('PHASE6_3_PRODUCTION_ACTIVATION_PASS',act['state']=='PRODUCTION_ACTIVE')
        context={'execution_mode':'PRODUCTION','canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'payload_binding_valid':True,'asset_binding_valid':True,'target_binding_valid':True,'live_confirmation_valid':True,'idempotency_valid':True,'reconciliation_clear':True}
        mark('PHASE6_3_PHASE6_1_PREFLIGHT_PASS',svc.preflight(context)['eligible']); mark('PHASE6_3_PUBLISHER_AUTHORITY_ISOLATION_PASS','publisher_approval_valid' in Path('production_activation_preflight.py').read_text(encoding='utf-8'))
        mark('PHASE6_3_UNKNOWN_DELIVERY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked']); rec=svc.reconcile('EX1','ops','OPERATIONS_ADMIN','UNRESOLVED',{}); mark('PHASE6_3_RECONCILIATION_PASS',rec['state']=='UNRESOLVED')
        retry={'delivery_state':'FAILED','reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True}; mark('PHASE6_3_RETRY_POLICY_PASS',svc.retry_eligibility(retry)['eligible'])
        k1=svc.idempotency_key(page_id='PROD456',payload_hash='H',asset_hash='A',publisher_approval_id='PA1',execution_mode='PRODUCTION'); k2=svc.idempotency_key(page_id='PROD456',payload_hash='H',asset_hash='A',publisher_approval_id='PA1',execution_mode='PRODUCTION'); mark('PHASE6_3_IDEMPOTENCY_PASS',k1==k2); mark('PHASE6_3_NO_BLIND_RETRY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked'])
        sus=svc.suspend('sec','SYSTEM_SECURITY','auth'); mark('PHASE6_3_SUSPENSION_PASS',sus['state']=='SUSPENDED'); stop=pa.activate_emergency_stop('sec','SYSTEM_SECURITY','incident'); mark('PHASE6_3_EMERGENCY_STOP_PASS',stop['global_state']=='EMERGENCY_STOP'); mark('PHASE6_3_NO_AUTO_REACTIVATION_PASS',svc.activation.get_provider_activation('FACEBOOK')['state']=='SUSPENDED')
    api=Path('facebook_production_activation_api.py').read_text(encoding='utf-8'); mark('PHASE6_3_API_PASS',all(x in api for x in ['/health-check','/page/verify','/canary/target/approve','/canary/execute','/production/approve','/reconcile']))
    ui=Path('workspace.html').read_text(encoding='utf-8'); mark('PHASE6_3_UI_PASS','facebook-production-activation' in ui and 'Permission Health' in ui and 'Production Page' in ui)
    section=ui.split('id="facebook-production-activation"',1)[1] if 'id="facebook-production-activation"' in ui else ''; forbidden=['Publish Now','Force Live','Force Production','Skip Canary','Ignore Permission','Ignore Page Mismatch','Force Retry','Bypass Approval']; mark('PHASE6_3_UI_SAFETY_PASS',all(x not in section for x in forbidden))
    repo_root=Path(__file__).resolve().parents[2];mark('PHASE6_3_PHASE3_FACEBOOK_REGRESSION_CONTRACT_PASS','MOCK_FACEBOOK' in (repo_root/'facebook_mock_publisher_adapter.py').read_text(encoding='utf-8') and 'PHASE3E_FACEBOOK_MOCK_ADAPTER_PASS' in (repo_root/'tests/phase03/phase3e_test.py').read_text(encoding='utf-8'))
    ao_sources={'AO_63_01_FACEBOOK_CONFIGURATION_PASS':'PHASE6_3_CONFIGURATION_PASS','AO_63_02_CREDENTIAL_HEALTH_PASS':'PHASE6_3_CREDENTIAL_HEALTH_PASS','AO_63_03_PERMISSION_HEALTH_PASS':'PHASE6_3_PERMISSION_HEALTH_PASS','AO_63_04_PAGE_IDENTITY_BINDING_PASS':'PHASE6_3_PAGE_IDENTITY_PASS','AO_63_05_PROVIDER_HEALTH_PASS':'PHASE6_3_PROVIDER_HEALTH_PASS','AO_63_06_CANARY_TARGET_ISOLATION_PASS':'PHASE6_3_CANARY_TARGET_ISOLATION_PASS','AO_63_07_CANARY_EVIDENCE_PASS':'PHASE6_3_CANARY_EVIDENCE_PASS','AO_63_08_CANARY_VERIFICATION_PASS':'PHASE6_3_CANARY_VERIFICATION_PASS','AO_63_09_PRODUCTION_PROMOTION_AUTHORITY_PASS':'PHASE6_3_PRODUCTION_APPROVAL_PASS','AO_63_10_PRODUCTION_PAGE_BINDING_PASS':'PHASE6_3_PRODUCTION_PAGE_BINDING_PASS','AO_63_11_PAYLOAD_BINDING_PASS':'PHASE6_3_PAYLOAD_BINDING_PASS','AO_63_12_ASSET_BINDING_PASS':'PHASE6_3_ASSET_BINDING_PASS','AO_63_13_PHASE6_1_PREFLIGHT_PASS':'PHASE6_3_PHASE6_1_PREFLIGHT_PASS','AO_63_14_PUBLISHER_AUTHORITY_ISOLATION_PASS':'PHASE6_3_PUBLISHER_AUTHORITY_ISOLATION_PASS','AO_63_15_UNKNOWN_DELIVERY_PASS':'PHASE6_3_UNKNOWN_DELIVERY_PASS','AO_63_16_RECONCILIATION_PASS':'PHASE6_3_RECONCILIATION_PASS','AO_63_17_RETRY_IDEMPOTENCY_PASS':'PHASE6_3_IDEMPOTENCY_PASS','AO_63_18_SUSPENSION_EMERGENCY_STOP_PASS':'PHASE6_3_EMERGENCY_STOP_PASS','AO_63_19_SECRET_SAFETY_PASS':'PHASE6_3_SECRET_SAFETY_PASS','AO_63_20_NO_AUTOMATIC_PRODUCTION_PASS':'PHASE6_3_NO_AUTO_REACTIVATION_PASS','AO_63_21_PHASE3_FACEBOOK_REGRESSION_PASS':'PHASE6_3_PHASE3_FACEBOOK_REGRESSION_CONTRACT_PASS'}
    for ao,srcname in ao_sources.items(): mark(ao,RESULTS.get(srcname) is True)
    mark('PHASE6_3_AO_GATE_PASS',all(RESULTS[x] for x in ao_sources)); mark('PHASE6_3_FACEBOOK_PRODUCTION_ACTIVATION_PASS',RESULTS['PHASE6_3_AO_GATE_PASS'] and real_absent)
if __name__=='__main__': main()
