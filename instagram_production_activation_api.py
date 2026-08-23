# -*- coding: utf-8 -*-
from instagram_production_activation_store import InstagramProductionActivationStore
from instagram_production_activation_service import InstagramProductionActivationService

def register_phase6_4_routes(app,request,json_utf8_response,memory_store):
    def service():return InstagramProductionActivationService(InstagramProductionActivationStore(memory_store))
    def payload():
        b=request.get_json(silent=True) or {};a=str(b.get('actor_id') or '').strip();r=str(b.get('actor_role') or '').strip();n=str(b.get('reason') or '').strip()
        if not a or not r:raise ValueError('INSTAGRAM_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return b,a,r,n
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/production-activation/providers/instagram','phase6_4_instagram_detail',lambda:json_utf8_response({'ok':True,'instagram':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/instagram/evidence','phase6_4_instagram_evidence',lambda:json_utf8_response({'ok':True,'evidence':service().store.evidence()}),methods=['GET'])
    def health():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'health':service().health(credential_ref=str(p.get('credential_ref') or ''),required_permissions=p.get('required_permissions') or [],granted_permissions=p.get('granted_permissions') or [],canary_account_id=str(p.get('canary_account_id') or ''),production_account_id=str(p.get('production_account_id') or ''),linked_page_id=str(p.get('linked_page_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/instagram/health-check','phase6_4_instagram_health',lambda:safe(health),methods=['POST'])
    def verify_account():
        p,a,r,n=payload();s=service();return json_utf8_response({'ok':True,'account':s.verify_account_identity(str(p.get('expected_account_id') or ''),p.get('provider_identity') or {}),'linked_page':s.verify_linked_page(str(p.get('expected_linked_page_id') or ''),p.get('provider_identity') or {})})
    app.add_url_rule('/api/production-activation/providers/instagram/account/verify','phase6_4_instagram_account_verify',lambda:safe(verify_account),methods=['POST'])
    def approve_target():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'target':service().register_canary_target(str(p.get('canary_account_id') or ''),str(p.get('linked_page_id') or ''),a,r,n)})
    app.add_url_rule('/api/production-activation/providers/instagram/canary/target/approve','phase6_4_instagram_target_approve',lambda:safe(approve_target,403),methods=['POST'])
    def canary_request():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'canary':service().request_canary(a,r,n,str(p.get('canary_account_id') or ''),str(p.get('linked_page_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/instagram/canary/request','phase6_4_instagram_canary_request',lambda:safe(canary_request),methods=['POST'])
    def canary_container():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'container':service().create_canary_container(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,payload=p.get('payload') or {},asset=p.get('asset') or {})})
    app.add_url_rule('/api/production-activation/providers/instagram/canary/container','phase6_4_instagram_canary_container',lambda:safe(canary_container),methods=['POST'])
    def canary_execute():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'evidence':service().execute_canary(canary_id=str(p.get('canary_id') or ''),container_id=str(p.get('container_id') or ''),actor_id=a,actor_role=r)})
    app.add_url_rule('/api/production-activation/providers/instagram/canary/execute','phase6_4_instagram_canary_execute',lambda:safe(canary_execute),methods=['POST'])
    def canary_verify():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().verify_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,evidence_refs=p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/instagram/canary/verify','phase6_4_instagram_canary_verify',lambda:safe(canary_verify),methods=['POST'])
    def prod_request():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'promotion':service().request_production(canary_id=str(p.get('canary_id') or ''),production_account_id=str(p.get('production_account_id') or ''),linked_page_id=str(p.get('linked_page_id') or ''),payload_hash=str(p.get('payload_hash') or ''),asset_hash=str(p.get('asset_hash') or ''),requested_by=a,requester_role=r,reason=n)})
    app.add_url_rule('/api/production-activation/providers/instagram/production/request','phase6_4_instagram_prod_request',lambda:safe(prod_request),methods=['POST'])
    def prod_approve():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'approval':service().approve_production(promotion_id=str(p.get('promotion_id') or ''),approved_by=a,approver_role=r,reason=n,requester_id=str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/instagram/production/approve','phase6_4_instagram_prod_approve',lambda:safe(prod_approve,403),methods=['POST'])
    def prod_activate():
        p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().activate_production(promotion_approval_id=str(p.get('promotion_approval_id') or ''),actor_id=a,actor_role=r)})
    app.add_url_rule('/api/production-activation/providers/instagram/production/activate','phase6_4_instagram_prod_activate',lambda:safe(prod_activate,403),methods=['POST'])
    def container_pf():p,a,r,n=payload();return json_utf8_response({'ok':True,'preflight':service().preflight_a(p.get('context') or {})})
    app.add_url_rule('/api/production-activation/providers/instagram/container/preflight','phase6_4_instagram_container_pf',lambda:safe(container_pf),methods=['POST'])
    def publish_pf():p,a,r,n=payload();return json_utf8_response({'ok':True,'preflight':service().preflight_b(p.get('context') or {})})
    app.add_url_rule('/api/production-activation/providers/instagram/publish/preflight','phase6_4_instagram_publish_pf',lambda:safe(publish_pf),methods=['POST'])
    def suspend():p,a,r,n=payload();return json_utf8_response({'ok':True,'provider':service().suspend(a,r,n)})
    app.add_url_rule('/api/production-activation/providers/instagram/suspend','phase6_4_instagram_suspend',lambda:safe(suspend,403),methods=['POST'])
    def reconcile():
        p,a,r,n=payload();kind=str(p.get('kind') or 'PUBLISH').upper();fn=service().container_reconciliation if kind=='CONTAINER' else service().publish_reconciliation;key=str(p.get('container_id') or '') if kind=='CONTAINER' else str(p.get('execution_id') or '');return json_utf8_response({'ok':True,'reconciliation':fn(key,a,r,str(p.get('state') or ''),p.get('evidence') or {})})
    app.add_url_rule('/api/production-activation/providers/instagram/reconcile','phase6_4_instagram_reconcile',lambda:safe(reconcile),methods=['POST'])
