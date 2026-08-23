def classify_partial_result(*,output_present,output_complete,evidence_complete):
    partial=bool(output_present) and (not output_complete or not evidence_complete)
    return {"partial":partial,"reason":"OUTPUT_INCOMPLETE" if output_present and not output_complete else "EVIDENCE_INCOMPLETE" if output_present and not evidence_complete else None}
