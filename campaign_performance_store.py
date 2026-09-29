# -*- coding: utf-8 -*-
from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.campaign_performance_contracts import validate_performance_state

class CampaignPerformanceStore:
    def __init__(self, db_or_store):
        if hasattr(db_or_store,'_connect'):
            self.base_store=db_or_store; self.db_path=db_or_store.db_path
        else:
            self.base_store=None; self.db_path=str(db_or_store)
        self.initialize()
    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat()
    def _connect(self):
        if self.base_store is not None: return self.base_store._connect()
        return open_store_connection(self.db_path, factory=_AutoClosingConnection)
    def initialize(self):
        with self._connect() as conn:
            conn.executescript('''
CREATE TABLE IF NOT EXISTS campaign_performance_state (
 campaign_id TEXT PRIMARY KEY,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS campaign_performance_snapshots (
 snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,goal_type TEXT NOT NULL,performance_score REAL,classification TEXT NOT NULL,trend TEXT NOT NULL,primary_kpi TEXT NOT NULL,primary_kpi_value REAL,secondary_kpis_json TEXT NOT NULL,goal_target REAL,goal_actual REAL,goal_progress REAL,target_status TEXT NOT NULL,baseline_type TEXT NOT NULL,baseline_value REAL,comparison_delta REAL,source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,score_breakdown_json TEXT NOT NULL,template_version_id TEXT NOT NULL DEFAULT '',calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS campaign_performance_comparisons (
 comparison_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,comparison_type TEXT NOT NULL,status TEXT NOT NULL,baseline_campaign_id TEXT NOT NULL DEFAULT '',baseline_value REAL,current_value REAL,comparison_delta REAL,comparison_delta_pct REAL,source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS campaign_performance_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); conn.commit()
    def get_state(self,campaign_id):
        with self._connect() as conn: row=conn.execute('SELECT * FROM campaign_performance_state WHERE campaign_id=?',(str(campaign_id),)).fetchone()
        return dict(row) if row else {'campaign_id':str(campaign_id),'state':'NOT_READY','last_error':''}
    def set_state(self,campaign_id,state,*,last_error=''):
        state=validate_performance_state(state); now=self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO campaign_performance_state VALUES (?,?,?,?) ON CONFLICT(campaign_id) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),state,str(last_error),now)); conn.commit()
        return self.get_state(campaign_id)
    def append_snapshot(self,snapshot):
        sid=str(uuid.uuid4()); row=dict(snapshot); row['snapshot_id']=sid; row['calculated_at']=row.get('calculated_at') or self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO campaign_performance_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                sid,str(row['campaign_id']),row['goal_type'],row.get('performance_score'),row['classification'],row['trend'],row['primary_kpi'],row.get('primary_kpi_value'),json.dumps(row.get('secondary_kpis') or [],sort_keys=True),row.get('goal_target'),row.get('goal_actual'),row.get('goal_progress'),row['target_status'],row.get('baseline_type','NONE'),row.get('baseline_value'),row.get('comparison_delta'),row.get('source_type','SIMULATED'),row.get('metric_definition_version','v1'),row.get('analysis_version','CAMPAIGN_PERFORMANCE/v1'),json.dumps(row.get('score_breakdown') or {},sort_keys=True),str(row.get('template_version_id') or ''),row['calculated_at']))
            conn.commit()
        self.append_audit(row['campaign_id'],'PERFORMANCE_SNAPSHOT_CREATED',{'snapshot_id':sid})
        return row
    def list_snapshots(self,campaign_id=None):
        with self._connect() as conn:
            if campaign_id is None: rows=conn.execute('SELECT * FROM campaign_performance_snapshots ORDER BY calculated_at,snapshot_id').fetchall()
            else: rows=conn.execute('SELECT * FROM campaign_performance_snapshots WHERE campaign_id=? ORDER BY calculated_at,snapshot_id',(str(campaign_id),)).fetchall()
        out=[]
        for r in rows:
            d=dict(r); d['secondary_kpis']=json.loads(d.pop('secondary_kpis_json')); d['score_breakdown']=json.loads(d.pop('score_breakdown_json')); out.append(d)
        return out
    def latest_snapshot(self,campaign_id):
        rows=self.list_snapshots(campaign_id); return rows[-1] if rows else None
    def append_comparison(self,comparison):
        cid=str(uuid.uuid4()); row=dict(comparison); row['comparison_id']=cid; row['created_at']=row.get('created_at') or self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO campaign_performance_comparisons VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                cid,str(row['campaign_id']),row['comparison_type'],row['status'],str(row.get('baseline_campaign_id') or ''),row.get('baseline_value'),row.get('current_value'),row.get('comparison_delta'),row.get('comparison_delta_pct'),row.get('source_type','SIMULATED'),row.get('metric_definition_version','v1'),row.get('analysis_version','CAMPAIGN_PERFORMANCE/v1'),row['created_at']))
            conn.commit()
        self.append_audit(row['campaign_id'],'CAMPAIGN_COMPARISON_CREATED',{'comparison_id':cid,'comparison_type':row['comparison_type'],'status':row['status']})
        return row
    def list_comparisons(self,campaign_id):
        with self._connect() as conn: rows=conn.execute('SELECT * FROM campaign_performance_comparisons WHERE campaign_id=? ORDER BY created_at,comparison_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def append_audit(self,campaign_id,event_type,payload=None):
        with self._connect() as conn:
            audit_event_id=execute_insert_returning_id(conn,'INSERT INTO campaign_performance_audit_events(campaign_id,event_type,payload_json,created_at) VALUES (?,?,?,?)',(str(campaign_id),str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id'); conn.commit(); return audit_event_id
    def list_audit(self,campaign_id):
        with self._connect() as conn: rows=conn.execute('SELECT * FROM campaign_performance_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
