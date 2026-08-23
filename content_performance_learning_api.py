from content_performance_learning_store import ContentPerformanceLearningStore
from content_performance_learning_service import ContentPerformanceLearningService


def register_phase7_6_routes(app, request, json_utf8_response, memory_store):
    store=ContentPerformanceLearningStore()
    svc=ContentPerformanceLearningService(store)

    @app.get('/api/content-learning')
    def phase7_6_root(): return json_utf8_response({'ok':True,'version':svc.version,'read_model':svc.read_model()})
    @app.get('/api/content-learning/contents')
    def phase7_6_contents(): return json_utf8_response({'ok':True,'items':store.performances()})
    @app.get('/api/content-learning/features')
    def phase7_6_features(): return json_utf8_response({'ok':True,'items':store.features()})
    @app.get('/api/content-learning/patterns')
    def phase7_6_patterns(): return json_utf8_response({'ok':True,'items':store.learnings()})
    @app.get('/api/content-learning/conflicts')
    def phase7_6_conflicts(): return json_utf8_response({'ok':True,'items':store.conflicts()})
    @app.get('/api/content-learning/content/<content_id>')
    def phase7_6_content(content_id): return json_utf8_response({'ok':True,'items':[x for x in store.performances() if x.get('content_id')==content_id]})
    @app.post('/api/content-learning/evaluate')
    def phase7_6_evaluate(): return json_utf8_response({'ok':True,'result':svc.evaluate_content(request.get_json(silent=True) or {})})
    @app.post('/api/content-learning/extract')
    def phase7_6_extract():
        p=request.get_json(silent=True) or {}; result=svc.preview_learning(p.get('evidence') or [],p.get('feature_type'),p.get('feature_value'),p.get('objective')); return json_utf8_response({'ok':True,'result':svc.store_learning(result)})
    @app.get('/api/content-learning/evidence')
    def phase7_6_evidence(): return json_utf8_response({'ok':True,'items':store.evidence()})
    @app.get('/api/content-learning/history')
    def phase7_6_history(): return json_utf8_response({'ok':True,'items':store.history()})
