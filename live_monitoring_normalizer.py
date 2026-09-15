# -*- coding: utf-8 -*-
from src.foundations.live_monitoring_contracts import DELIVERY_STATES,VISIBILITY_STATES

def _n(v): return str(v or '').strip().upper().replace('-','_').replace(' ','_')
def normalize_delivery_state(v):
    x=_n(v); m={'OK':'DELIVERED','SENT':'DELIVERED','SEND_TO_USER_INBOX':'INBOX_READY','PUBLISH_COMPLETE':'PUBLISHED','PROCESSING_UPLOAD':'PROCESSING','PROCESSING_DOWNLOAD':'PROCESSING','SUCCESS':'VERIFIED','ERROR':'FAILED','TIMEOUT':'UNKNOWN'}; x=m.get(x,x); return x if x in DELIVERY_STATES else 'UNKNOWN'
def normalize_visibility_state(v):
    x=_n(v); m={'SELF_ONLY':'PRIVATE','PUBLIC_TO_EVERYONE':'PUBLIC','VISIBLE':'PUBLIC','HIDDEN':'PRIVATE'}; x=m.get(x,x); return x if x in VISIBILITY_STATES else 'UNKNOWN'
