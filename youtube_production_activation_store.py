# -*- coding: utf-8 -*-
import sqlite3,json,uuid
from pathlib import Path
from database_sql import open_store_connection
class _AutoClosingConnection:
    def __init__(self, connection):self._connection=connection
    def __enter__(self):return self
    def __exit__(self,*args):
        try:self.commit()
        finally:self.close()
    def __getattr__(self,name):return getattr(self._connection,name)
class YouTubeProductionActivationStore:
    def __init__(self,base_store_or_path):
        self.base_store=base_store_or_path if not isinstance(base_store_or_path,(str,Path)) else None
        self.db_path=str(base_store_or_path if isinstance(base_store_or_path,(str,Path)) else getattr(base_store_or_path,'db_path','youtube_activation.db'))
        self._init()
    def _connect(self):return _AutoClosingConnection(open_store_connection(self.db_path))
    def _init(self):
        with self._connect() as c:c.execute('CREATE TABLE IF NOT EXISTS youtube_activation_evidence (seq INTEGER PRIMARY KEY AUTOINCREMENT,evidence_id TEXT UNIQUE,kind TEXT,status TEXT,payload TEXT)')
    def append_evidence(self,kind,**fields):
        row={'evidence_id':'YTE-'+uuid.uuid4().hex,'kind':kind,**fields}
        with self._connect() as c:c.execute('INSERT INTO youtube_activation_evidence(evidence_id,kind,status,payload) VALUES(?,?,?,?)',(row['evidence_id'],kind,str(fields.get('status','')),json.dumps(row,ensure_ascii=False,sort_keys=True)))
        return row
    def latest(self,kind):
        with self._connect() as c:r=c.execute('SELECT payload FROM youtube_activation_evidence WHERE kind=? ORDER BY seq DESC LIMIT 1',(kind,)).fetchone()
        return json.loads(r[0]) if r else None
    def evidence(self):
        with self._connect() as c:rows=c.execute('SELECT payload FROM youtube_activation_evidence ORDER BY seq').fetchall()
        return [json.loads(r[0]) for r in rows]
    def count(self):
        with self._connect() as c:return c.execute('SELECT COUNT(*) FROM youtube_activation_evidence').fetchone()[0]
    def audit(self,event,payload):return self.append_evidence('AUDIT',status=event,event=event,safe_payload=payload or {})
    def close(self):return None
