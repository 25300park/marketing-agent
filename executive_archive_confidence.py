CONFIDENCE_VERSION = "EXECUTIVE_ARCHIVE_CONFIDENCE/v1"

def calculate_archive_confidence(*, evidence_quality, lineage_status, knowledge_validation):
    if lineage_status!="VALID" or knowledge_validation in ("BLOCKED","UNKNOWN"):
        return 0.0
    eq={"HIGH":.95,"MEDIUM":.75,"LOW":.50,"UNKNOWN":0.0}.get(str(evidence_quality).upper(),0.0)
    if knowledge_validation=="DEGRADED":
        eq*=.8
    return round(eq,6)
