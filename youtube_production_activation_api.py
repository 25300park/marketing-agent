# -*- coding: utf-8 -*-
from youtube_production_activation_store import YouTubeProductionActivationStore
from youtube_production_activation_service import YouTubeProductionActivationService

def register_phase6_6_routes(app,request,json_utf8_response,memory_store):
    def service():return YouTubeProductionActivationService(YouTubeProductionActivationStore(memory_store))
    def body():
        p=request.get_json(silent=True) or {};a=str(p.get('actor_id') or '').strip();r=str(p.get('actor_role') or '').strip();n=str(p.get('reason') or '').strip()
        if not a or not r:raise ValueError('YOUTUBE_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return p,a,r,n
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/production-activation/providers/youtube','phase6_6_youtube_detail',lambda:json_utf8_response({'ok':True,'youtube':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/youtube/evidence','phase6_6_youtube_evidence',lambda:json_utf8_response({'ok':True,'evidence':service().store.evidence()}),methods=['GET'])
    def health():
        p,a,r,n=body();return json_utf8_response({'ok':True,'health':service().health(credential_ref=str(p.get('credential_ref') or ''),production_channel_id=str(p.get('production_channel_id') or ''),upload_scope_granted=bool(p.get('upload_scope_granted')),quota_available=bool(p.get('quota_available',True)))})
    app.add_url_rule('/api/production-activation/providers/youtube/health-check','phase6_6_youtube_health',lambda:safe(health),methods=['POST'])
    def channel_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'channel':service().verify_channel_identity(str(p.get('expected_channel_id') or ''),p.get('provider_identity') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/channel/verify','phase6_6_youtube_channel_verify',lambda:safe(channel_verify),methods=['POST'])
    def capability_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'capability':service().verify_upload_capability(p.get('capability') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/capability/verify','phase6_6_youtube_capability_verify',lambda:safe(capability_verify),methods=['POST'])
    def target_approve():p,a,r,n=body();return json_utf8_response({'ok':True,'target':service().register_canary_target(str(p.get('channel_id') or ''),a,r,n)})
    app.add_url_rule('/api/production-activation/providers/youtube/canary/target/approve','phase6_6_youtube_target_approve',lambda:safe(target_approve,403),methods=['POST'])
    def canary_request():p,a,r,n=body();return json_utf8_response({'ok':True,'canary':service().request_canary(a,r,n,str(p.get('channel_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/youtube/canary/request','phase6_6_youtube_canary_request',lambda:safe(canary_request),methods=['POST'])
    def canary_upload():p,a,r,n=body();return json_utf8_response({'ok':True,'evidence':service().upload_canary(canary_id=str(p.get('canary_id') or ''),actor_id=a,actor_role=r,metadata=p.get('metadata') or {},asset=p.get('asset') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/canary/upload','phase6_6_youtube_canary_upload',lambda:safe(canary_upload),methods=['POST'])
    def canary_verify():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().verify_canary(str(p.get('canary_id') or ''),a,r,p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/youtube/canary/verify','phase6_6_youtube_canary_verify',lambda:safe(canary_verify),methods=['POST'])
    def prod_request():p,a,r,n=body();return json_utf8_response({'ok':True,'promotion':service().request_production(canary_id=str(p.get('canary_id') or ''),production_channel_id=str(p.get('production_channel_id') or ''),payload_hash=str(p.get('payload_hash') or ''),asset_hash=str(p.get('asset_hash') or ''),visibility_policy=str(p.get('visibility_policy') or ''),requested_by=a,requester_role=r,reason=n)})
    app.add_url_rule('/api/production-activation/providers/youtube/production/request','phase6_6_youtube_prod_request',lambda:safe(prod_request),methods=['POST'])
    def prod_approve():p,a,r,n=body();return json_utf8_response({'ok':True,'approval':service().approve_production(str(p.get('promotion_id') or ''),a,r,n,str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/youtube/production/approve','phase6_6_youtube_prod_approve',lambda:safe(prod_approve,403),methods=['POST'])
    def prod_activate():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().activate_production(str(p.get('promotion_approval_id') or ''),a,r)})
    app.add_url_rule('/api/production-activation/providers/youtube/production/activate','phase6_6_youtube_prod_activate',lambda:safe(prod_activate,403),methods=['POST'])
    def upload_preflight():p,a,r,n=body();return json_utf8_response({'ok':True,'preflight':service().preflight_upload(p.get('context') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/upload/preflight','phase6_6_youtube_upload_preflight',lambda:safe(upload_preflight),methods=['POST'])
    def visibility_preflight():p,a,r,n=body();return json_utf8_response({'ok':True,'preflight':service().preflight_visibility(p.get('context') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/visibility/preflight','phase6_6_youtube_visibility_preflight',lambda:safe(visibility_preflight),methods=['POST'])
    def suspend():p,a,r,n=body();return json_utf8_response({'ok':True,'provider':service().suspend(a,r,n)})
    app.add_url_rule('/api/production-activation/providers/youtube/suspend','phase6_6_youtube_suspend',lambda:safe(suspend,403),methods=['POST'])
    def reconcile():p,a,r,n=body();return json_utf8_response({'ok':True,'reconciliation':service().reconcile(str(p.get('execution_id') or ''),a,r,str(p.get('state') or ''),p.get('evidence') or {})})
    app.add_url_rule('/api/production-activation/providers/youtube/reconcile','phase6_6_youtube_reconcile',lambda:safe(reconcile),methods=['POST'])
