from pathlib import Path

def register_phase7_2_routes(app, request, json_utf8_response, memory_store):
    from attribution_store import AttributionStore
    from attribution_service import AttributionService
    service=AttributionService(AttributionStore(Path(__file__).with_name('attribution.db')))
    def body(): return request.get_json(silent=True) or {}
    app.add_url_rule('/api/attribution','p72_attribution',lambda:json_utf8_response(service.read_model()),methods=['GET'])
    app.add_url_rule('/api/attribution/latest','p72_latest',lambda:json_utf8_response({'latest':service.store.attributions()[-1:] }),methods=['GET'])
    app.add_url_rule('/api/attribution/evaluate','p72_evaluate',lambda:json_utf8_response(service.evaluate(body().get('conversion') or {},body().get('touchpoints') or [],body().get('direct_reference'),body().get('source_claims'))),methods=['POST'])
    app.add_url_rule('/api/attribution/review','p72_review',lambda:json_utf8_response(service.review(body().get('attribution_id'),body().get('action'),body().get('reviewer'),body().get('replacement'))),methods=['POST'])
    app.add_url_rule('/api/attribution/conversions','p72_conversions',lambda:json_utf8_response({'attributions':service.store.attributions()}),methods=['GET'])
    app.add_url_rule('/api/attribution/conflicts','p72_conflicts',lambda:json_utf8_response({'items':[x for x in service.store.attributions() if x.get('evidence_quality')=='CONFLICTED']}),methods=['GET'])
    app.add_url_rule('/api/attribution/unknown','p72_unknown',lambda:json_utf8_response({'items':[x for x in service.store.attributions() if x.get('model')=='UNKNOWN']}),methods=['GET'])
    app.add_url_rule('/api/attribution/providers/<provider>','p72_provider',lambda provider:json_utf8_response({'items':[x for x in service.store.attributions() if (x.get('provider') or '').upper()==provider.upper()]}),methods=['GET'])
    app.add_url_rule('/api/attribution/campaigns/<campaign_id>','p72_campaign',lambda campaign_id:json_utf8_response({'items':[x for x in service.store.attributions() if x.get('campaign_id')==campaign_id]}),methods=['GET'])
    app.add_url_rule('/api/attribution/content/<content_id>','p72_content',lambda content_id:json_utf8_response({'items':[x for x in service.store.attributions() if x.get('content_id')==content_id]}),methods=['GET'])
