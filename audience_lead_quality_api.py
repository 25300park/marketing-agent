from audience_lead_quality_store import AudienceLeadQualityStore
from audience_lead_quality_service import AudienceLeadQualityService


def register_phase7_7_routes(app, request, json_utf8_response, memory_store):
    store=AudienceLeadQualityStore(); svc=AudienceLeadQualityService(store)

    @app.get('/api/lead-quality')
    def phase7_7_root(): return json_utf8_response({'ok':True,'version':svc.version,'read_model':svc.read_model()})
    @app.get('/api/lead-quality/sources')
    def phase7_7_sources(): return json_utf8_response({'ok':True,'items':store.quality_records()})
    @app.get('/api/lead-quality/segments')
    def phase7_7_segments(): return json_utf8_response({'ok':True,'items':store.segments()})
    @app.get('/api/lead-quality/patterns')
    def phase7_7_patterns(): return json_utf8_response({'ok':True,'items':store.learnings()})
    @app.get('/api/lead-quality/conflicts')
    def phase7_7_conflicts(): return json_utf8_response({'ok':True,'items':store.conflicts()})
    @app.get('/api/lead-quality/providers/<provider>')
    def phase7_7_provider(provider): return json_utf8_response({'ok':True,'items':[x for x in store.quality_records() if x.get('source_provider')==str(provider).upper()]})
    @app.get('/api/lead-quality/campaigns/<campaign_id>')
    def phase7_7_campaign(campaign_id): return json_utf8_response({'ok':True,'items':[x for x in store.quality_records() if x.get('campaign_id')==campaign_id]})
    @app.get('/api/lead-quality/content/<content_id>')
    def phase7_7_content(content_id): return json_utf8_response({'ok':True,'items':[x for x in store.quality_records() if x.get('content_id')==content_id]})
    @app.post('/api/lead-quality/evaluate')
    def phase7_7_evaluate():
        p=request.get_json(silent=True) or {}; return json_utf8_response({'ok':True,'quality':svc.evaluate(p),'segment':svc.segment_snapshot(p)})
    @app.post('/api/lead-quality/extract')
    def phase7_7_extract():
        p=request.get_json(silent=True) or {}; result=svc.preview_learning(p.get('evidence') or [],p.get('pattern_type'),p.get('metric') or 'qualification_rate'); return json_utf8_response({'ok':True,'result':svc.store_learning(result)})
    @app.get('/api/lead-quality/evidence')
    def phase7_7_evidence(): return json_utf8_response({'ok':True,'items':store.evidence()})
    @app.get('/api/lead-quality/history')
    def phase7_7_history(): return json_utf8_response({'ok':True,'items':store.history()})
