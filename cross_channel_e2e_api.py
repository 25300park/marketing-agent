# -*- coding: utf-8 -*-
from cross_channel_e2e_store import CrossChannelE2EStore
from cross_channel_e2e_service import CrossChannelE2EService

def register_phase6_11_routes(app,request,json_utf8_response,memory_store):
    def service():return CrossChannelE2EService(CrossChannelE2EStore(memory_store))
    def safe(fn,status=409):
        try:return fn()
        except ValueError as e:return json_utf8_response({'ok':False,'error':str(e)},status)
    app.add_url_rule('/api/cross-channel-e2e','phase6_11_e2e',lambda:json_utf8_response({'ok':True,'cross_channel_e2e':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/cross-channel-e2e/latest','phase6_11_latest',lambda:json_utf8_response({'ok':True,'latest':service().latest()}),methods=['GET'])
    app.add_url_rule('/api/cross-channel-e2e/runs/<run_id>','phase6_11_run_read',lambda run_id:json_utf8_response({'ok':True,'run':service().read_model(run_id)}),methods=['GET'])
    app.add_url_rule('/api/cross-channel-e2e/run','phase6_11_run',lambda:json_utf8_response({'ok':True,'run':service().run_full_e2e()}),methods=['POST'])
    app.add_url_rule('/api/cross-channel-e2e/providers/<provider>/run','phase6_11_provider_run',lambda provider:safe(lambda:json_utf8_response({'ok':True,'provider_result':service().run_provider_e2e(provider)})),methods=['POST'])
    app.add_url_rule('/api/cross-channel-e2e/scenarios','phase6_11_scenarios',lambda:json_utf8_response({'ok':True,'scenarios':service().scenarios()}),methods=['GET'])
    app.add_url_rule('/api/cross-channel-e2e/regression','phase6_11_regression',lambda:json_utf8_response({'ok':True,'regression':service().regression()}),methods=['GET'])
