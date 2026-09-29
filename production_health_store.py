# -*- coding: utf-8 -*-
import sqlite3,json,uuid,time
from pathlib import Path
from database_sql import open_store_connection
class _AutoClosingConnection(sqlite3.Connection):
    def __enter__(self): return self
    def __exit__(self,*args):
        try:self.commit()
        finally:self.close()
class ProductionHealthStore:
    def __init__(self,base_store_or_path):
        self.base_store=base_store_or_path if not isinstance(base_store_or_path,(str,Path)) else None
        self.db_path=str(base_store_or_path if isinstance(base_store_or_path,(str,Path)) else getattr(base_store_or_path,'db_path','production_health.db'));self._init()
    def _connect(self): return open_store_connection(self.db_path, factory=_AutoClosingConnection)
    def _init(self):
        with self._connect() as c:c.execute('CREATE TABLE IF NOT EXISTS production_health_evidence (seq INTEGER PRIMARY KEY AUTOINCREMENT,evidence_id TEXT UNIQUE,provider TEXT,kind TEXT,status TEXT,created_at REAL,payload TEXT)')
    def append(self,provider,kind,status='',**fields):
        row={'evidence_id':'PHE-'+uuid.uuid4().hex,'provider':str(provider or '').upper(),'kind':kind,'status':status,'created_at':time.time(),**fields}
        with self._connect() as c:c.execute('INSERT INTO production_health_evidence(evidence_id,provider,kind,status,created_at,payload) VALUES(?,?,?,?,?,?)',(row['evidence_id'],row['provider'],kind,status,row['created_at'],json.dumps(row,ensure_ascii=False,sort_keys=True)))
        return row
    def latest(self,provider,kind):
        with self._connect() as c:r=c.execute('SELECT payload FROM production_health_evidence WHERE provider=? AND kind=? ORDER BY seq DESC LIMIT 1',(str(provider).upper(),kind)).fetchone()
        return json.loads(r[0]) if r else None
    def evidence(self,provider=None):
        q='SELECT payload FROM production_health_evidence';a=()
        if provider:q+=' WHERE provider=?';a=(str(provider).upper(),)
        q+=' ORDER BY seq'
        with self._connect() as c:rows=c.execute(q,a).fetchall()
        return [json.loads(r[0]) for r in rows]
    def audit(self,provider,event,**payload):return self.append(provider,'AUDIT',status=event,event=event,safe_payload=payload)
    def close(self):return None
