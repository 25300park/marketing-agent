def classify_execution_failure(*,status,applied_steps,total_steps):
    s=str(status).upper()
    if s=="SUCCEEDED": c="SUCCEEDED"
    elif int(applied_steps or 0)>0 and int(applied_steps or 0)<int(total_steps or 0): c="PARTIAL"
    elif s=="FAILED": c="FAILED"
    else: c=s
    return {"classification":c}
