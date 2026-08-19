# -*- coding: utf-8 -*-
from telegram_production_activation_store import TelegramProductionActivationStore
from telegram_production_activation_service import TelegramProductionActivationService
def register_phase6_5_routes(app,request,json_utf8_response,memory_store):
    def service():return TelegramProductionActivationService(TelegramProductionActivationStore(memory_store))
    def body():
        p=request.get_json(silent=True) or {};a=str(p.get('actor_id') or '').strip();r=str(p.get('actor_role') or '').strip();n=str(p.get('reason') or '').strip()
        if not a or not r:raise ValueError('TELEGRAM_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return p,a,r,n
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/production-activation/providers/telegram','phase6_5_telegram_detail',lambda:json_utf8_response({'ok':True,'telegram':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/telegram/evidence','phase6_5_telegram_evidence',lambda:json_utf8_response({'ok':True,'evidence':service().store.evidence()}),methods=['GET'])
    def health():p,a,r,n=body();return json_utf8_response({'ok':True,'health':service().health(credential_ref=str(p.get('credential_ref') or ''),bot_id=str(p.get('bot_id') or ''),production_chat_id=str(p.get('production_chat_id') or ''),bot_can_access_target=bool(p.get('bot_can_access_target')))})
    app.add_url_rule('/api/production-activation/providers/telegram/health-check','phase6_5_telegram_health',lambda:safe(health),methods=['POST'])
    def bot_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'bot':service().verify_bot_identity(str(p.get('expected_bot_id') or ''),p.get('provider_identity') or {})})
    app.add_url_rule('/api/production-activation/providers/telegram/bot/verify','phase6_5_telegram_bot_verify',lambda:safe(bot_verify),methods=['POST'])
    def chat_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'chat':service().verify_chat_target(str(p.get('expected_chat_id') or ''),p.get('provider_identity') or {})})
    app.add_url_rule('/api/production-activation/providers/telegram/chat/verify','phase6_5_telegram_chat_verify',lambda:safe(chat_verify),methods=['POST'])
    def target_approve():p,a,r,n=body();return json_utf8_response({'ok':True,'target':service().register_canary_target(str(p.get('chat_id') or ''),str(p.get('bot_id') or ''),a,r,n)})
    app.add_url_rule('/api/production-activation/providers/telegram/canary/target/approve','phase6_5_telegram_target_approve',lambda:safe(target_approve,403),methods=['POST'])
    def canary_request():p,a,r,n=body();return json_utf8_response({'ok':True,'canary':service().request_canary(a,r,n,str(p.get('chat_id') or ''),str(p.get('bot_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/telegram/canary/request','phase6_5_telegram_canary_request',lambda:safe(canary_request),methods=['POST'])
    def canary_execute():p,a,r,n=body();return json_utf8_response({'ok':True,'evidence':service().execute_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,payload=p.get('payload') or {})})
    app.add_url_rule('/api/production-activation/providers/telegram/canary/execute','phase6_5_telegram_canary_execute',lambda:safe(canary_execute),methods=['POST'])
    def canary_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().verify_canary(str(p.get('canary_id') or ''),a,r,p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/telegram/canary/verify','phase6_5_telegram_canary_verify',lambda:safe(canary_verify),methods=['POST'])
    def prod_request():p,a,r,n=body();return json_utf8_response({'ok':True,'promotion':service().request_production(canary_id=str(p.get('canary_id') or ''),production_chat_id=str(p.get('production_chat_id') or ''),bot_id=str(p.get('bot_id') or ''),payload_hash=str(p.get('payload_hash') or ''),requested_by=a,requester_role=r,reason=n)})
    app.add_url_rule('/api/production-activation/providers/telegram/production/request','phase6_5_telegram_prod_request',lambda:safe(prod_request),methods=['POST'])
    def prod_approve():p,a,r,n=body();return json_utf8_response({'ok':True,'approval':service().approve_production(str(p.get('promotion_id') or ''),a,r,n,str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/telegram/production/approve','phase6_5_telegram_prod_approve',lambda:safe(prod_approve,403),methods=['POST'])
    def prod_activate():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().activate_production(str(p.get('promotion_approval_id') or ''),a,r)})
    app.add_url_rule('/api/production-activation/providers/telegram/production/activate','phase6_5_telegram_prod_activate',lambda:safe(prod_activate,403),methods=['POST'])
    def suspend():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().suspend(a,r,n)})
    app.add_url_rule('/api/production-activation/providers/telegram/suspend','phase6_5_telegram_suspend',lambda:safe(suspend,403),methods=['POST'])
    def reconcile():p,a,r,n=body();return json_utf8_response({'ok':True,'reconciliation':service().reconcile(str(p.get('execution_id') or ''),a,r,str(p.get('state') or ''),p.get('evidence') or {})})
    app.add_url_rule('/api/production-activation/providers/telegram/reconcile','phase6_5_telegram_reconcile',lambda:safe(reconcile),methods=['POST'])
