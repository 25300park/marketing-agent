def classify_qa_state(*,score,blocking_findings,evidence_complete,integrity_valid,service_available):
    if not service_available or not evidence_complete or not integrity_valid:
        state="BLOCKED"
    elif blocking_findings:
        state="FAIL"
    else:
        state="PASS"
    return {"qa_state":state,"score":score}
