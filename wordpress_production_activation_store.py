from database_sql import open_store_connection
# -*- coding: utf-8 -*-
import json, sqlite3, uuid
from datetime import datetime, timezone
try:
    from memory_store import _AutoClosingConnection
except Exception:
    _AutoClosingConnection = sqlite3.Connection


class _PortableAutoClosingConnection:
    def __init__(self, path):
        self._c = open_store_connection(path)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        try:
            self._c.commit()
        finally:
            self._c.close()

    def __getattr__(self, name):
        return getattr(self._c, name)


_PortableAutoClosingConnection.__name__ = "_AutoClosingConnection"
class WordPressProductionActivationStore:
    def __init__(self, db_or_store):
        self.base_store = db_or_store if hasattr(db_or_store, '_connect') else None
        self.db_path = getattr(db_or_store, 'db_path', str(db_or_store))
        self.initialize()
    def _connect(self):
        if self.base_store is not None: return self.base_store._connect()
        return _PortableAutoClosingConnection(self.db_path)
    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat()
    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS wordpress_activation_evidence (
 evidence_id TEXT PRIMARY KEY, evidence_type TEXT NOT NULL, site_reference TEXT NOT NULL,
 canary_id TEXT NOT NULL DEFAULT '', receipt_id TEXT NOT NULL DEFAULT '', post_id TEXT NOT NULL DEFAULT '',
 payload_hash TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT '', payload_json TEXT NOT NULL,
 created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wordpress_activation_audit (
 audit_id TEXT PRIMARY KEY,event_type TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
'''); c.commit()
    def append_evidence(self, evidence_type, **fields):
        row={'evidence_id':str(uuid.uuid4()),'evidence_type':evidence_type,'site_reference':str(fields.pop('site_reference','') or ''),
             'canary_id':str(fields.pop('canary_id','') or ''),'receipt_id':str(fields.pop('receipt_id','') or ''),
             'post_id':str(fields.pop('post_id','') or ''),'payload_hash':str(fields.pop('payload_hash','') or ''),
             'status':str(fields.pop('status','') or ''),'payload_json':json.dumps(fields,ensure_ascii=False,sort_keys=True),
             'created_at':self._now()}
        with self._connect() as c:
            c.execute('INSERT INTO wordpress_activation_evidence VALUES(?,?,?,?,?,?,?,?,?,?)',tuple(row.values())); c.commit()
        return row
    def audit(self,event_type,payload=None):
        row={'audit_id':str(uuid.uuid4()),'event_type':event_type,'payload_json':json.dumps(payload or {},ensure_ascii=False,sort_keys=True),'created_at':self._now()}
        with self._connect() as c: c.execute('INSERT INTO wordpress_activation_audit VALUES(?,?,?,?)',tuple(row.values())); c.commit()
        return row
    def evidence(self):
        with self._connect() as c: return [dict(r) for r in c.execute('SELECT * FROM wordpress_activation_evidence ORDER BY created_at').fetchall()]
    def latest(self, evidence_type):
        with self._connect() as c:
            r=c.execute('SELECT * FROM wordpress_activation_evidence WHERE evidence_type=? ORDER BY created_at DESC LIMIT 1',(evidence_type,)).fetchone()
            return dict(r) if r else None
