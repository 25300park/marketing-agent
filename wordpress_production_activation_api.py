# -*- coding: utf-8 -*-
from wordpress_production_activation_store import WordPressProductionActivationStore
from wordpress_production_activation_service import WordPressProductionActivationService

def register_phase6_2_routes(app, request, json_utf8_response, memory_store):
    def service(): return WordPressProductionActivationService(WordPressProductionActivationStore(memory_store))
    def payload():
        body=request.get_json(silent=True) or {}; actor_id=str(body.get('actor_id') or '').strip(); actor_role=str(body.get('actor_role') or '').strip(); reason=str(body.get('reason') or '').strip()
        if not actor_id or not actor_role: raise ValueError('WORDPRESS_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return body,actor_id,actor_role,reason
    def safe(fn,status=409):
        try: return fn()
        except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},status)
    app.add_url_rule('/api/production-activation/providers/wordpress/detail','phase6_2_wordpress_detail',lambda: json_utf8_response({'ok':True,'wordpress':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/wordpress/evidence','phase6_2_wordpress_evidence',lambda: json_utf8_response({'ok':True,'evidence':service().store.evidence()}),methods=['GET'])
    def health_check():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'health':service().health(runtime_store=memory_store,credential_ref=str(p.get('credential_ref') or ''),credential_metadata=p.get('credential_metadata') or {},site_reference=str(p.get('site_reference') or ''))})
    app.add_url_rule('/api/production-activation/providers/wordpress/health-check','phase6_2_wordpress_health',lambda: safe(health_check),methods=['POST'])
    def canary_execute():
        p,a,r,n=payload(); receipt=p.get('receipt') or {}; return json_utf8_response({'ok':True,'evidence':service().record_canary_execution(canary_id=str(p.get('canary_id') or ''),site_reference=str(p.get('site_reference') or ''),receipt=receipt)})
    app.add_url_rule('/api/production-activation/providers/wordpress/canary/execute','phase6_2_wordpress_canary_execute',lambda: safe(canary_execute),methods=['POST'])
    def canary_request():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'canary':service().request_canary(a,r,n,str(p.get('site_reference') or ''))})
    app.add_url_rule('/api/production-activation/providers/wordpress/canary/request','phase6_2_wordpress_canary_request',lambda: safe(canary_request),methods=['POST'])
    def canary_verify():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().verify_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,evidence_refs=p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/wordpress/canary/verify','phase6_2_wordpress_canary_verify',lambda: safe(canary_verify),methods=['POST'])
    def production_request():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'promotion':service().request_production(canary_id=str(p.get('canary_id') or ''),requested_by=a,requester_role=r,reason=n)})
    app.add_url_rule('/api/production-activation/providers/wordpress/production/request','phase6_2_wordpress_production_request',lambda: safe(production_request),methods=['POST'])
    def production_approve():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'approval':service().approve_production(promotion_id=str(p.get('promotion_id') or ''),approved_by=a,approver_role=r,reason=n,requester_id=str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/wordpress/production/approve','phase6_2_wordpress_production_approve',lambda: safe(production_approve,403),methods=['POST'])
    def production_activate():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().activate_production(promotion_approval_id=str(p.get('promotion_approval_id') or ''),actor_id=a,actor_role=r)})
    app.add_url_rule('/api/production-activation/providers/wordpress/production/activate','phase6_2_wordpress_production_activate',lambda: safe(production_activate,403),methods=['POST'])
    def suspend():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().suspend(a,r,n)})
    app.add_url_rule('/api/production-activation/providers/wordpress/suspend','phase6_2_wordpress_suspend',lambda: safe(suspend,403),methods=['POST'])
