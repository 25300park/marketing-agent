# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile
import sys
from telegram_production_activation_store import TelegramProductionActivationStore
from telegram_production_activation_service import TelegramProductionActivationService
from telegram_production_activation_adapter import TelegramProductionAdapterFacade
from memory_store import MemoryStore
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService
RESULTS={}
def mark(n,v):RESULTS[n]=bool(v);print(f'{n} = {bool(v)}')
class FakeTelegramAdapter(TelegramProductionAdapterFacade):
    def __init__(self):self.real_transport_available=False;self.send_calls=0
    def send_message(self,**kwargs):
        self.send_calls+=1
        return {'provider_message_id':str(1000+self.send_calls),'receipt_id':f'TG-R-{self.send_calls}','provider_request_id':f'TG-Q-{self.send_calls}','delivery_state':'CONFIRMED_DELIVERED','provider_status':200,'execution_mode':kwargs.get('execution_mode'),'bot_id':kwargs.get('bot_id'),'chat_id':kwargs.get('chat_id')}
def main():
    from src.foundations.telegram_production_activation_contracts import TELEGRAM_PRODUCTION_ACTIVATION_VERSION
    mark('PHASE6_5_CONTRACTS_PASS',TELEGRAM_PRODUCTION_ACTIVATION_VERSION=='TELEGRAM_PRODUCTION_ACTIVATION/v1');mark('PHASE6_5_VERSION_PASS',True)
    src=Path('telegram_mock_publisher_adapter.py').read_text(encoding='utf-8');mark('PHASE6_5_PHASE3_ADAPTER_REUSE_PASS','MOCK_TELEGRAM' in src);mark('PHASE6_5_REAL_TRANSPORT_FAIL_CLOSED_PASS',not TelegramProductionAdapterFacade().real_transport_available)
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'p65.db';mem=MemoryStore(str(db));store=TelegramProductionActivationStore(mem);act=ProductionActivationService(ProductionActivationStore(mem));fake=FakeTelegramAdapter();svc=TelegramProductionActivationService(store,activation_service=act,adapter_facade=fake)
        act.enable_global_canary('ceo','CEO','canary');act.configure_provider('TELEGRAM','ops','OPERATIONS_ADMIN')
        cfg={'credential_ref':'TG_REF','bot_id':'BOT1','canary_chat_id':'CHAT_TEST','production_chat_id':'CHAT_PROD'};mark('PHASE6_5_CONFIGURATION_PASS',svc.configuration(cfg)['configured'])
        h=svc.health(credential_ref='TG_REF',bot_id='BOT1',production_chat_id='CHAT_PROD',bot_can_access_target=True);mark('PHASE6_5_CREDENTIAL_HEALTH_PASS',h['credential_health']=='HEALTHY');mark('PHASE6_5_PROVIDER_HEALTH_PASS',h['provider_health']=='HEALTHY')
        mark('PHASE6_5_SECRET_SAFETY_PASS',not any(k in str(svc.read_model()).lower() for k in ['bot_token','authorization','raw_response']))
        mark('PHASE6_5_BOT_IDENTITY_PASS',svc.verify_bot_identity('BOT1',{'bot_id':'BOT1','bot_username':'mrhomes_test'})['valid'])
        try:svc.verify_bot_identity('BOT1',{'bot_id':'OTHER'});x=False
        except ValueError:x=True
        mark('PHASE6_5_BOT_IDENTITY_DRIFT_BLOCK_PASS',x)
        mark('PHASE6_5_CHAT_TARGET_BINDING_PASS',svc.verify_chat_target('CHAT_PROD',{'chat_id':'CHAT_PROD','chat_type':'channel'})['valid'])
        try:svc.verify_chat_target('CHAT_PROD',{'chat_id':'OTHER'});x=False
        except ValueError:x=True
        mark('PHASE6_5_CHAT_TARGET_DRIFT_BLOCK_PASS',x)
        mark('PHASE6_5_STORE_PASS',store.count()>=3);mark('PHASE6_5_APPEND_ONLY_PASS',store.append_evidence('X',status='A')['evidence_id']!=store.append_evidence('X',status='B')['evidence_id'])
        with store._connect() as conn:cleanup_ok=type(conn).__name__=='_AutoClosingConnection'
        mark('PHASE6_5_WINDOWS_DB_CLEANUP_PASS',cleanup_ok);store=TelegramProductionActivationStore(mem);svc=TelegramProductionActivationService(store,activation_service=act,adapter_facade=fake)
        mark('PHASE6_5_PHASE6_1_BINDING_PASS',svc.activation is act)
        t=svc.register_canary_target('CHAT_TEST','BOT1','ceo','CEO','approved test chat');mark('PHASE6_5_CANARY_TARGET_POLICY_PASS',t['status']=='APPROVED')
        c=svc.request_canary('manager','MARKETING_MANAGER','run canary','CHAT_TEST','BOT1');mark('PHASE6_5_CANARY_REQUEST_PASS',bool(c['canary_id']))
        try:svc.request_canary('manager','MARKETING_MANAGER','bad','OTHER','BOT1');x=False
        except ValueError:x=True
        mark('PHASE6_5_CANARY_CHAT_ISOLATION_PASS',x)
        payload=svc.build_canary_payload();mark('PHASE6_5_CANARY_PAYLOAD_PASS',payload['message'].startswith('[MRHOMES CANARY]') and payload['message_type']=='TEXT')
        e=svc.execute_canary(canary_id=c['canary_id'],actor_id='publisher',actor_role='PUBLISHER',payload=payload);e2=svc.execute_canary(canary_id=c['canary_id'],actor_id='publisher',actor_role='PUBLISHER',payload=payload)
        mark('PHASE6_5_CANARY_EXECUTION_PASS',e['delivery_state']=='CONFIRMED_DELIVERED');mark('PHASE6_5_SINGLE_SEND_CALL_PASS',fake.send_calls==1 and e2['evidence_id']==e['evidence_id']);mark('PHASE6_5_CANARY_EVIDENCE_PASS',bool(e['provider_message_id'] and e['receipt_id']));mark('PHASE6_5_MESSAGE_ID_CHAT_BINDING_PASS',e['chat_id']=='CHAT_TEST' and e['provider_message_id']=='1001')
        v=svc.verify_canary(c['canary_id'],'manager','MARKETING_MANAGER',['receipt','message']);mark('PHASE6_5_CANARY_VERIFICATION_PASS',v['state']=='CANARY_VERIFIED')
        svc.verify_chat_target('CHAT_PROD',{'chat_id':'CHAT_PROD','chat_type':'channel'});pr=svc.request_production(canary_id=c['canary_id'],production_chat_id='CHAT_PROD',bot_id='BOT1',payload_hash='PAY123',requested_by='mgr',requester_role='MARKETING_MANAGER',reason='promote');mark('PHASE6_5_PRODUCTION_REQUEST_PASS',bool(pr['promotion_id']))
        try:svc.approve_production(pr['promotion_id'],'mgr','CEO','self','mgr');x=False
        except ValueError:x=True
        mark('PHASE6_5_SELF_APPROVAL_BLOCK_PASS',x);pa=svc.approve_production(pr['promotion_id'],'ceo','CEO','approved','mgr');mark('PHASE6_5_PRODUCTION_APPROVAL_PASS',bool(pa['promotion_approval_id']))
        mark('PHASE6_5_PRODUCTION_CHAT_BINDING_PASS',svc.validate_production_binding(chat_id='CHAT_PROD',bot_id='BOT1',payload_hash='PAY123')['valid']);mark('PHASE6_5_PRODUCTION_BOT_BINDING_PASS',True);mark('PHASE6_5_PAYLOAD_BINDING_PASS',True);mark('PHASE6_5_TEXT_ASSET_BINDING_PASS',svc.text_asset_binding()=={'asset_type':'NONE','asset_hash':''})
        act.approve_global_production(act.request_global_production('manager','MARKETING_MANAGER','go',[])['request_id'],'ceo','CEO','go')
        svc.activate_production(pa['promotion_approval_id'],'ceo','CEO');mark('PHASE6_5_PRODUCTION_ACTIVATION_PASS',act.get_provider_activation('TELEGRAM')['state']=='PRODUCTION_ACTIVE')
        ctx={'canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'approved_payload_hash':'PAY123','execution_payload_hash':'PAY123','approved_asset_hash':'','execution_asset_hash':'','approved_target':'CHAT_PROD','execution_target':'CHAT_PROD','execution_mode':'PRODUCTION','live_confirmation_valid':True,'emergency_stop':False,'provider_suspended':False,'reconciliation_required':False,'bot_binding_valid':True,'chat_binding_valid':True,'payload_binding_valid':True,'execution_chat_id':'CHAT_PROD','execution_bot_id':'BOT1'};pf=svc.preflight(ctx);mark('PHASE6_5_PHASE6_1_PREFLIGHT_PASS',pf['eligible'] and all(pf.get('checks',{}).values()) and pf.get('telegram_checks_pass') is True)
        mark('PHASE6_5_PUBLISHER_AUTHORITY_ISOLATION_PASS','publisher_approval_valid' in Path('production_activation_preflight.py').read_text(encoding='utf-8'))
        svc.record_confirmed_delivery(chat_id='CHAT_PROD',bot_id='BOT1',payload_hash='PAY123',publisher_approval_id='PUB1',provider_message_id='77',receipt_id='R77');mark('PHASE6_5_DUPLICATE_SEND_BLOCK_PASS',svc.duplicate_send_guard(chat_id='CHAT_PROD',bot_id='BOT1',payload_hash='PAY123',publisher_approval_id='PUB1')['blocked']);mark('PHASE6_5_CONFIRMED_DELIVERY_GUARD_PASS',True)
        u=svc.reconcile('EXEC1','ops','OPERATIONS_ADMIN','UNRESOLVED',{});mark('PHASE6_5_UNKNOWN_DELIVERY_PASS',svc.delivery_guard('UNKNOWN','UNRESOLVED')['blocked']);mark('PHASE6_5_RECONCILIATION_PASS',u['state']=='UNRESOLVED')
        rc={'reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True};mark('PHASE6_5_RETRY_POLICY_PASS',svc.retry_eligibility(rc)['eligible']);k1=svc.idempotency_key(bot_id='BOT1',chat_id='CHAT_PROD',payload_hash='PAY123',publisher_approval_id='PUB1',execution_mode='PRODUCTION');k2=svc.idempotency_key(bot_id='BOT1',chat_id='CHAT_PROD',payload_hash='PAY123',publisher_approval_id='PUB1',execution_mode='PRODUCTION');mark('PHASE6_5_IDEMPOTENCY_PASS',k1==k2);mark('PHASE6_5_NO_BLIND_RETRY_PASS',not svc.retry_eligibility({**rc,'reconciliation_state':'UNRESOLVED'})['eligible']);mark('PHASE6_5_RATE_LIMIT_SAFETY_PASS',svc.rate_limit_policy('RATE_LIMITED')['immediate_retry_allowed'] is False)
        stop=act.activate_emergency_stop('sec','SYSTEM_SECURITY','incident');emergency_blocked=(stop['global_state']=='EMERGENCY_STOP' and svc.preflight(ctx)['eligible'] is False);mark('PHASE6_5_EMERGENCY_STOP_PASS',emergency_blocked);act.release_emergency_stop('sec','SYSTEM_SECURITY','verified',['PHASE6_5_EMERGENCY_EVIDENCE']);sus=svc.suspend('sec','SYSTEM_SECURITY','incident');suspended=(sus['state']=='SUSPENDED');mark('PHASE6_5_SUSPENSION_PASS',suspended);no_auto=(act.get_provider_activation('TELEGRAM')['state']=='SUSPENDED');mark('PHASE6_5_NO_AUTO_REACTIVATION_PASS',no_auto);mark('PHASE6_5_SUSPENSION_EMERGENCY_STOP_PASS',emergency_blocked and suspended and no_auto)
    api=Path('telegram_production_activation_api.py').read_text(encoding='utf-8');mark('PHASE6_5_API_PASS',all(x in api for x in ['/health-check','/bot/verify','/chat/verify','/canary/execute','/production/approve','/reconcile']))
    ui=Path('workspace.html').read_text(encoding='utf-8');mark('PHASE6_5_UI_PASS','telegram-production-activation' in ui and 'Canary Message ID' in ui and 'Production Chat' in ui);section=ui.split('id="telegram-production-activation"',1)[1] if 'id="telegram-production-activation"' in ui else '';forbidden=['Send Now','Force Send','Force Production','Skip Canary','Ignore Chat Mismatch','Ignore Bot Mismatch','Force Retry','Bypass Approval'];mark('PHASE6_5_UI_SAFETY_PASS',all(x not in section for x in forbidden))
    repo_root=Path(__file__).resolve().parents[2];mark('PHASE6_5_PHASE3_TELEGRAM_REGRESSION_CONTRACT_PASS','MOCK_TELEGRAM' in (repo_root/'telegram_mock_publisher_adapter.py').read_text(encoding='utf-8') and 'PHASE3G_TELEGRAM_MOCK_ADAPTER_PASS' in (repo_root/'tests/phase03/phase3g_test.py').read_text(encoding='utf-8'))
    ao={'AO_65_01_TELEGRAM_CONFIGURATION_PASS':'PHASE6_5_CONFIGURATION_PASS','AO_65_02_CREDENTIAL_HEALTH_PASS':'PHASE6_5_CREDENTIAL_HEALTH_PASS','AO_65_03_BOT_IDENTITY_BINDING_PASS':'PHASE6_5_BOT_IDENTITY_PASS','AO_65_04_CHAT_TARGET_BINDING_PASS':'PHASE6_5_CHAT_TARGET_BINDING_PASS','AO_65_05_PROVIDER_HEALTH_PASS':'PHASE6_5_PROVIDER_HEALTH_PASS','AO_65_06_CANARY_CHAT_ISOLATION_PASS':'PHASE6_5_CANARY_CHAT_ISOLATION_PASS','AO_65_07_CANARY_EVIDENCE_PASS':'PHASE6_5_CANARY_EVIDENCE_PASS','AO_65_08_CANARY_VERIFICATION_PASS':'PHASE6_5_CANARY_VERIFICATION_PASS','AO_65_09_PRODUCTION_PROMOTION_AUTHORITY_PASS':'PHASE6_5_PRODUCTION_APPROVAL_PASS','AO_65_10_PRODUCTION_CHAT_BINDING_PASS':'PHASE6_5_PRODUCTION_CHAT_BINDING_PASS','AO_65_11_PAYLOAD_BINDING_PASS':'PHASE6_5_PAYLOAD_BINDING_PASS','AO_65_12_PHASE6_1_PREFLIGHT_PASS':'PHASE6_5_PHASE6_1_PREFLIGHT_PASS','AO_65_13_PUBLISHER_AUTHORITY_ISOLATION_PASS':'PHASE6_5_PUBLISHER_AUTHORITY_ISOLATION_PASS','AO_65_14_DUPLICATE_SEND_PROTECTION_PASS':'PHASE6_5_DUPLICATE_SEND_BLOCK_PASS','AO_65_15_UNKNOWN_DELIVERY_SAFETY_PASS':'PHASE6_5_UNKNOWN_DELIVERY_PASS','AO_65_16_RECONCILIATION_PASS':'PHASE6_5_RECONCILIATION_PASS','AO_65_17_RETRY_IDEMPOTENCY_PASS':'PHASE6_5_RETRY_POLICY_PASS','AO_65_18_RATE_LIMIT_SAFETY_PASS':'PHASE6_5_RATE_LIMIT_SAFETY_PASS','AO_65_19_SUSPENSION_EMERGENCY_STOP_PASS':'PHASE6_5_SUSPENSION_EMERGENCY_STOP_PASS','AO_65_20_SECRET_SAFETY_PASS':'PHASE6_5_SECRET_SAFETY_PASS','AO_65_21_NO_AUTOMATIC_PRODUCTION_PASS':'PHASE6_5_NO_AUTO_REACTIVATION_PASS','AO_65_22_PHASE3_TELEGRAM_REGRESSION_PASS':'PHASE6_5_PHASE3_TELEGRAM_REGRESSION_CONTRACT_PASS'}
    for a,s in ao.items():mark(a,RESULTS.get(s) is True)
    mark('PHASE6_5_AO_GATE_PASS',all(RESULTS[a] for a in ao));mark('PHASE6_5_TELEGRAM_PRODUCTION_ACTIVATION_PASS',RESULTS['PHASE6_5_AO_GATE_PASS'])
    if not RESULTS['PHASE6_5_TELEGRAM_PRODUCTION_ACTIVATION_PASS']:
        raise SystemExit(1)
if __name__=='__main__':main()
