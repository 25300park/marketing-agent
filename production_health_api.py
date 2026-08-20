# -*- coding: utf-8 -*-
from production_health_store import ProductionHealthStore
from production_health_service import ProductionHealthService
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService

def register_phase6_8_routes(app,request,json_utf8_response,memory_store):
    def service(): return ProductionHealthService(ProductionHealthStore(memory_store))
    def activation(): return ProductionActivationService(ProductionActivationStore(memory_store))
    def body(): return request.get_json(silent=True) or {}
    def safe(fn,status=409):
        try:return fn()
        except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},status)
    def activation_states():
        a=activation();rm=a.read_model();g=rm.get('global',{}).get('state','UNKNOWN');return {p:{'global_state':g,'provider_state':a.get_provider_activation(p).get('state','UNKNOWN')} for p in ('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK')}
    app.add_url_rule('/api/production-health','phase6_8_health_read_model',lambda:json_utf8_response({'ok':True,'production_health':service().read_model(activation_states=activation_states())}),methods=['GET'])
    app.add_url_rule('/api/production-health/providers','phase6_8_health_providers',lambda:json_utf8_response({'ok':True,'providers':service().read_model(activation_states=activation_states())['providers']}),methods=['GET'])
    app.add_url_rule('/api/production-health/providers/<provider>','phase6_8_health_provider',lambda provider:json_utf8_response({'ok':True,'snapshot':service().latest_snapshot(provider)}),methods=['GET'])
    def check(provider,kind):
        b=body();svc=service();s=svc.record_snapshot(provider,credential_health=b.get('credential_health','UNKNOWN'),provider_health=b.get('provider_health','UNKNOWN'),identity_health=b.get('identity_health','UNVERIFIED'),capability_health=b.get('capability_health','UNKNOWN'),checked_at=b.get('checked_at'),valid_until=b.get('valid_until'),credential_reference=b.get('credential_reference',''),safe_details=b.get('safe_details') or {},source=kind.upper());return json_utf8_response({'ok':True,'snapshot':s})
    for suffix in ('check','credential-check','provider-check','identity-check','capability-check'):
        app.add_url_rule('/api/production-health/providers/<provider>/'+suffix,'phase6_8_'+suffix.replace('-','_'),lambda provider,s=suffix:safe(lambda:check(provider,s)),methods=['POST'])
    def recovery(provider):
        b=body();r=service().recovery_verify(provider,credential_health=b.get('credential_health'),provider_health=b.get('provider_health'),identity_health=b.get('identity_health'),capability_health=b.get('capability_health'),checked_at=b.get('checked_at'),valid_until=b.get('valid_until'),credential_reference=b.get('credential_reference',''));return json_utf8_response({'ok':True,'recovery':r})
    app.add_url_rule('/api/production-health/providers/<provider>/recovery-verify','phase6_8_recovery_verify',lambda provider:safe(lambda:recovery(provider)),methods=['POST'])
    app.add_url_rule('/api/production-health/events','phase6_8_events',lambda:json_utf8_response({'ok':True,'events':service().store.evidence()}),methods=['GET'])
    app.add_url_rule('/api/production-health/alerts','phase6_8_alerts',lambda:json_utf8_response({'ok':True,'alerts':[x for x in service().store.evidence() if x.get('kind')=='AUDIT' and x.get('event') in {'SUSPENSION_RECOMMENDED','HEALTH_FLAPPING_DETECTED','CREDENTIAL_EXPIRED','IDENTITY_DRIFT_DETECTED'}]}),methods=['GET'])
