from phase7_final_gate_store import Phase7FinalGateStore
from phase7_final_gate_service import Phase7FinalGateService

def register_phase7_12_routes(app,request,json_utf8_response,memory_store):
    store=Phase7FinalGateStore(); svc=Phase7FinalGateService(store)
    @app.get('/api/phase7-final-gate')
    def p712_root(): return json_utf8_response({'ok':True,'version':svc.version,'items':store.all_runs()})
    @app.get('/api/phase7-final-gate/latest')
    def p712_latest():
        items=store.all_runs(); return json_utf8_response({'ok':True,'gate':items[-1] if items else None})
    @app.get('/api/phase7-final-gate/history')
    def p712_history(): return json_utf8_response({'ok':True,'items':store.all_runs()})
    @app.post('/api/phase7-final-gate/evaluate')
    def p712_eval(): return json_utf8_response({'ok':True,'gate':svc.evaluate()})
    @app.get('/api/phase7-final-gate/<gate_id>')
    def p712_get(gate_id): return json_utf8_response({'ok':True,'gate':store.get(gate_id)})
    @app.get('/api/phase7-final-gate/<gate_id>/evidence')
    def p712_evidence(gate_id): return json_utf8_response({'ok':True,'items':store.rows('phase7_final_gate_evidence',gate_id)})
    @app.get('/api/phase7-final-gate/<gate_id>/domains')
    def p712_domains(gate_id): return json_utf8_response({'ok':True,'items':store.rows('phase7_final_gate_domains',gate_id)})
    @app.get('/api/phase7-final-gate/<gate_id>/providers')
    def p712_providers(gate_id): return json_utf8_response({'ok':True,'items':store.rows('phase7_final_gate_providers',gate_id)})
    @app.get('/api/phase7-final-gate/<gate_id>/findings')
    def p712_findings(gate_id): return json_utf8_response({'ok':True,'items':store.rows('phase7_final_gate_findings',gate_id)})
