# -*- coding: utf-8 -*-
import sqlite3,json,time,uuid
class _AutoClosingConnection(sqlite3.Connection):
    def __enter__(self): return self
    def __exit__(self,*args):
        try:self.commit()
        finally:self.close()
class ProductionPromotionStore:
    def __init__(self,path):
        self.path=str(path);self._init()
    def _conn(self):
        c=sqlite3.connect(self.path,factory=_AutoClosingConnection);c.row_factory=sqlite3.Row;return c
    def _init(self):
        with self._conn() as c:
            c.execute('CREATE TABLE IF NOT EXISTS promotion_events (id TEXT PRIMARY KEY, provider TEXT, kind TEXT, event TEXT, created_at REAL, data TEXT)')
    def append(self,provider,kind,event,**data):
        row={'event_id':'PPE-'+uuid.uuid4().hex,'provider':str(provider or '').upper(),'kind':kind,'event':event,'created_at':time.time(),**data}
        with self._conn() as c:c.execute('INSERT INTO promotion_events VALUES (?,?,?,?,?,?)',(row['event_id'],row['provider'],kind,event,row['created_at'],json.dumps(row,ensure_ascii=False,sort_keys=True)))
        return row
    def evidence(self,provider=None,kind=None):
        q='SELECT data FROM promotion_events';args=[];w=[]
        if provider:w.append('provider=?');args.append(str(provider).upper())
        if kind:w.append('kind=?');args.append(kind)
        if w:q+=' WHERE '+' AND '.join(w)
        q+=' ORDER BY created_at,id'
        with self._conn() as c:return [json.loads(r['data']) for r in c.execute(q,args).fetchall()]
    def get_canary_evidence(self,eid):return next((x for x in self.evidence(kind='CANARY_EVIDENCE') if x.get('canary_evidence_id')==eid),None)
    def get_request(self,rid):return next((x for x in reversed(self.evidence(kind='REQUEST')) if x.get('promotion_request_id')==rid),None)
    def get_approval(self,aid):return next((x for x in reversed(self.evidence(kind='APPROVAL')) if x.get('promotion_approval_id')==aid),None)
    def active_approvals(self,provider):
        latest={}
        for x in self.evidence(provider=provider,kind='APPROVAL'):latest[x.get('promotion_approval_id')]=x
        return [x for x in latest.values() if x.get('status')=='APPROVED']
