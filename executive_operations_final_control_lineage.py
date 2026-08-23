from copy import deepcopy
def validate_phase9_lineage(records):
    rows=[deepcopy(x) for x in (records or [])]
    ids={str(x.get("record_id")) for x in rows if x.get("record_id")}
    valid=True
    for x in rows[1:]:
        p=str(x.get("parent_id") or "")
        if p and p not in ids:
            valid=False
    return {"records":rows,"lineage_state":"VALID" if valid else "BLOCKED"}
