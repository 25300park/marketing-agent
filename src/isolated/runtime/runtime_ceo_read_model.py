from copy import deepcopy
def build_ceo_approval_read_model(rows):
    data=deepcopy(rows or [])
    return {"ceo_approvals":data,"summary":{"total":len(data),"approved":sum(1 for x in data if str(x.get("ceo_state") or "").upper()=="APPROVED"),"rejected":sum(1 for x in data if str(x.get("ceo_state") or "").upper()=="REJECTED")},"mode":"READ_ONLY_CEO_APPROVAL"}
