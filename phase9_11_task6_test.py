from executive_execution_preparation_parameters import prepare_execution_parameters
r=prepare_execution_parameters({"campaign_id":"campaign_001","mode":"PAUSE"})
assert r["parameters"]["mode"]=="PAUSE" and r["validated"] is True
print("P911_TASK_06_PARAMETERS = PASS")