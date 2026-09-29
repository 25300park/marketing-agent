# -*- coding: utf-8 -*-
from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id

class IntelligenceDashboardStore:
    def __init__(self, db_or_store):
        if hasattr(db_or_store,'_connect'): self.base_store=db_or_store; self.db_path=db_or_store.db_path
        else: self.base_store=None; self.db_path=str(db_or_store)
        self.initialize()
    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat()
    def _connect(self):
        if self.base_store is not None: return self.base_store._connect()
        return open_store_connection(self.db_path, factory=_AutoClosingConnection)
    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS intelligence_dashboard_snapshots (
 snapshot_id TEXT PRIMARY KEY,dashboard_state TEXT NOT NULL,payload_json TEXT NOT NULL,generated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS intelligence_dashboard_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); c.commit()
    def append_snapshot(self,snapshot):
        row=dict(snapshot); row['snapshot_id']=str(uuid.uuid4()); row['generated_at']=row.get('generated_at') or self._now()
        with self._connect() as c:
            c.execute('INSERT INTO intelligence_dashboard_snapshots VALUES (?,?,?,?)',(row['snapshot_id'],str(row['dashboard_state']),json.dumps(row,sort_keys=True,default=str),row['generated_at'])); c.commit()
        return row
    def list_snapshots(self,limit=100):
        with self._connect() as c: rows=c.execute('SELECT * FROM intelligence_dashboard_snapshots ORDER BY generated_at DESC,snapshot_id DESC LIMIT ?',(int(limit),)).fetchall()
        out=[]
        for r in rows: d=dict(r); d['payload']=json.loads(d.pop('payload_json')); out.append(d)
        return out
    def get_latest_snapshot(self):
        rows=self.list_snapshots(1); return rows[0] if rows else None
    def append_audit(self,event_type,payload=None):
        with self._connect() as c:
            audit_event_id=execute_insert_returning_id(c,'INSERT INTO intelligence_dashboard_audit_events(event_type,payload_json,created_at) VALUES (?,?,?)',(str(event_type),json.dumps(payload or {},sort_keys=True,default=str),self._now()),'audit_event_id'); c.commit(); return audit_event_id
    def list_audit(self):
        with self._connect() as c: rows=c.execute('SELECT * FROM intelligence_dashboard_audit_events ORDER BY audit_event_id').fetchall()
        return [dict(r) for r in rows]
