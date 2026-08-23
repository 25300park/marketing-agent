def compare_advisories(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(int(x.get("priority") or 9999),-float(x.get("confidence") or 0),str(x.get("advisory_id",""))))
    return rows
