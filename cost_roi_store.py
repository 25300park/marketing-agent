# -*- coding: utf-8 -*-
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.cost_roi_contracts import validate_scope_type,validate_scope_state

class CostROIStore:
    def __init__(self,db_or_store):
        if hasattr(db_or_store,'_connect'):self.base_store=db_or_store;self.db_path=db_or_store.db_path
        else:self.base_store=None;self.db_path=str(db_or_store)
        self.initialize()
    @staticmethod
    def _now():return datetime.now(timezone.utc).isoformat()
    def _connect(self):
        if self.base_store is not None:return self.base_store._connect()
        return open_store_connection(self.db_path, factory=_AutoClosingConnection)
    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS cost_roi_intelligence_state (
 campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL,
 PRIMARY KEY(campaign_id,scope_type,scope_ref));
CREATE TABLE IF NOT EXISTS cost_roi_intelligence_snapshots (
 snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,channel TEXT NOT NULL DEFAULT '',content_type TEXT NOT NULL DEFAULT '',goal_type TEXT NOT NULL,
 spend REAL,revenue REAL,currency_code TEXT NOT NULL,kpis_json TEXT NOT NULL,shares_json TEXT NOT NULL,efficiency_deltas_json TEXT NOT NULL,break_even_state TEXT NOT NULL,
 cost_efficiency_score REAL,classification TEXT NOT NULL,trend TEXT NOT NULL,historical_baseline_json TEXT NOT NULL,relative_positions_json TEXT NOT NULL,
 source_type TEXT NOT NULL,metric_definition_version TEXT NOT NULL,analysis_version TEXT NOT NULL,data_quality_json TEXT NOT NULL,score_breakdown_json TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cost_roi_intelligence_comparisons (
 comparison_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,status TEXT NOT NULL,baseline_json TEXT NOT NULL,relative_positions_json TEXT NOT NULL,sample_size INTEGER NOT NULL DEFAULT 0,analysis_version TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cost_roi_intelligence_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
''');c.commit()
    def get_scope_state(self,campaign_id,scope_type,scope_ref='CAMPAIGN'):
        st=validate_scope_type(scope_type);ref=str(scope_ref or st)
        with self._connect() as c:r=c.execute('SELECT * FROM cost_roi_intelligence_state WHERE campaign_id=? AND scope_type=? AND scope_ref=?',(str(campaign_id),st,ref)).fetchone()
        return dict(r) if r else {'campaign_id':str(campaign_id),'scope_type':st,'scope_ref':ref,'state':'NOT_READY','last_error':''}
    def set_scope_state(self,campaign_id,scope_type,scope_ref,state,*,last_error=''):
        st=validate_scope_type(scope_type);state=validate_scope_state(state);ref=str(scope_ref or st);now=self._now()
        with self._connect() as c:c.execute('INSERT INTO cost_roi_intelligence_state VALUES (?,?,?,?,?,?) ON CONFLICT(campaign_id,scope_type,scope_ref) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),st,ref,state,str(last_error),now));c.commit()
        return self.get_scope_state(campaign_id,st,ref)
    def list_scope_states(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM cost_roi_intelligence_state WHERE campaign_id=? ORDER BY scope_type,scope_ref',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def append_snapshot(self,snapshot):
        r=dict(snapshot);sid=str(uuid.uuid4());r['snapshot_id']=sid;r['calculated_at']=r.get('calculated_at') or self._now();k=r.get('kpis') or {};sh=r.get('shares') or {};de=r.get('efficiency_deltas') or {}
        vals=(sid,str(r['campaign_id']),validate_scope_type(r['scope_type']),str(r['scope_ref']),str(r.get('channel') or '').upper(),str(r.get('content_type') or ''),str(r['goal_type']),r.get('spend'),r.get('revenue'),str(r.get('currency_code') or 'UNSPECIFIED'),json.dumps(k,sort_keys=True),json.dumps(sh,sort_keys=True),json.dumps(de,sort_keys=True),str(r.get('break_even_state') or 'NOT_AVAILABLE'),r.get('cost_efficiency_score'),str(r.get('classification') or 'INSUFFICIENT_DATA'),str(r.get('trend') or 'INSUFFICIENT_DATA'),json.dumps(r.get('historical_baseline') or {},sort_keys=True),json.dumps(r.get('relative_positions') or {},sort_keys=True),str(r.get('source_type') or 'SIMULATED'),str(r.get('metric_definition_version') or 'v1'),str(r.get('analysis_version') or 'COST_ROI_INTELLIGENCE/v1'),json.dumps(r.get('data_quality') or {},sort_keys=True),json.dumps(r.get('score_breakdown') or {},sort_keys=True),r['calculated_at'])
        with self._connect() as c:c.execute('INSERT INTO cost_roi_intelligence_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',vals);c.commit()
        self.append_audit(r['campaign_id'],r['scope_type'],r['scope_ref'],'COST_ROI_SNAPSHOT_CREATED',{'snapshot_id':sid});return r
    def list_snapshots(self,campaign_id=None,scope_type=None,scope_ref=None):
        clauses=[];p=[]
        if campaign_id is not None:clauses.append('campaign_id=?');p.append(str(campaign_id))
        if scope_type is not None:clauses.append('scope_type=?');p.append(validate_scope_type(scope_type))
        if scope_ref is not None:clauses.append('scope_ref=?');p.append(str(scope_ref))
        q='SELECT * FROM cost_roi_intelligence_snapshots'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY calculated_at,snapshot_id'
        with self._connect() as c:rows=c.execute(q,p).fetchall()
        out=[]
        for row in rows:
            d=dict(row)
            for src,dst in [('kpis_json','kpis'),('shares_json','shares'),('efficiency_deltas_json','efficiency_deltas'),('historical_baseline_json','historical_baseline'),('relative_positions_json','relative_positions'),('data_quality_json','data_quality'),('score_breakdown_json','score_breakdown')]:d[dst]=json.loads(d.pop(src))
            for name,value in (d.get('kpis') or {}).items():d[name]=value.get('value') if isinstance(value,dict) else value
            out.append(d)
        return out
    def latest_snapshot(self,campaign_id,scope_type,scope_ref):
        x=self.list_snapshots(campaign_id,scope_type,scope_ref);return x[-1] if x else None
    def append_comparison(self,r):
        x=dict(r);cid=str(uuid.uuid4());x['comparison_id']=cid;x['created_at']=x.get('created_at') or self._now()
        with self._connect() as c:c.execute('INSERT INTO cost_roi_intelligence_comparisons VALUES (?,?,?,?,?,?,?,?,?,?)',(cid,str(x['campaign_id']),validate_scope_type(x['scope_type']),str(x['scope_ref']),str(x.get('status') or 'INSUFFICIENT_BASELINE'),json.dumps(x.get('baseline') or {},sort_keys=True),json.dumps(x.get('relative_positions') or {},sort_keys=True),int(x.get('sample_size') or 0),str(x.get('analysis_version') or 'COST_ROI_INTELLIGENCE/v1'),x['created_at']));c.commit()
        self.append_audit(x['campaign_id'],x['scope_type'],x['scope_ref'],'COST_ROI_COMPARISON_CREATED',{'comparison_id':cid,'status':x.get('status')});return x
    def list_comparisons(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM cost_roi_intelligence_comparisons WHERE campaign_id=? ORDER BY created_at,comparison_id',(str(campaign_id),)).fetchall()
        out=[]
        for r in rows:d=dict(r);d['baseline']=json.loads(d.pop('baseline_json'));d['relative_positions']=json.loads(d.pop('relative_positions_json'));out.append(d)
        return out
    def append_audit(self,campaign_id,scope_type,scope_ref,event_type,payload=None):
        with self._connect() as c:audit_event_id=execute_insert_returning_id(c,'INSERT INTO cost_roi_intelligence_audit_events(campaign_id,scope_type,scope_ref,event_type,payload_json,created_at) VALUES (?,?,?,?,?,?)',(str(campaign_id),validate_scope_type(scope_type),str(scope_ref),str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id');c.commit();return audit_event_id
    def list_audit(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM cost_roi_intelligence_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
