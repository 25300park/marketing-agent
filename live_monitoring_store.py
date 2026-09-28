from database_sql import open_store_connection
# -*- coding: utf-8 -*-
import sqlite3,time,uuid,json
class _AutoClosingConnection:
    def __init__(self,path): self._c=open_store_connection(path)
    def __enter__(self): return self._c
    def __exit__(self,*a): self._c.commit(); self._c.close()
class LiveMonitoringStore:
    def __init__(self,path): self.path=str(path); self._init()
    def _conn(self): return _AutoClosingConnection(self.path)
    def _init(self):
        with self._conn() as c:
            c.execute('CREATE TABLE IF NOT EXISTS live_evidence(id TEXT PRIMARY KEY, provider TEXT, execution_id TEXT, kind TEXT, event TEXT, payload TEXT, created_at REAL)')
    def append(self,provider,execution_id,kind,event='',**payload):
        row={'evidence_id':'LME-'+uuid.uuid4().hex,'provider':str(provider),'execution_id':str(execution_id),'kind':str(kind),'event':str(event),'created_at':time.time(),**payload}
        with self._conn() as c:c.execute('INSERT INTO live_evidence VALUES(?,?,?,?,?,?,?)',(row['evidence_id'],row['provider'],row['execution_id'],row['kind'],row['event'],json.dumps(row,ensure_ascii=False,sort_keys=True),row['created_at']))
        return row
    def evidence(self,provider=None,execution_id=None):
        q='SELECT payload FROM live_evidence WHERE 1=1';a=[]
        if provider:q+=' AND provider=?';a.append(str(provider))
        if execution_id:q+=' AND execution_id=?';a.append(str(execution_id))
        q+=' ORDER BY created_at,id'
        with self._conn() as c: rows=c.execute(q,a).fetchall()
        return [json.loads(r[0]) for r in rows]
    def latest(self,execution_id,kind=None):
        rows=self.evidence(execution_id=execution_id)
        if kind: rows=[x for x in rows if x.get('kind')==kind]
        return rows[-1] if rows else None
