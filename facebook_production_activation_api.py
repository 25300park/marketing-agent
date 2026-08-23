# -*- coding: utf-8 -*-
from facebook_production_activation_store import FacebookProductionActivationStore
from facebook_production_activation_service import FacebookProductionActivationService

def register_phase6_3_routes(app,request,json_utf8_response,memory_store):
    def service():return FacebookProductionActivationService(FacebookProductionActivationStore(memory_store))
    def payload():
        b=request.get_json(silent=True) or {};a=str(b.get('actor_id') or '').strip();r=str(b.get('actor_role') or '').strip();n=str(b.get('reason') or '').strip()
        if not a or not r:raise ValueError('FACEBOOK_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return b,a,r,n
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/production-activation/providers/facebook/detail','phase6_3_facebook_detail',lambda:json_utf8_response({'ok':True,'facebook':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/facebook/evidence','phase6_3_facebook_evidence',lambda:json_utf8_response({'ok':True,'evidence':service().store.evidence()}),methods=['GET'])
    def health():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'health':service().health(credential_ref=str(p.get('credential_ref') or ''),required_permissions=p.get('required_permissions') or [],granted_permissions=p.get('granted_permissions') or [],canary_page_id=str(p.get('canary_page_id') or ''),production_page_id=str(p.get('production_page_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/facebook/health-check','phase6_3_facebook_health',lambda:safe(health),methods=['POST'])
    def page_verify():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'page':service().verify_page_identity(str(p.get('expected_page_id') or ''),p.get('provider_identity') or {})})
    app.add_url_rule('/api/production-activation/providers/facebook/page/verify','phase6_3_facebook_page_verify',lambda:safe(page_verify),methods=['POST'])
    def canary_target_approve():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'target':service().register_canary_target(str(p.get('canary_page_id') or ''),a,r,n)})
    app.add_url_rule('/api/production-activation/providers/facebook/canary/target/approve','phase6_3_facebook_canary_target_approve',lambda:safe(canary_target_approve,403),methods=['POST'])
    def canary_request():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'canary':service().request_canary(a,r,n,str(p.get('canary_page_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/facebook/canary/request','phase6_3_facebook_canary_request',lambda:safe(canary_request),methods=['POST'])
    def canary_execute():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'evidence':service().execute_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,payload=p.get('payload') or {})})
    app.add_url_rule('/api/production-activation/providers/facebook/canary/execute','phase6_3_facebook_canary_execute',lambda:safe(canary_execute),methods=['POST'])
    def canary_verify():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().verify_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,evidence_refs=p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/facebook/canary/verify','phase6_3_facebook_canary_verify',lambda:safe(canary_verify),methods=['POST'])
    def prod_request():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'promotion':service().request_production(canary_id=str(p.get('canary_id') or ''),production_page_id=str(p.get('production_page_id') or ''),requested_by=a,requester_role=r,reason=n)})
    app.add_url_rule('/api/production-activation/providers/facebook/production/request','phase6_3_facebook_production_request',lambda:safe(prod_request),methods=['POST'])
    def prod_approve():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'approval':service().approve_production(promotion_id=str(p.get('promotion_id') or ''),approved_by=a,approver_role=r,reason=n,requester_id=str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/facebook/production/approve','phase6_3_facebook_production_approve',lambda:safe(prod_approve,403),methods=['POST'])
    def prod_activate():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().activate_production(promotion_approval_id=str(p.get('promotion_approval_id') or ''),actor_id=a,actor_role=r)})
    app.add_url_rule('/api/production-activation/providers/facebook/production/activate','phase6_3_facebook_production_activate',lambda:safe(prod_activate,403),methods=['POST'])
    def suspend():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().suspend(a,r,n)})
    app.add_url_rule('/api/production-activation/providers/facebook/suspend','phase6_3_facebook_suspend',lambda:safe(suspend,403),methods=['POST'])
    def reconcile():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'reconciliation':service().reconcile(str(p.get('execution_id') or ''),a,r,str(p.get('state') or ''),p.get('evidence') or {})})
    app.add_url_rule('/api/production-activation/providers/facebook/reconcile','phase6_3_facebook_reconcile',lambda:safe(reconcile),methods=['POST'])
