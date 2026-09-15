def verify_runtime_smoke(*,request_creation,agent_resolution,execution_context,result_capture,qa_boundary,ceo_boundary,publisher_boundary,external_publish_called):
    ok=all((request_creation,agent_resolution,execution_context,result_capture,qa_boundary,ceo_boundary,publisher_boundary)) and external_publish_called is False
    return {"smoke_state":"PASS" if ok else "BLOCKED","external_publish_called":bool(external_publish_called)}
