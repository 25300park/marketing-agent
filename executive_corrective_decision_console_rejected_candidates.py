def build_rejected_corrective_candidate_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("candidate_id","")))
    return rows
