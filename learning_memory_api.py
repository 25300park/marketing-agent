from learning_memory_store import LearningMemoryStore
from learning_memory_service import LearningMemoryService

def register_phase7_4_routes(app, request, json_utf8_response, memory_store):
    svc=LearningMemoryService(LearningMemoryStore('learning_memory.db'))
    def body():
        try: return request.get_json(silent=True) or {}
        except Exception: return {}
    @app.get('/api/learning-memory')
    def p74_list(): return json_utf8_response({'ok':True,'items':svc.phase7_5_handoff()['validated_learning']})
    @app.get('/api/learning-memory/<learning_id>')
    def p74_get(learning_id): return json_utf8_response({'ok':True,'data':svc.read_model(learning_id)})
    @app.post('/api/learning-memory/extract')
    def p74_extract():
        d=body(); return json_utf8_response(svc.extract_candidate(d.get('evidence') or [],d.get('pattern_type'),d.get('scope') or {}))
    @app.post('/api/learning-memory/<learning_id>/validate')
    def p74_validate(learning_id): return json_utf8_response(svc.validate(learning_id,body().get('actor','human')))
    @app.post('/api/learning-memory/<learning_id>/reject')
    def p74_reject(learning_id):
        d=body(); return json_utf8_response(svc.reject(learning_id,d.get('actor','human'),d.get('reason','REJECTED')))
    @app.post('/api/learning-memory/<learning_id>/revalidate')
    def p74_revalidate(learning_id):
        d=body(); return json_utf8_response(svc.revalidate(learning_id,d.get('evidence') or [],d.get('actor','human')))
    @app.get('/api/learning-memory/candidates')
    def p74_candidates(): return json_utf8_response({'ok':True,'items':[x for x in svc.store.learning_records() if x.get('status')=='CANDIDATE']})
    @app.get('/api/learning-memory/active')
    def p74_active(): return json_utf8_response({'ok':True,'items':[x for x in svc.store.learning_records() if x.get('status') in ('VALIDATED','ACTIVE')]})
    @app.get('/api/learning-memory/conflicts')
    def p74_conflicts(): return json_utf8_response({'ok':True,'items':svc.store.conflicts()})
    @app.get('/api/learning-memory/expired')
    def p74_expired(): return json_utf8_response({'ok':True,'items':[x for x in svc.store.learning_records() if svc.freshness(x)=='EXPIRED']})
    @app.get('/api/learning-memory/evidence')
    def p74_evidence(): return json_utf8_response({'ok':True,'items':svc.store.evidence()})
    @app.get('/api/learning-memory/history')
    def p74_history(): return json_utf8_response({'ok':True,'items':svc.store.events()})
