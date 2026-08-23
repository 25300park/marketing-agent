VARIANCE_REVIEW_VERSION = "EXECUTIVE_MATERIAL_VARIANCE_REVIEW/v1"

def review_material_variance(items):
    rows=list(items or [])
    negative=sum(1 for x in rows if str(x.get("variance_class") or "").upper()=="MATERIAL_NEGATIVE")
    positive=sum(1 for x in rows if str(x.get("variance_class") or "").upper()=="MATERIAL_POSITIVE")
    if negative >= 2:
        state="ESCALATION_REQUIRED"
    elif negative == 1:
        state="REVIEW_REQUIRED"
    else:
        state="CLEAR"
    return {"variance_state":state,"material_negative_count":negative,"material_positive_count":positive,"total_count":len(rows)}
