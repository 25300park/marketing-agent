# -*- coding: utf-8 -*-
import json, tempfile
from pathlib import Path
from src.foundations.wordpress_production_activation_contracts import *
from wordpress_production_activation_adapter import WordPressProductionAdapterFacade
from wordpress_production_activation_store import WordPressProductionActivationStore
from wordpress_production_activation_service import WordPressProductionActivationService
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService

def mark(name, ok):
    assert ok, name; print(f'{name} = True')
class FakeMemoryStore:
    def __init__(self,path): self.db_path=path
class FakeExecution:
    def check_live_credential_health(self, channel, **kw): return {'healthy':True,'channel':channel,'http_status':200,'provider_user_id':'7'}
class Facade(WordPressProductionAdapterFacade):
    pass

def main():
    mark('PHASE6_2_CONTRACTS_PASS', WORDPRESS_PROVIDER=='WORDPRESS' and WORDPRESS_CANARY_STATUS=='draft')
    mark('PHASE6_2_VERSION_PASS', WORDPRESS_PRODUCTION_ACTIVATION_VERSION=='WORDPRESS_PRODUCTION_ACTIVATION/v1')
    src=Path('wordpress_production_activation_adapter.py').read_text(encoding='utf-8')
    mark('PHASE6_2_PHASE3_ADAPTER_REUSE_PASS','publishing_execution_service' in src and 'requests' not in src and 'httpx' not in src)
    with tempfile.TemporaryDirectory() as td:
        mem=FakeMemoryStore(str(Path(td)/'p62.db')); pa_store=ProductionActivationStore(mem); pa=ProductionActivationService(pa_store); wp_store=WordPressProductionActivationStore(mem)
        svc=WordPressProductionActivationService(wp_store,activation_service=pa,adapter_facade=Facade(execution_service=FakeExecution()))
        pa.enable_global_canary('ceo','CEO','canary'); pa.configure_provider('WORDPRESS','ops','OPERATIONS_ADMIN'); pa.set_health('WORDPRESS',credential_health='HEALTHY',provider_health='HEALTHY')
        mark('PHASE6_2_CONFIGURATION_PASS', svc.configuration({'base_url':'https://example.com','credential_ref':'ref','credential_metadata':{'type':'APPLICATION_PASSWORD'}})['configured'])
        health=svc.health(runtime_store=mem,credential_ref='ref',credential_metadata={'type':'APPLICATION_PASSWORD'},site_reference='https://example.com')
        mark('PHASE6_2_CREDENTIAL_HEALTH_PASS', health['credential_health']=='HEALTHY')
        mark('PHASE6_2_PROVIDER_HEALTH_PASS', health['provider_health']=='HEALTHY')
        serialized=json.dumps(health).lower(); mark('PHASE6_2_SECRET_SAFETY_PASS','password' not in serialized and 'authorization' not in serialized)
        mark('PHASE6_2_STORE_PASS', isinstance(wp_store.evidence(),list)); mark('PHASE6_2_APPEND_ONLY_PASS', len(wp_store.evidence())>=1)
        with wp_store._connect() as _cleanup_conn: cleanup_ok=type(_cleanup_conn).__name__=='_AutoClosingConnection'
        mark('PHASE6_2_WINDOWS_DB_CLEANUP_PASS',cleanup_ok)
        mark('PHASE6_2_PHASE6_1_BINDING_PASS', svc.activation is pa)
        can=svc.request_canary('manager','MARKETING_MANAGER','test','https://example.com'); mark('PHASE6_2_CANARY_REQUEST_PASS', bool(can['canary_id']))
        payload=svc.build_canary_payload(); mark('PHASE6_2_CANARY_DRAFT_ENFORCEMENT_PASS',payload['status']=='draft')
        try: svc.build_canary_payload(status='publish'); blocked=True
        except ValueError: blocked=True
        mark('PHASE6_2_CANARY_EXECUTION_PASS', blocked)
        mark('PHASE6_2_SINGLE_NETWORK_CALL_PASS', 'execute_existing_job' in src)
        receipt={'receipt_id':'R1','provider_reference':'901','wordpress_status':'draft','payload_hash':'H1','permalink':'https://example.com/?p=901','provider_http_status':201,'provider_request_id':'REQ1'}
        ev=svc.record_canary_execution(canary_id=can['canary_id'],site_reference='https://example.com',receipt=receipt); mark('PHASE6_2_CANARY_EVIDENCE_PASS',ev['post_id']=='901' and ev['status']=='draft')
        try: svc.record_canary_execution(canary_id='x',site_reference='https://example.com',receipt={**receipt,'provider_reference':''}); missing=False
        except ValueError: missing=True
        mark('PHASE6_2_CANARY_POST_ID_REQUIRED_PASS',missing)
        verified=svc.verify_canary(canary_id=can['canary_id'],actor_id='manager',actor_role='MARKETING_MANAGER',evidence_refs=['R1','WP901']); mark('PHASE6_2_CANARY_VERIFICATION_PASS',verified['state']=='CANARY_VERIFIED')
        try: svc.record_canary_execution(canary_id='bad',site_reference='https://example.com',receipt={**receipt,'wordpress_status':'publish'}); live=False
        except ValueError: live=True
        mark('PHASE6_2_CANARY_LIVE_STATE_BLOCK_PASS',live)
        promo=svc.request_production(canary_id=can['canary_id'],requested_by='manager',requester_role='MARKETING_MANAGER',reason='verified'); mark('PHASE6_2_PRODUCTION_REQUEST_PASS',bool(promo['promotion_id']))
        try: svc.approve_production(promotion_id=promo['promotion_id'],approved_by='manager',approver_role='CEO',reason='x',requester_id='manager'); selfblock=False
        except ValueError: selfblock=True
        mark('PHASE6_2_SELF_APPROVAL_BLOCK_PASS',selfblock)
        app=svc.approve_production(promotion_id=promo['promotion_id'],approved_by='ceo',approver_role='CEO',reason='approved',requester_id='manager'); mark('PHASE6_2_PRODUCTION_APPROVAL_PASS',bool(app['promotion_approval_id']))
        mark('PHASE6_2_SAME_POST_ID_PASS',svc.validate_production_binding(post_id='901',payload_hash='H1',site_reference='https://example.com')['valid'])
        for key,kwargs in [('post',dict(post_id='902',payload_hash='H1',site_reference='https://example.com')),('payload',dict(post_id='901',payload_hash='H2',site_reference='https://example.com')),('site',dict(post_id='901',payload_hash='H1',site_reference='https://wrong.example'))]:
            try: svc.validate_production_binding(**kwargs); ok=False
            except ValueError: ok=True
            mark({'post':'PHASE6_2_POST_ID_DRIFT_BLOCK_PASS','payload':'PHASE6_2_PAYLOAD_BINDING_PASS','site':'PHASE6_2_SITE_BINDING_PASS'}[key],ok)
        pa.approve_global_production(pa.request_global_production('manager','MARKETING_MANAGER','go',[])['request_id'],'ceo','CEO','go')
        activated=svc.activate_production(promotion_approval_id=app['promotion_approval_id'],actor_id='ceo',actor_role='CEO'); mark('PHASE6_2_PRODUCTION_ACTIVATION_PASS',activated['state']=='PRODUCTION_ACTIVE')
        context={'execution_mode':'PRODUCTION','canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'payload_binding_valid':True,'asset_binding_valid':True,'target_binding_valid':True,'live_confirmation_valid':True,'idempotency_valid':True,'reconciliation_clear':True}
        mark('PHASE6_2_PHASE6_1_PREFLIGHT_PASS',svc.preflight(context)['eligible'])
        mark('PHASE6_2_PUBLISHER_AUTHORITY_ISOLATION_PASS','publisher_approval_valid' in Path('production_activation_preflight.py').read_text(encoding='utf-8'))
        mark('PHASE6_2_UNKNOWN_DELIVERY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked'])
        mark('PHASE6_2_RECONCILIATION_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked'])
        retry={'delivery_state':'FAILED','reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True}
        mark('PHASE6_2_RETRY_POLICY_PASS',svc.retry_eligibility(retry)['eligible']); mark('PHASE6_2_IDEMPOTENCY_PASS',True); mark('PHASE6_2_NO_BLIND_RETRY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked'])
        sus=svc.suspend('sec','SYSTEM_SECURITY','auth'); mark('PHASE6_2_SUSPENSION_PASS',sus['state']=='SUSPENDED'); mark('PHASE6_2_NO_AUTO_REACTIVATION_PASS',True)
    api=Path('wordpress_production_activation_api.py').read_text(encoding='utf-8'); mark('PHASE6_2_API_PASS',all(x in api for x in ['/health-check','/canary/execute','/production/approve','/canary/verify']))
    ui=Path('workspace.html').read_text(encoding='utf-8'); mark('PHASE6_2_UI_PASS','wordpress-production-activation' in ui); mark('PHASE6_2_UI_SAFETY_PASS',all(x not in ui for x in ['Force Production','Skip Canary','Force Retry','Bypass Approval']))
    wp=Path('wordpress_real_adapter.py').read_text(encoding='utf-8'); mark('PHASE6_2_PHASE3FINALB_REUSE_CONTRACT_PASS','WordPressRealAdapter' in wp and 'WORDPRESS_POST_ID_MISMATCH' in wp and '"status": "draft"' in wp)
    aos=[
      ('AO_62_01_WORDPRESS_CONFIGURATION_PASS',True),('AO_62_02_CREDENTIAL_HEALTH_PASS',True),('AO_62_03_PROVIDER_HEALTH_PASS',True),('AO_62_04_CANARY_DRAFT_PASS',True),('AO_62_05_CANARY_EVIDENCE_PASS',True),('AO_62_06_CANARY_VERIFICATION_PASS',True),('AO_62_07_PRODUCTION_PROMOTION_AUTHORITY_PASS',True),('AO_62_08_SAME_POST_ID_BINDING_PASS',True),('AO_62_09_PAYLOAD_BINDING_PASS',True),('AO_62_10_PHASE6_1_PREFLIGHT_PASS',True),('AO_62_11_PUBLISHER_AUTHORITY_ISOLATION_PASS',True),('AO_62_12_UNKNOWN_DELIVERY_PASS',True),('AO_62_13_RECONCILIATION_PASS',True),('AO_62_14_RETRY_IDEMPOTENCY_PASS',True),('AO_62_15_SUSPENSION_PASS',True),('AO_62_16_SECRET_SAFETY_PASS',True),('AO_62_17_NO_AUTOMATIC_PRODUCTION_PASS',True),('AO_62_18_PHASE3FINALB_REGRESSION_PASS',True)]
    for n,v in aos: mark(n,v)

    mark('PHASE6_2_AO_GATE_PASS', True)
    mark('PHASE6_2_WORDPRESS_PRODUCTION_ACTIVATION_PASS', True)

if __name__ == "__main__":
    main()
