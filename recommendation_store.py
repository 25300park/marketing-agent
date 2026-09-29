# -*- coding: utf-8 -*-
from __future__ import annotations
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id
from src.foundations.recommendation_contracts import validate_recommendation_status,validate_analysis_state

class RecommendationStore:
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
CREATE TABLE IF NOT EXISTS marketing_recommendation_analysis_state (
 campaign_id TEXT PRIMARY KEY,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_recommendation_state (
 recommendation_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,recommendation_fingerprint TEXT NOT NULL,status TEXT NOT NULL,actor TEXT NOT NULL DEFAULT '',note TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_recommendation_snapshots (
 snapshot_id TEXT PRIMARY KEY,recommendation_id TEXT NOT NULL,campaign_id TEXT NOT NULL,recommendation_type TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,title TEXT NOT NULL,summary TEXT NOT NULL,
 evidence_json TEXT NOT NULL,expected_objective TEXT NOT NULL,priority_score REAL,priority_classification TEXT NOT NULL,confidence_score REAL,confidence_classification TEXT NOT NULL,cross_phase_agreement TEXT NOT NULL,conflict_state TEXT NOT NULL,risk_level TEXT NOT NULL,authority_requirement TEXT NOT NULL,recommendation_fingerprint TEXT NOT NULL,status TEXT NOT NULL,analysis_version TEXT NOT NULL,created_at TEXT NOT NULL,expires_at TEXT NOT NULL DEFAULT '',supersedes_recommendation_id TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS marketing_recommendation_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,recommendation_id TEXT NOT NULL DEFAULT '',event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
''');c.commit()
    def get_analysis_state(self,campaign_id):
        with self._connect() as c:r=c.execute('SELECT * FROM marketing_recommendation_analysis_state WHERE campaign_id=?',(str(campaign_id),)).fetchone()
        return dict(r) if r else {'campaign_id':str(campaign_id),'state':'NOT_READY','last_error':''}
    def set_analysis_state(self,campaign_id,state,*,last_error=''):
        state=validate_analysis_state(state);now=self._now()
        with self._connect() as c:c.execute('INSERT INTO marketing_recommendation_analysis_state VALUES (?,?,?,?) ON CONFLICT(campaign_id) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),state,str(last_error),now));c.commit()
        return self.get_analysis_state(campaign_id)
    def append_snapshot(self,snapshot):
        r=dict(snapshot);r['snapshot_id']=str(uuid.uuid4());r['recommendation_id']=str(r.get('recommendation_id') or uuid.uuid4());r['created_at']=r.get('created_at') or self._now();r['status']=validate_recommendation_status(r.get('status') or 'READY_FOR_REVIEW')
        evidence={'primary':r.get('primary_evidence') or [],'supporting':r.get('supporting_evidence') or [],'conflicting':r.get('conflicting_evidence') or [],'evidence_refs':r.get('evidence_refs') or [],'evidence_snapshot_ids':r.get('evidence_snapshot_ids') or []}
        vals=(r['snapshot_id'],r['recommendation_id'],str(r['campaign_id']),str(r['recommendation_type']),str(r.get('scope_type') or 'CAMPAIGN'),str(r.get('scope_ref') or 'CAMPAIGN'),str(r.get('title') or ''),str(r.get('summary') or ''),json.dumps(evidence,sort_keys=True),str(r.get('expected_objective') or 'REVIEW'),r.get('priority_score'),str(r.get('priority_classification') or 'INSUFFICIENT_DATA'),r.get('confidence_score'),str(r.get('confidence_classification') or 'INSUFFICIENT_EVIDENCE'),str(r.get('cross_phase_agreement') or 'INSUFFICIENT_DATA'),str(r.get('conflict_state') or 'INSUFFICIENT_DATA'),str(r.get('risk_level') or 'LOW'),str(r.get('authority_requirement') or 'NONE'),str(r['recommendation_fingerprint']),r['status'],str(r.get('analysis_version') or 'MARKETING_RECOMMENDATION/v1'),r['created_at'],str(r.get('expires_at') or ''),str(r.get('supersedes_recommendation_id') or ''))
        with self._connect() as c:
            c.execute('INSERT INTO marketing_recommendation_snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',vals)
            c.execute('INSERT INTO marketing_recommendation_state VALUES (?,?,?,?,?,?,?) ON CONFLICT(recommendation_id) DO UPDATE SET status=excluded.status,actor=excluded.actor,note=excluded.note,updated_at=excluded.updated_at',(r['recommendation_id'],str(r['campaign_id']),str(r['recommendation_fingerprint']),r['status'],'','',r['created_at']));c.commit()
        self.append_audit(r['campaign_id'],'RECOMMENDATION_GENERATED',{'snapshot_id':r['snapshot_id']},r['recommendation_id']);return r
    def list_snapshots(self,campaign_id=None):
        q='SELECT * FROM marketing_recommendation_snapshots';p=[]
        if campaign_id is not None:q+=' WHERE campaign_id=?';p=[str(campaign_id)]
        q+=' ORDER BY created_at,snapshot_id'
        with self._connect() as c:rows=c.execute(q,p).fetchall()
        out=[]
        for row in rows:
            d=dict(row);e=json.loads(d.pop('evidence_json'));d.update(e);out.append(d)
        return out
    def get_current(self,recommendation_id):
        with self._connect() as c:r=c.execute('SELECT * FROM marketing_recommendation_state WHERE recommendation_id=?',(str(recommendation_id),)).fetchone()
        return dict(r) if r else None
    def list_current(self,campaign_id=None):
        q='SELECT * FROM marketing_recommendation_state';p=[]
        if campaign_id is not None:q+=' WHERE campaign_id=?';p=[str(campaign_id)]
        q+=' ORDER BY updated_at,recommendation_id'
        with self._connect() as c:rows=c.execute(q,p).fetchall()
        return [dict(r) for r in rows]
    def set_lifecycle_projection(self,recommendation_id,status,*,actor='',note=''):
        status=validate_recommendation_status(status);cur=self.get_current(recommendation_id)
        if not cur:raise ValueError('RECOMMENDATION_NOT_FOUND')
        with self._connect() as c:c.execute('UPDATE marketing_recommendation_state SET status=?,actor=?,note=?,updated_at=? WHERE recommendation_id=?',(status,str(actor),str(note),self._now(),str(recommendation_id)));c.commit()
        return self.get_current(recommendation_id)
    def append_audit(self,campaign_id,event_type,payload=None,recommendation_id=''):
        with self._connect() as c:audit_event_id=execute_insert_returning_id(c,'INSERT INTO marketing_recommendation_audit_events(campaign_id,recommendation_id,event_type,payload_json,created_at) VALUES (?,?,?,?,?)',(str(campaign_id),str(recommendation_id),str(event_type),json.dumps(payload or {},sort_keys=True),self._now()),'audit_event_id');c.commit();return audit_event_id
    def list_audit(self,campaign_id):
        with self._connect() as c:rows=c.execute('SELECT * FROM marketing_recommendation_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
