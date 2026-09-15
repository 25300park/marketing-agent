from copy import deepcopy
def build_qa_read_model(rows):
    data=deepcopy(rows or [])
    return {"qa_gates":data,"summary":{"total":len(data),"pass":sum(1 for x in data if str(x.get("qa_state") or "").upper()=="PASS"),"fail":sum(1 for x in data if str(x.get("qa_state") or "").upper()=="FAIL")},"mode":"READ_ONLY_QA_GATE"}
