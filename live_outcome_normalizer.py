import hashlib,json
from datetime import datetime,timezone
from src.foundations.live_outcome_contracts import METRICS,SECRET_FIELDS

def normalize_metrics(raw, support=None, provenance='DIRECT_PROVIDER'):
    support=support or set(raw)
    out={}
    for name in METRICS:
        if name not in support:
            out[name]={'value':None,'state':'NOT_SUPPORTED','provenance':provenance}
        elif name not in raw or raw.get(name) is None:
            out[name]={'value':None,'state':'UNAVAILABLE','provenance':provenance}
        else:
            value=raw[name]
            valid=isinstance(value,(int,float)) and not isinstance(value,bool) and value>=0
            out[name]={'value':value if valid else None,'state':'AVAILABLE' if valid else 'INVALID','provenance':provenance}
    return out

def freshness(observed_at, now=None, fresh_seconds=21600, aging_seconds=86400):
    now=now or datetime.now(timezone.utc)
    dt=datetime.fromisoformat(observed_at.replace('Z','+00:00'))
    age=max(0,(now-dt).total_seconds())
    return 'FRESH' if age<fresh_seconds else ('AGING' if age<aging_seconds else 'STALE')

def fingerprint(provider, provider_object_id, window_start, window_end, source_reference):
    s='|'.join(map(str,(provider,provider_object_id,window_start,window_end,source_reference)))
    return hashlib.sha256(s.encode()).hexdigest()

def secret_safe(value):
    text=json.dumps(value,sort_keys=True).lower()
    return not any(k in text for k in SECRET_FIELDS)
