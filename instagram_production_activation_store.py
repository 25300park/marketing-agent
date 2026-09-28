# -*- coding: utf-8 -*-
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection
class InstagramProductionActivationStore:
    def __init__(self,db_or_store):
        self.base_store=db_or_store if hasattr(db_or_store,'_connect') else None;self.db_path=getattr(db_or_store,'db_path',str(db_or_store));self.initialize()
    def _connect(self):
        if self.base_store is not None:return self.base_store._connect()
        c=open_store_connection(self.db_path,factory=_AutoClosingConnection);return c
    @staticmethod
    def _now():return datetime.now(timezone.utc).isoformat()
    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS instagram_activation_evidence (
 evidence_id TEXT PRIMARY KEY,evidence_type TEXT NOT NULL,account_id TEXT NOT NULL DEFAULT '',linked_page_id TEXT NOT NULL DEFAULT '',canary_id TEXT NOT NULL DEFAULT '',container_id TEXT NOT NULL DEFAULT '',provider_media_id TEXT NOT NULL DEFAULT '',receipt_id TEXT NOT NULL DEFAULT '',payload_hash TEXT NOT NULL DEFAULT '',asset_hash TEXT NOT NULL DEFAULT '',status TEXT NOT NULL DEFAULT '',payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS instagram_activation_audit (audit_id TEXT PRIMARY KEY,event_type TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
''');c.commit()
    def append_evidence(self,evidence_type,**fields):
        row={'evidence_id':str(uuid.uuid4()),'evidence_type':evidence_type,'account_id':str(fields.pop('account_id','') or ''),'linked_page_id':str(fields.pop('linked_page_id','') or ''),'canary_id':str(fields.pop('canary_id','') or ''),'container_id':str(fields.pop('container_id','') or ''),'provider_media_id':str(fields.pop('provider_media_id','') or ''),'receipt_id':str(fields.pop('receipt_id','') or ''),'payload_hash':str(fields.pop('payload_hash','') or ''),'asset_hash':str(fields.pop('asset_hash','') or ''),'status':str(fields.pop('status','') or ''),'payload_json':json.dumps(fields,ensure_ascii=False,sort_keys=True),'created_at':self._now()}
        with self._connect() as c:c.execute('INSERT INTO instagram_activation_evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',tuple(row.values()));c.commit()
        return {**row,**fields}
    def audit(self,event_type,payload=None):
        row={'audit_id':str(uuid.uuid4()),'event_type':event_type,'payload_json':json.dumps(payload or {},ensure_ascii=False,sort_keys=True),'created_at':self._now()}
        with self._connect() as c:c.execute('INSERT INTO instagram_activation_audit VALUES(?,?,?,?)',tuple(row.values()));c.commit()
        return row
    @staticmethod
    def _expand(row):
        if not row:return None
        d=dict(row)
        try:extra=json.loads(d.get('payload_json') or '{}')
        except Exception:extra={}
        return {**d,**extra}
    def evidence(self):
        with self._connect() as c:return [self._expand(x) for x in c.execute('SELECT * FROM instagram_activation_evidence ORDER BY created_at').fetchall()]
    def latest(self,evidence_type):
        with self._connect() as c:
            r=c.execute('SELECT * FROM instagram_activation_evidence WHERE evidence_type=? ORDER BY created_at DESC LIMIT 1',(evidence_type,)).fetchone();return self._expand(r)
    def by_container(self,container_id):
        with self._connect() as c:
            r=c.execute('SELECT * FROM instagram_activation_evidence WHERE container_id=? ORDER BY created_at DESC LIMIT 1',(container_id,)).fetchone();return self._expand(r)
