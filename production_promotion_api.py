# -*- coding: utf-8 -*-
from production_promotion_store import ProductionPromotionStore
from production_promotion_service import ProductionPromotionService

def register_phase6_10_routes(app,request,json_utf8_response,memory_store):
    def service():return ProductionPromotionService(ProductionPromotionStore(memory_store))
    def body():return request.get_json(silent=True) or {}
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/production-promotion','phase6_10_promotion',lambda:json_utf8_response({'ok':True,'production_promotion':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-promotion/providers','phase6_10_promotion_providers',lambda:json_utf8_response({'ok':True,'providers':service().read_model()['providers']}),methods=['GET'])
    app.add_url_rule('/api/production-promotion/providers/<provider>','phase6_10_promotion_provider',lambda provider:json_utf8_response({'ok':True,'provider':next((x for x in service().read_model()['providers'] if x['provider']==provider.upper()),None)}),methods=['GET'])
    def eligibility(provider):b=body();return json_utf8_response({'ok':True,'eligibility':service().eligibility_check(provider,**b)})
    app.add_url_rule('/api/production-promotion/providers/<provider>/eligibility-check','phase6_10_eligibility',lambda provider:safe(lambda:eligibility(provider)),methods=['POST'])
    def request_p(provider):
        b=body();r=service().request_promotion(provider,b.get('requester_id'),b.get('requester_role'),b.get('canary_evidence_id'),**{k:v for k,v in b.items() if k not in {'requester_id','requester_role','canary_evidence_id'}});return json_utf8_response({'ok':True,'request':r})
    app.add_url_rule('/api/production-promotion/providers/<provider>/request','phase6_10_request',lambda provider:safe(lambda:request_p(provider),403),methods=['POST'])
    def approve(provider):b=body();return json_utf8_response({'ok':True,'approval':service().approve_promotion(provider,b.get('promotion_request_id'),b.get('approver_id'),b.get('approver_role'))})
    app.add_url_rule('/api/production-promotion/providers/<provider>/approve','phase6_10_approve',lambda provider:safe(lambda:approve(provider),403),methods=['POST'])
    def reject(provider):b=body();return json_utf8_response({'ok':True,'request':service().reject_promotion(provider,b.get('promotion_request_id'),b.get('actor_id'),b.get('actor_role'),b.get('reason') or '')})
    app.add_url_rule('/api/production-promotion/providers/<provider>/reject','phase6_10_reject',lambda provider:safe(lambda:reject(provider),403),methods=['POST'])
    def revoke(provider):b=body();return json_utf8_response({'ok':True,'approval':service().revoke_approval(b.get('promotion_approval_id'),b.get('actor_id'),b.get('actor_role'),b.get('reason') or '')})
    app.add_url_rule('/api/production-promotion/providers/<provider>/revoke','phase6_10_revoke',lambda provider:safe(lambda:revoke(provider),403),methods=['POST'])
    def preflight(provider):b=body();stage=str(b.pop('stage','B')).upper();r=service().preflight_a(provider,**b) if stage=='A' else service().preflight_b(provider,b.pop('promotion_approval_id'),**b);return json_utf8_response({'ok':True,'preflight':r})
    app.add_url_rule('/api/production-promotion/providers/<provider>/preflight','phase6_10_preflight',lambda provider:safe(lambda:preflight(provider)),methods=['POST'])
    def handoff(provider):b=body();return json_utf8_response({'ok':True,'handoff':service().handoff(provider,b.get('promotion_approval_id'),b.get('preflight') or {})})
    app.add_url_rule('/api/production-promotion/providers/<provider>/handoff','phase6_10_handoff',lambda provider:safe(lambda:handoff(provider)),methods=['POST'])
    app.add_url_rule('/api/production-promotion/requests','phase6_10_requests',lambda:json_utf8_response({'ok':True,'requests':service().store.evidence(kind='REQUEST')}),methods=['GET'])
    app.add_url_rule('/api/production-promotion/approvals','phase6_10_approvals',lambda:json_utf8_response({'ok':True,'approvals':service().store.evidence(kind='APPROVAL')}),methods=['GET'])
    app.add_url_rule('/api/production-promotion/audit','phase6_10_audit',lambda:json_utf8_response({'ok':True,'audit':service().store.evidence()}),methods=['GET'])
