from src.foundations.runtime_parameter_contracts import validate_runtime_parameters
r=validate_runtime_parameters({"topic":"x","mode":"MOCK"})
assert r["parameters_valid"] is True
print("P101_TASK_07_PARAMETERS = PASS")