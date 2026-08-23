from experiment_store import ExperimentStore
from experiment_service import ExperimentService

def register_phase7_3_routes(app, request, json_utf8_response, memory_store):
    svc=ExperimentService(ExperimentStore('experiments.db'))
    @app.route('/api/experiments',methods=['GET'])
    def experiments_list(): return json_utf8_response({'ok':True,'items':svc.registry()})
    @app.route('/api/experiments/<experiment_id>',methods=['GET'])
    def experiment_detail(experiment_id): return json_utf8_response({'ok':True,'item':svc.read_model(experiment_id)})
    @app.route('/api/experiments/<experiment_id>/evaluate',methods=['POST'])
    def experiment_evaluate(experiment_id):
        p=request.get_json(silent=True) or {}; return json_utf8_response(svc.evaluate(experiment_id,p.get('data') or {},p.get('attribution_quality') or {},p.get('elapsed_hours',0),p.get('data_quality','COMPLETE')))
    @app.route('/api/experiments/<experiment_id>/result',methods=['GET'])
    def experiment_result(experiment_id): return json_utf8_response({'ok':True,'result':svc.read_model(experiment_id).get('result')})
    @app.route('/api/experiments/<experiment_id>/evidence',methods=['GET'])
    def experiment_evidence(experiment_id): return json_utf8_response({'ok':True,'evidence':svc.phase7_4_handoff(experiment_id)})
    @app.route('/api/experiments/<experiment_id>/history',methods=['GET'])
    def experiment_history(experiment_id): return json_utf8_response({'ok':True,'history':svc.read_model(experiment_id).get('history')})
