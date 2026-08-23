from copy import deepcopy
def build_publish_preparation_read_model(rows):
    data=deepcopy(rows or [])
    return {"publish_preparations":data,"summary":{"total":len(data),"prepared":sum(1 for x in data if x.get("preconditions_valid") is True),"blocked":sum(1 for x in data if x.get("preconditions_valid") is False)},"mode":"READ_ONLY_PUBLISH_PREPARATION"}
