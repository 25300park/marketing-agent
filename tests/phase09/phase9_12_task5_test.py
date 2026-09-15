from executive_execution_authorization_parameters import confirm_authorized_parameters
r=confirm_authorized_parameters({"campaign_id":"campaign_001","mode":"PAUSE"},confirmed=True)
assert r["parameters_confirmed"] is True and r["parameters"]["mode"]=="PAUSE"
print("P912_TASK_05_PARAMETERS = PASS")