# -*- coding: utf-8 -*-
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.lead_conversion_contracts import validate_scope_type,validate_scope_state

class LeadConversionStore:
    def __init__(self,db_or_store):
        if hasattr(db_or_store,'_connect'): self.base_store=db_or_store; self.db_path=db_or_store.db_path
        else: self.base_store=None; self.db_path=str(db_or_store)
        self.initialize()
    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat()
    def _connect(self):
        if self.base_store is not None:return self.base_store._connect()
        return open_store_connection(self.db_path, factory=_AutoClosingConnection)
    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS lead_conversion_intelligence_state (
 campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL,
 PRIMARY KEY(campaign_id,scope_type,scope_ref));
CREATE TABLE IF NOT EXISTS lead_conversion_intelligence_snapshots (
 snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,channel TEXT NOT NULL DEFAULT '',content_type TEXT NOT NULL DEFAULT '',goal_type TEXT NOT NULL,
 inquiries REAL,leads REAL,qualified_leads REAL,appointments REAL,conversions REAL,stage_rates_json TEXT NOT NULL,end_to_end_rates_json TEXT NOT NULL,dropoff_json TEXT NOT NULL,
 bottleneck_stage TEXT,bottleneck_state TEXT NOT NULL,funnel_health_score REAL,classification TEXT NOT NULL,trend TEXT NOT NULL,historical_baseline REAL,relative_position TEXT NOT NULL,
 source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,data_quality_json TEXT NOT NULL,score_breakdown_json TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lead_conversion_intelligence_comparisons (
 comparison_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,comparison_type TEXT NOT NULL,status TEXT NOT NULL,baseline_value REAL,current_value REAL,sample_size INTEGER NOT NULL DEFAULT 0,analysis_version TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lead_conversion_intelligence_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); c.commit()
    def get_scope_state(self,campaign_id,scope_type,scope_ref='CAMPAIGN'):
        st=validate_scope_type(scope_type); ref=str(scope_ref or st)
        with self._connect() as c:r=c.execute('SELECT * FROM lead_conversion_intelligence_state WHERE campaign_id=? AND scope_type=? AND scope_ref=?',(str(campaign_id),st,ref)).fetchone()
        return dict(r) if r else {'campaign_id':str(campaign_id),'scope_type':st,'scope_ref':ref,'state':'NOT_READY','last_error':''}
    def set_scope_state(self,campaign_id,scope_type,scope_ref,state,*,last_error=''):
        st=validate_scope_type(scope_type); state=validate_scope_state(state); ref=str(scope_ref or st); now=self._now()
        with self._connect() as c:
            c.execute('INSERT INTO lead_conversion_intelligence_state VALUES (?,?,?,?,?,?) ON CONFLICT(campaign_id,scope_type,scope_ref) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),st,ref,state,str(last_error),now)); c.commit()
        return self.get_scope_state(campaign_id,st,ref)
    def list_scope_states(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM lead_conversion_intelligence_state WHERE campaign_id=? ORDER BY scope_type,scope_ref',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def append_snapshot(self,s):
        r=dict(s); sid=str(uuid.uuid4()); r['snapshot_id']=sid; r['calculated_at']=r.get('calculated_at') or self._now()
        vals=(sid,str(r['campaign_id']),validate_scope_type(r['scope_type']),str(r['scope_ref']),str(r.get('channel') or '').upper(),str(r.get('content_type') or ''),str(r['goal_type']),r.get('inquiries'),r.get('leads'),r.get('qualified_leads'),r.get('appointments'),r.get('conversions'),json.dumps(r.get('stage_rates') or {},sort_keys=True),json.dumps(r.get('end_to_end_rates') or {},sort_keys=True),json.dumps(r.get('dropoff') or {},sort_keys=True),r.get('bottleneck_stage'),str(r.get('bottleneck_state') or 'INSUFFICIENT_DATA'),r.get('funnel_health_score'),str(r.get('classification') or 'INSUFFICIENT_DATA'),str(r.get('trend') or 'INSUFFICIENT_DATA'),r.get('historical_baseline'),str(r.get('relative_position') or 'INSUFFICIENT_BASELINE'),str(r.get('source_type') or 'SIMULATED'),str(r.get('metric_definition_version') or 'v1'),str(r.get('analysis_version') or 'LEAD_CONVERSION_INTELLIGENCE/v1'),json.dumps(r.get('data_quality') or {},sort_keys=True),json.dumps(r.get('score_breakdown') or {},sort_keys=True),r['calculated_at'])
        with self._connect() as c:c.execute('INSERT INTO lead_conversion_intelligence_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',vals); c.commit()
        self.append_audit(r['campaign_id'],r['scope_type'],r['scope_ref'],'FUNNEL_SNAPSHOT_CREATED',{'snapshot_id':sid}); return r
    def list_snapshots(self,campaign_id=None,scope_type=None,scope_ref=None):
        clauses=[];p=[]
        if campaign_id is not None:clauses.append('campaign_id=?');p.append(str(campaign_id))
        if scope_type is not None:clauses.append('scope_type=?');p.append(validate_scope_type(scope_type))
        if scope_ref is not None:clauses.append('scope_ref=?');p.append(str(scope_ref))
        q='SELECT * FROM lead_conversion_intelligence_snapshots'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY calculated_at,snapshot_id'
        with self._connect() as c:rows=c.execute(q,p).fetchall()
        out=[]
        for row in rows:
            d=dict(row)
            for src,dst in [('stage_rates_json','stage_rates'),('end_to_end_rates_json','end_to_end_rates'),('dropoff_json','dropoff'),('data_quality_json','data_quality'),('score_breakdown_json','score_breakdown')]:d[dst]=json.loads(d.pop(src))
            out.append(d)
        return out
    def latest_snapshot(self,campaign_id,scope_type,scope_ref):
        x=self.list_snapshots(campaign_id,scope_type,scope_ref); return x[-1] if x else None
    def append_comparison(self,r):
        x=dict(r); cid=str(uuid.uuid4()); x['comparison_id']=cid; x['created_at']=x.get('created_at') or self._now()
        with self._connect() as c:c.execute('INSERT INTO lead_conversion_intelligence_comparisons VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',(cid,str(x['campaign_id']),validate_scope_type(x['scope_type']),str(x['scope_ref']),str(x.get('comparison_type','HISTORICAL_MEDIAN')),str(x.get('status','INSUFFICIENT_BASELINE')),x.get('baseline_value'),x.get('current_value'),int(x.get('sample_size') or 0),str(x.get('analysis_version') or 'LEAD_CONVERSION_INTELLIGENCE/v1'),x['created_at'])); c.commit()
        self.append_audit(x['campaign_id'],x['scope_type'],x['scope_ref'],'FUNNEL_COMPARISON_CREATED',{'comparison_id':cid,'status':x.get('status')}); return x
    def list_comparisons(self,campaign_id,scope_type=None,scope_ref=None):
        clauses=['campaign_id=?'];p=[str(campaign_id)]
        if scope_type:clauses.append('scope_type=?');p.append(validate_scope_type(scope_type))
        if scope_ref:clauses.append('scope_ref=?');p.append(str(scope_ref))
        with self._connect() as c:rows=c.execute('SELECT * FROM lead_conversion_intelligence_comparisons WHERE '+' AND '.join(clauses)+' ORDER BY created_at,comparison_id',p).fetchall()
        return [dict(r) for r in rows]
    def append_audit(self,campaign_id,scope_type,scope_ref,event_type,payload=None):
        with self._connect() as c:audit_event_id=execute_insert_returning_id(c,'INSERT INTO lead_conversion_intelligence_audit_events(campaign_id,scope_type,scope_ref,event_type,payload_json,created_at) VALUES (?,?,?,?,?,?)',(str(campaign_id),validate_scope_type(scope_type),str(scope_ref),str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id'); c.commit(); return audit_event_id
    def list_audit(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM lead_conversion_intelligence_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
