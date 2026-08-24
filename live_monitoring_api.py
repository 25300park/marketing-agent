# -*- coding: utf-8 -*-
from live_monitoring_store import LiveMonitoringStore
from live_monitoring_service import LiveMonitoringService

def register_phase6_9_routes(app,request,json_utf8_response,memory_store):
    def service(): return LiveMonitoringService(LiveMonitoringStore(memory_store.db_path))
    def body(): return request.get_json(silent=True) or {}
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/live-monitoring','phase6_9_live_monitoring',lambda:json_utf8_response({'ok':True,'live_monitoring':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/live-monitoring/providers','phase6_9_live_providers',lambda:json_utf8_response({'ok':True,'providers':service().read_model()['providers']}),methods=['GET'])
    app.add_url_rule('/api/live-monitoring/providers/<provider>','phase6_9_live_provider',lambda provider:json_utf8_response({'ok':True,'provider':next((x for x in service().read_model()['providers'] if x['provider']==provider.upper()),None)}),methods=['GET'])
    app.add_url_rule('/api/live-monitoring/executions/<execution_id>','phase6_9_execution',lambda execution_id:json_utf8_response({'ok':True,'evidence':service().store.evidence(execution_id=execution_id)}),methods=['GET'])
    def check(execution_id):
        b=body();r=service().update_state(b.get('provider'),execution_id,b.get('state'),provider_object_id=b.get('provider_object_id'),visibility_state=b.get('visibility_state'),safe_details=b.get('safe_details') or {});return json_utf8_response({'ok':True,'state':r})
    app.add_url_rule('/api/live-monitoring/executions/<execution_id>/check','phase6_9_check',lambda execution_id:safe(lambda:check(execution_id)),methods=['POST'])
    def verify(execution_id):
        b=body();return json_utf8_response({'ok':True,'verification':service().verify_receipt(execution_id,b.get('approved') or {})})
    app.add_url_rule('/api/live-monitoring/executions/<execution_id>/verify','phase6_9_verify',lambda execution_id:safe(lambda:verify(execution_id)),methods=['POST'])
    def reconcile(execution_id):
        b=body();r=service().reconcile(b.get('provider'),execution_id,b.get('result'),b.get('evidence_refs') or [],b.get('actor_role') or '');return json_utf8_response({'ok':True,'reconciliation':r})
    app.add_url_rule('/api/live-monitoring/executions/<execution_id>/reconcile','phase6_9_reconcile',lambda execution_id:safe(lambda:reconcile(execution_id),403),methods=['POST'])
    def retry_check(execution_id):
        b=body();r=service().retry_eligibility(execution_id,phase6_1_authority_valid=bool(b.get('phase6_1_authority_valid')),phase6_8_health_fresh=bool(b.get('phase6_8_health_fresh')),approval_valid=bool(b.get('approval_valid')),binding_valid=bool(b.get('binding_valid')),retry_budget_available=bool(b.get('retry_budget_available')));return json_utf8_response({'ok':True,'retry':r})
    app.add_url_rule('/api/live-monitoring/executions/<execution_id>/retry-check','phase6_9_retry_check',lambda execution_id:safe(lambda:retry_check(execution_id)),methods=['POST'])
    app.add_url_rule('/api/live-monitoring/receipts','phase6_9_receipts',lambda:json_utf8_response({'ok':True,'receipts':[x for x in service().store.evidence() if x.get('kind')=='RECEIPT']}),methods=['GET'])
    app.add_url_rule('/api/live-monitoring/reconciliation','phase6_9_reconciliations',lambda:json_utf8_response({'ok':True,'reconciliation':[x for x in service().store.evidence() if x.get('kind')=='RECONCILIATION']}),methods=['GET'])
    app.add_url_rule('/api/live-monitoring/alerts','phase6_9_alerts',lambda:json_utf8_response({'ok':True,'alerts':[x for x in service().store.evidence() if x.get('kind')=='ALERT']}),methods=['GET'])
