SCENARIO_ACCURACY_VERSION = "EXECUTIVE_SCENARIO_ACCURACY/v1"

def evaluate_scenario_accuracy(*, projected_impacts, actual_impacts):
    projected = {str(x["kpi_id"]): x.get("projected") for x in projected_impacts or []}
    actual = {str(x["kpi_id"]): x.get("actual") for x in actual_impacts or []}
    keys = sorted(set(projected) | set(actual))
    if not keys:
        return {"accuracy_score":0.0,"coverage":0}
    valid = 0
    errors = []
    for k in keys:
        p, a = projected.get(k), actual.get(k)
        if p is None or a is None:
            continue
        valid += 1
        denom = max(abs(p), 1e-9)
        errors.append(min(1.0, abs(a-p)/denom))
    if valid == 0:
        return {"accuracy_score":0.0,"coverage":0}
    score = round(1.0 - sum(errors)/valid, 6)
    return {"accuracy_score":max(0.0,score),"coverage":valid}
