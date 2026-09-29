# -*- coding: utf-8 -*-
from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.channel_intelligence_contracts import validate_channel, validate_channel_state

class ChannelIntelligenceStore:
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
CREATE TABLE IF NOT EXISTS channel_intelligence_state (
 campaign_id TEXT NOT NULL,channel TEXT NOT NULL,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL,
 PRIMARY KEY(campaign_id,channel));
CREATE TABLE IF NOT EXISTS channel_intelligence_snapshots (
 snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,goal_type TEXT NOT NULL,primary_kpi TEXT NOT NULL,primary_kpi_value REAL,
 secondary_kpis_json TEXT NOT NULL,contribution_share REAL,contribution_state TEXT NOT NULL,effectiveness_score REAL,trend TEXT NOT NULL,consistency TEXT NOT NULL,
 historical_baseline REAL,relative_position TEXT NOT NULL,source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,
 data_quality_json TEXT NOT NULL,score_breakdown_json TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS channel_intelligence_comparisons (
 comparison_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,comparison_type TEXT NOT NULL,status TEXT NOT NULL,baseline_campaign_id TEXT NOT NULL DEFAULT '',
 baseline_value REAL,current_value REAL,comparison_delta REAL,comparison_delta_pct REAL,sample_size INTEGER NOT NULL DEFAULT 0,source_type TEXT NOT NULL,
 metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS channel_intelligence_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); conn.commit()
    def get_channel_state(self,campaign_id,channel):
        channel=validate_channel(channel)
        with self._connect() as conn: row=conn.execute('SELECT * FROM channel_intelligence_state WHERE campaign_id=? AND channel=?',(str(campaign_id),channel)).fetchone()
        return dict(row) if row else {'campaign_id':str(campaign_id),'channel':channel,'state':'NOT_READY','last_error':''}
    def set_channel_state(self,campaign_id,channel,state,*,last_error=''):
        channel=validate_channel(channel); state=validate_channel_state(state); now=self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO channel_intelligence_state VALUES (?,?,?,?,?) ON CONFLICT(campaign_id,channel) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),channel,state,str(last_error),now)); conn.commit()
        return self.get_channel_state(campaign_id,channel)
    def list_channel_states(self,campaign_id):
        with self._connect() as conn: rows=conn.execute('SELECT * FROM channel_intelligence_state WHERE campaign_id=? ORDER BY channel',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def append_snapshot(self,snapshot):
        row=dict(snapshot); sid=str(uuid.uuid4()); row['snapshot_id']=sid; row['channel']=validate_channel(row['channel']); row['calculated_at']=row.get('calculated_at') or self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO channel_intelligence_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                sid,str(row['campaign_id']),row['channel'],row['goal_type'],row['primary_kpi'],row.get('primary_kpi_value'),json.dumps(row.get('secondary_kpis') or [],sort_keys=True),row.get('contribution_share'),row['contribution_state'],row.get('effectiveness_score'),row['trend'],row['consistency'],row.get('historical_baseline'),row['relative_position'],row.get('source_type','SIMULATED'),row.get('metric_definition_version','v1'),row.get('analysis_version','CHANNEL_INTELLIGENCE/v1'),json.dumps(row.get('data_quality') or {},sort_keys=True),json.dumps(row.get('score_breakdown') or {},sort_keys=True),row['calculated_at']))
            conn.commit()
        self.append_audit(row['campaign_id'],row['channel'],'CHANNEL_INTELLIGENCE_SNAPSHOT_CREATED',{'snapshot_id':sid})
        return row
    def list_snapshots(self,campaign_id=None,channel=None):
        clauses=[]; params=[]
        if campaign_id is not None: clauses.append('campaign_id=?'); params.append(str(campaign_id))
        if channel is not None: clauses.append('channel=?'); params.append(validate_channel(channel))
        q='SELECT * FROM channel_intelligence_snapshots'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY calculated_at,snapshot_id'
        with self._connect() as conn: rows=conn.execute(q,params).fetchall()
        out=[]
        for r in rows:
            d=dict(r); d['secondary_kpis']=json.loads(d.pop('secondary_kpis_json')); d['data_quality']=json.loads(d.pop('data_quality_json')); d['score_breakdown']=json.loads(d.pop('score_breakdown_json')); out.append(d)
        return out
    def latest_snapshot(self,campaign_id,channel):
        rows=self.list_snapshots(campaign_id,channel); return rows[-1] if rows else None
    def append_comparison(self,comparison):
        row=dict(comparison); cid=str(uuid.uuid4()); row['comparison_id']=cid; row['channel']=validate_channel(row['channel']); row['created_at']=row.get('created_at') or self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO channel_intelligence_comparisons VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                cid,str(row['campaign_id']),row['channel'],row['comparison_type'],row['status'],str(row.get('baseline_campaign_id') or ''),row.get('baseline_value'),row.get('current_value'),row.get('comparison_delta'),row.get('comparison_delta_pct'),int(row.get('sample_size') or 0),row.get('source_type','SIMULATED'),row.get('metric_definition_version','v1'),row.get('analysis_version','CHANNEL_INTELLIGENCE/v1'),row['created_at']))
            conn.commit()
        self.append_audit(row['campaign_id'],row['channel'],'CHANNEL_COMPARISON_CREATED',{'comparison_id':cid,'comparison_type':row['comparison_type'],'status':row['status']})
        return row
    def list_comparisons(self,campaign_id,channel=None):
        clauses=['campaign_id=?']; params=[str(campaign_id)]
        if channel is not None: clauses.append('channel=?'); params.append(validate_channel(channel))
        with self._connect() as conn: rows=conn.execute('SELECT * FROM channel_intelligence_comparisons WHERE '+' AND '.join(clauses)+' ORDER BY created_at,comparison_id',params).fetchall()
        return [dict(r) for r in rows]
    def append_audit(self,campaign_id,channel,event_type,payload=None):
        channel=validate_channel(channel)
        with self._connect() as conn:
            audit_event_id=execute_insert_returning_id(conn,'INSERT INTO channel_intelligence_audit_events(campaign_id,channel,event_type,payload_json,created_at) VALUES (?,?,?,?,?)',(str(campaign_id),channel,str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id'); conn.commit(); return audit_event_id
    def list_audit(self,campaign_id,channel=None):
        clauses=['campaign_id=?']; params=[str(campaign_id)]
        if channel is not None: clauses.append('channel=?'); params.append(validate_channel(channel))
        with self._connect() as conn: rows=conn.execute('SELECT * FROM channel_intelligence_audit_events WHERE '+' AND '.join(clauses)+' ORDER BY audit_event_id',params).fetchall()
        return [dict(r) for r in rows]
