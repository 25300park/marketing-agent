from copy import deepcopy
def build_reconciliation_view(*,execution_id,expected,actual,variance):
    return {"execution_id":str(execution_id),"expected":deepcopy(expected or {}),"actual":deepcopy(actual or {}),"variance":deepcopy(variance or {}),"read_only":True,"auto_reconciliation":False}
