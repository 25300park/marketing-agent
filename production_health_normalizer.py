# -*- coding: utf-8 -*-
from src.foundations.production_health_contracts import *
def _n(v): return str(v or '').strip().upper().replace('-','_').replace(' ','_')
def normalize_credential_health(v):
    x=_n(v); m={'OK':'HEALTHY','VALID':'HEALTHY','TOKEN_EXPIRED':'EXPIRED','UNAUTHORIZED':'AUTH_FAILURE','MISSING_SCOPE':'INSUFFICIENT_SCOPE'}; x=m.get(x,x); return x if x in CREDENTIAL_HEALTH_STATES else 'UNKNOWN'
def normalize_provider_health(v):
    x=_n(v); m={'OK':'HEALTHY','200':'HEALTHY','429':'RATE_LIMITED','RATE_LIMIT':'RATE_LIMITED','QUOTA_EXCEEDED':'QUOTA_LIMITED','5XX':'UNAVAILABLE'}; x=m.get(x,x); return x if x in PROVIDER_HEALTH_STATES else 'UNKNOWN'
def normalize_identity_health(v):
    x=_n(v); m={'OK':'VALID','VERIFIED':'VALID','IDENTITY_DRIFT':'DRIFTED'}; x=m.get(x,x); return x if x in IDENTITY_HEALTH_STATES else 'UNVERIFIED'
def normalize_capability_health(v):
    x=_n(v); m={'OK':'AVAILABLE','ENABLED':'AVAILABLE','DENIED':'UNAVAILABLE'}; x=m.get(x,x); return x if x in CAPABILITY_HEALTH_STATES else 'UNKNOWN'
