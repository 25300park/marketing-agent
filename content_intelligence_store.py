# -*- coding: utf-8 -*-
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.content_intelligence_contracts import validate_content_state,canonicalize_content_identity

class ContentIntelligenceStore:
    def __init__(self,db_or_store):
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
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS content_intelligence_state (
 campaign_id TEXT NOT NULL,channel TEXT NOT NULL,content_ref TEXT NOT NULL,content_version TEXT NOT NULL,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL,
 PRIMARY KEY(campaign_id,channel,content_ref,content_version));
CREATE TABLE IF NOT EXISTS content_intelligence_snapshots (
 snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,content_ref TEXT NOT NULL,content_type TEXT NOT NULL,content_version TEXT NOT NULL,goal_type TEXT NOT NULL,
 primary_kpi TEXT NOT NULL,primary_kpi_value REAL,secondary_kpis_json TEXT NOT NULL,channel_contribution REAL,campaign_contribution REAL,effectiveness_score REAL,classification TEXT NOT NULL,
 trend TEXT NOT NULL,consistency TEXT NOT NULL,longevity TEXT NOT NULL,historical_baseline REAL,relative_position TEXT NOT NULL,content_attributes_json TEXT NOT NULL,source_type TEXT NOT NULL,
 metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,data_quality_json TEXT NOT NULL,score_breakdown_json TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS content_intelligence_comparisons (
 comparison_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,content_ref TEXT NOT NULL,content_version TEXT NOT NULL,comparison_type TEXT NOT NULL,status TEXT NOT NULL,
 baseline_value REAL,current_value REAL,comparison_delta REAL,comparison_delta_pct REAL,sample_size INTEGER NOT NULL DEFAULT 0,source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,
 analysis_version TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS content_intelligence_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,content_ref TEXT NOT NULL,content_version TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); c.commit()
    def get_content_state(self,campaign_id,channel,content_ref,content_version='v1'):
        with self._connect() as c: r=c.execute('SELECT * FROM content_intelligence_state WHERE campaign_id=? AND channel=? AND content_ref=? AND content_version=?',(str(campaign_id),str(channel).upper(),str(content_ref),str(content_version))).fetchone()
        return dict(r) if r else {'campaign_id':str(campaign_id),'channel':str(channel).upper(),'content_ref':str(content_ref),'content_version':str(content_version),'state':'NOT_READY','last_error':''}
    def set_content_state(self,campaign_id,channel,content_ref,content_version,state,*,last_error=''):
        state=validate_content_state(state); now=self._now()
        with self._connect() as c:
            c.execute('INSERT INTO content_intelligence_state VALUES (?,?,?,?,?,?,?) ON CONFLICT(campaign_id,channel,content_ref,content_version) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),str(channel).upper(),str(content_ref),str(content_version),state,str(last_error),now)); c.commit()
        return self.get_content_state(campaign_id,channel,content_ref,content_version)
    def list_content_states(self,campaign_id):
        with self._connect() as c: rows=c.execute('SELECT * FROM content_intelligence_state WHERE campaign_id=? ORDER BY channel,content_ref,content_version',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def append_snapshot(self,s):
        r=dict(s); sid=str(uuid.uuid4()); r['snapshot_id']=sid; r['calculated_at']=r.get('calculated_at') or self._now()
        with self._connect() as c:
            c.execute('INSERT INTO content_intelligence_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                sid,str(r['campaign_id']),str(r['channel']).upper(),str(r['content_ref']),str(r.get('content_type','UNKNOWN')),str(r.get('content_version','v1')),r['goal_type'],r['primary_kpi'],r.get('primary_kpi_value'),json.dumps(r.get('secondary_kpis') or [],sort_keys=True),r.get('channel_contribution'),r.get('campaign_contribution'),r.get('effectiveness_score'),r['classification'],r['trend'],r['consistency'],r['longevity'],r.get('historical_baseline'),r['relative_position'],json.dumps(r.get('content_attributes') or {},sort_keys=True),r.get('source_type','SIMULATED'),r.get('metric_definition_version','v1'),r.get('analysis_version','CONTENT_INTELLIGENCE/v1'),json.dumps(r.get('data_quality') or {},sort_keys=True),json.dumps(r.get('score_breakdown') or {},sort_keys=True),r['calculated_at']))
            c.commit()
        self.append_audit(r['campaign_id'],r['channel'],r['content_ref'],r.get('content_version','v1'),'CONTENT_INTELLIGENCE_SNAPSHOT_CREATED',{'snapshot_id':sid})
        return r
    def list_snapshots(self,campaign_id=None,content_ref=None,channel=None):
        clauses=[]; params=[]
        if campaign_id is not None: clauses.append('campaign_id=?'); params.append(str(campaign_id))
        if content_ref is not None: clauses.append('content_ref=?'); params.append(str(content_ref))
        if channel is not None: clauses.append('channel=?'); params.append(str(channel).upper())
        q='SELECT * FROM content_intelligence_snapshots'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY calculated_at,snapshot_id'
        with self._connect() as c: rows=c.execute(q,params).fetchall()
        out=[]
        for x in rows:
            d=dict(x); d['secondary_kpis']=json.loads(d.pop('secondary_kpis_json')); d['content_attributes']=json.loads(d.pop('content_attributes_json')); d['data_quality']=json.loads(d.pop('data_quality_json')); d['score_breakdown']=json.loads(d.pop('score_breakdown_json')); out.append(d)
        return out
    def latest_snapshot(self,campaign_id,content_ref):
        rows=self.list_snapshots(campaign_id,content_ref); return rows[-1] if rows else None
    def append_comparison(self,r):
        r=dict(r); cid=str(uuid.uuid4()); r['comparison_id']=cid; r['created_at']=r.get('created_at') or self._now()
        with self._connect() as c:
            c.execute('INSERT INTO content_intelligence_comparisons VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(cid,str(r['campaign_id']),str(r['channel']).upper(),str(r['content_ref']),str(r.get('content_version','v1')),r['comparison_type'],r['status'],r.get('baseline_value'),r.get('current_value'),r.get('comparison_delta'),r.get('comparison_delta_pct'),int(r.get('sample_size') or 0),r.get('source_type','SIMULATED'),r.get('metric_definition_version','v1'),r.get('analysis_version','CONTENT_INTELLIGENCE/v1'),r['created_at']))
            c.commit()
        self.append_audit(r['campaign_id'],r['channel'],r['content_ref'],r.get('content_version','v1'),'CONTENT_COMPARISON_CREATED',{'comparison_id':cid,'status':r['status']})
        return r
    def list_comparisons(self,campaign_id,content_ref=None):
        clauses=['campaign_id=?']; params=[str(campaign_id)]
        if content_ref is not None: clauses.append('content_ref=?'); params.append(str(content_ref))
        with self._connect() as c: rows=c.execute('SELECT * FROM content_intelligence_comparisons WHERE '+' AND '.join(clauses)+' ORDER BY created_at,comparison_id',params).fetchall()
        return [dict(r) for r in rows]
    def append_audit(self,campaign_id,channel,content_ref,content_version,event_type,payload=None):
        with self._connect() as c:
            audit_event_id=execute_insert_returning_id(c,'INSERT INTO content_intelligence_audit_events(campaign_id,channel,content_ref,content_version,event_type,payload_json,created_at) VALUES (?,?,?,?,?,?,?)',(str(campaign_id),str(channel).upper(),str(content_ref),str(content_version),str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id'); c.commit(); return audit_event_id
    def list_audit(self,campaign_id,content_ref=None):
        clauses=['campaign_id=?']; params=[str(campaign_id)]
        if content_ref is not None: clauses.append('content_ref=?'); params.append(str(content_ref))
        with self._connect() as c: rows=c.execute('SELECT * FROM content_intelligence_audit_events WHERE '+' AND '.join(clauses)+' ORDER BY audit_event_id',params).fetchall()
        return [dict(r) for r in rows]
