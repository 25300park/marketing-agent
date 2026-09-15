def build_phase9_inventory(statuses):
    s={str(k):bool(v) for k,v in (statuses or {}).items()}
    required=[str(i) for i in range(1,19)]
    complete=all(s.get(k) is True for k in required)
    return {"phase_count":len(required),"statuses":s,"complete":complete}
