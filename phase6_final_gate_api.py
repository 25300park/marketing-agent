# -*- coding: utf-8 -*-
from phase6_final_gate_store import Phase6FinalGateStore
from phase6_final_gate_service import Phase6FinalGateService

def register_phase6_12_routes(app,request,json_utf8_response,memory_store):
    def service():return Phase6FinalGateService(Phase6FinalGateStore(memory_store))
    app.add_url_rule('/api/phase6-final-gate','phase6_12_gate',lambda:json_utf8_response({'ok':True,'phase6_final_gate':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/phase6-final-gate/latest','phase6_12_latest',lambda:json_utf8_response({'ok':True,'latest':service().store.latest()}),methods=['GET'])
    app.add_url_rule('/api/phase6-final-gate/history','phase6_12_history',lambda:json_utf8_response({'ok':True,'history':service().store.history()}),methods=['GET'])
    app.add_url_rule('/api/phase6-final-gate/evaluate','phase6_12_evaluate',lambda:json_utf8_response({'ok':True,'result':service().evaluate(request.get_json(silent=True) or {})}),methods=['POST'])
    app.add_url_rule('/api/phase6-final-gate/providers','phase6_12_providers',lambda:json_utf8_response({'ok':True,'providers':service().providers()}),methods=['GET'])
    app.add_url_rule('/api/phase6-final-gate/blockers','phase6_12_blockers',lambda:json_utf8_response({'ok':True,'blockers':service().blockers()}),methods=['GET'])
    app.add_url_rule('/api/phase6-final-gate/evidence','phase6_12_evidence',lambda:json_utf8_response({'ok':True,'evidence':service().evidence()}),methods=['GET'])
