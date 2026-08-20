# -*- coding: utf-8 -*-
import hashlib,json,time

def binding_hash(binding):
    canonical=json.dumps(binding or {},sort_keys=True,separators=(',',':'),ensure_ascii=False)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

def approval_freshness(approved_at,expires_at,now=None):
    now=time.time() if now is None else float(now)
    if float(expires_at or 0)<=now:return 'APPROVAL_EXPIRED'
    lifetime=max(float(expires_at)-float(approved_at or now),1.0)
    remaining=float(expires_at)-now
    return 'APPROVAL_AGING' if remaining<=lifetime*0.25 else 'APPROVAL_FRESH'
