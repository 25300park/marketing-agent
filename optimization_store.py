# -*- coding: utf-8 -*-
from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from memory_store import _AutoClosingConnection
from src.foundations.optimization_contracts import validate_optimization_state, validate_approval_decision
from database_sql import open_store_connection, execute_insert_returning_id

class OptimizationStore:
    def __init__(self, db_or_store):
        if hasattr(db_or_store, '_connect'):
            self.base_store = db_or_store
            self.db_path = db_or_store.db_path
        else:
            self.base_store = None
            self.db_path = str(db_or_store)
        self.initialize()

    @staticmethod
    def _now(): return datetime.now(timezone.utc).isoformat()

    def _connect(self):
        if self.base_store is not None: return self.base_store._connect()
        c = open_store_connection(self.db_path, factory=_AutoClosingConnection); c.row_factory = sqlite3.Row; return c

    def initialize(self):
        with self._connect() as c:
            c.executescript('''
CREATE TABLE IF NOT EXISTS governed_optimization_state (
 optimization_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,recommendation_id TEXT NOT NULL,action_type TEXT NOT NULL,
 scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,status TEXT NOT NULL,requester_id TEXT NOT NULL,requester_role TEXT NOT NULL,
 execution_mode TEXT NOT NULL,action_hash TEXT NOT NULL DEFAULT '',evidence_hash TEXT NOT NULL DEFAULT '',impact_preview_hash TEXT NOT NULL DEFAULT '',
 impact_level TEXT NOT NULL DEFAULT '',required_authority TEXT NOT NULL DEFAULT '',proposal_expires_at TEXT NOT NULL DEFAULT '',
 current_approval_id TEXT NOT NULL DEFAULT '',last_error TEXT NOT NULL DEFAULT '',created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governed_optimization_snapshots (
 snapshot_id TEXT PRIMARY KEY,optimization_id TEXT NOT NULL,campaign_id TEXT NOT NULL,status TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governed_optimization_approvals (
 approval_id TEXT PRIMARY KEY,optimization_id TEXT NOT NULL,approver_role TEXT NOT NULL,approver_id TEXT NOT NULL,decision TEXT NOT NULL,note TEXT NOT NULL DEFAULT '',
 approved_action_hash TEXT NOT NULL,approved_evidence_hash TEXT NOT NULL,approved_impact_preview_hash TEXT NOT NULL,created_at TEXT NOT NULL,expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governed_optimization_execution_receipts (
 execution_receipt_id TEXT PRIMARY KEY,optimization_id TEXT NOT NULL,action_type TEXT NOT NULL,execution_mode TEXT NOT NULL,before_state_json TEXT NOT NULL,after_state_json TEXT NOT NULL,
 applied INTEGER NOT NULL,idempotency_key TEXT NOT NULL UNIQUE,executed_by TEXT NOT NULL,executed_at TEXT NOT NULL,verification_required INTEGER NOT NULL,rollback_available INTEGER NOT NULL,receipt_type TEXT NOT NULL DEFAULT 'EXECUTION');
CREATE TABLE IF NOT EXISTS governed_optimization_audit_events (
 audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,optimization_id TEXT NOT NULL,campaign_id TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS governed_optimization_internal_targets (
 campaign_id TEXT NOT NULL,scope_type TEXT NOT NULL,scope_ref TEXT NOT NULL,campaign_review_priority TEXT NOT NULL DEFAULT 'NORMAL',
 channel_review_priority TEXT NOT NULL DEFAULT 'NORMAL',content_review_flag INTEGER NOT NULL DEFAULT 0,campaign_followup_flag INTEGER NOT NULL DEFAULT 0,
 schedule_review_flag INTEGER NOT NULL DEFAULT 0,budget_review_proposal INTEGER NOT NULL DEFAULT 0,updated_at TEXT NOT NULL,
 PRIMARY KEY(campaign_id,scope_type,scope_ref));
'''); c.commit()

    def create_state(self, row):
        r = dict(row); now = r.get('created_at') or self._now(); r['optimization_id'] = str(r.get('optimization_id') or uuid.uuid4())
        values=(r['optimization_id'],str(r['campaign_id']),str(r['recommendation_id']),str(r['action_type']),str(r.get('scope_type') or 'CAMPAIGN'),str(r.get('scope_ref') or 'CAMPAIGN'),validate_optimization_state(r.get('status') or 'PROPOSED'),str(r.get('requester_id') or ''),str(r.get('requester_role') or ''),str(r.get('execution_mode') or 'INTERNAL_ONLY'),str(r.get('action_hash') or ''),str(r.get('evidence_hash') or ''),str(r.get('impact_preview_hash') or ''),str(r.get('impact_level') or ''),str(r.get('required_authority') or ''),str(r.get('proposal_expires_at') or ''),str(r.get('current_approval_id') or ''),str(r.get('last_error') or ''),now,now)
        with self._connect() as c:
            c.execute('INSERT INTO governed_optimization_state VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', values); c.commit()
        self.append_snapshot(r['optimization_id'], r['campaign_id'], r.get('status') or 'PROPOSED', r)
        return self.get_state(r['optimization_id'])

    def get_state(self, optimization_id):
        with self._connect() as c: row=c.execute('SELECT * FROM governed_optimization_state WHERE optimization_id=?',(str(optimization_id),)).fetchone()
        return dict(row) if row else None

    def list_states(self, campaign_id=None):
        q='SELECT * FROM governed_optimization_state'; p=[]
        if campaign_id is not None: q+=' WHERE campaign_id=?'; p=[str(campaign_id)]
        q+=' ORDER BY created_at,optimization_id'
        with self._connect() as c: rows=c.execute(q,p).fetchall()
        return [dict(x) for x in rows]

    def update_state(self, optimization_id, **updates):
        cur=self.get_state(optimization_id)
        if not cur: raise ValueError('OPTIMIZATION_NOT_FOUND')
        allowed={'status','action_hash','evidence_hash','impact_preview_hash','impact_level','required_authority','proposal_expires_at','current_approval_id','last_error'}
        fields=[]; vals=[]
        for k,v in updates.items():
            if k not in allowed: raise ValueError('OPTIMIZATION_STATE_FIELD_FORBIDDEN')
            if k=='status': v=validate_optimization_state(v)
            fields.append(k+'=?'); vals.append(str(v or ''))
        fields.append('updated_at=?'); vals.append(self._now()); vals.append(str(optimization_id))
        with self._connect() as c: c.execute('UPDATE governed_optimization_state SET '+','.join(fields)+' WHERE optimization_id=?',vals); c.commit()
        return self.get_state(optimization_id)

    def append_snapshot(self, optimization_id, campaign_id, status, payload):
        sid=str(uuid.uuid4()); now=self._now()
        with self._connect() as c: c.execute('INSERT INTO governed_optimization_snapshots VALUES (?,?,?,?,?,?)',(sid,str(optimization_id),str(campaign_id),validate_optimization_state(status),json.dumps(payload or {},sort_keys=True,default=str),now)); c.commit()
        return {'snapshot_id':sid,'created_at':now}

    def list_snapshots(self, optimization_id):
        with self._connect() as c: rows=c.execute('SELECT * FROM governed_optimization_snapshots WHERE optimization_id=? ORDER BY created_at,snapshot_id',(str(optimization_id),)).fetchall()
        out=[]
        for r in rows: d=dict(r); d['payload']=json.loads(d.pop('payload_json')); out.append(d)
        return out

    def append_approval(self, row):
        r=dict(row); r['approval_id']=str(r.get('approval_id') or uuid.uuid4()); r['decision']=validate_approval_decision(r['decision']); r['created_at']=r.get('created_at') or self._now()
        vals=(r['approval_id'],str(r['optimization_id']),str(r['approver_role']),str(r['approver_id']),r['decision'],str(r.get('note') or ''),str(r['approved_action_hash']),str(r['approved_evidence_hash']),str(r['approved_impact_preview_hash']),str(r['created_at']),str(r['expires_at']))
        with self._connect() as c: c.execute('INSERT INTO governed_optimization_approvals VALUES (?,?,?,?,?,?,?,?,?,?,?)',vals); c.commit()
        return r

    def get_approval(self, approval_id):
        with self._connect() as c: r=c.execute('SELECT * FROM governed_optimization_approvals WHERE approval_id=?',(str(approval_id),)).fetchone()
        return dict(r) if r else None

    def list_approvals(self, optimization_id):
        with self._connect() as c: rows=c.execute('SELECT * FROM governed_optimization_approvals WHERE optimization_id=? ORDER BY created_at,approval_id',(str(optimization_id),)).fetchall()
        return [dict(r) for r in rows]

    def append_execution_receipt(self, row):
        r=dict(row); r['execution_receipt_id']=str(r.get('execution_receipt_id') or uuid.uuid4()); r['executed_at']=r.get('executed_at') or self._now()
        vals=(r['execution_receipt_id'],str(r['optimization_id']),str(r['action_type']),str(r.get('execution_mode') or 'INTERNAL_ONLY'),json.dumps(r.get('before_state') or {},sort_keys=True),json.dumps(r.get('after_state') or {},sort_keys=True),1 if r.get('applied') else 0,str(r['idempotency_key']),str(r.get('executed_by') or ''),str(r['executed_at']),1 if r.get('verification_required') else 0,1 if r.get('rollback_available') else 0,str(r.get('receipt_type') or 'EXECUTION'))
        with self._connect() as c: c.execute('INSERT INTO governed_optimization_execution_receipts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',vals); c.commit()
        return r

    def get_execution_by_key(self, key):
        with self._connect() as c: r=c.execute('SELECT * FROM governed_optimization_execution_receipts WHERE idempotency_key=?',(str(key),)).fetchone()
        if not r:return None
        d=dict(r); d['before_state']=json.loads(d.pop('before_state_json')); d['after_state']=json.loads(d.pop('after_state_json')); return d

    def list_execution_receipts(self, optimization_id):
        with self._connect() as c: rows=c.execute('SELECT * FROM governed_optimization_execution_receipts WHERE optimization_id=? ORDER BY executed_at,execution_receipt_id',(str(optimization_id),)).fetchall()
        out=[]
        for r in rows: d=dict(r); d['before_state']=json.loads(d.pop('before_state_json')); d['after_state']=json.loads(d.pop('after_state_json')); out.append(d)
        return out

    def get_internal_target(self,campaign_id,scope_type,scope_ref):
        with self._connect() as c: r=c.execute('SELECT * FROM governed_optimization_internal_targets WHERE campaign_id=? AND scope_type=? AND scope_ref=?',(str(campaign_id),str(scope_type),str(scope_ref))).fetchone()
        if r:return dict(r)
        now=self._now()
        with self._connect() as c:
            c.execute('INSERT OR IGNORE INTO governed_optimization_internal_targets(campaign_id,scope_type,scope_ref,updated_at) VALUES (?,?,?,?)',(str(campaign_id),str(scope_type),str(scope_ref),now)); c.commit()
            r=c.execute('SELECT * FROM governed_optimization_internal_targets WHERE campaign_id=? AND scope_type=? AND scope_ref=?',(str(campaign_id),str(scope_type),str(scope_ref))).fetchone()
        return dict(r)

    def set_internal_target_fields(self,campaign_id,scope_type,scope_ref,fields):
        self.get_internal_target(campaign_id,scope_type,scope_ref)
        allowed={'campaign_review_priority','channel_review_priority','content_review_flag','campaign_followup_flag','schedule_review_flag','budget_review_proposal'}
        if not fields or any(k not in allowed for k in fields): raise ValueError('OPTIMIZATION_INTERNAL_FIELD_FORBIDDEN')
        parts=[]; vals=[]
        for k,v in fields.items(): parts.append(k+'=?'); vals.append(v)
        parts.append('updated_at=?'); vals.append(self._now()); vals.extend([str(campaign_id),str(scope_type),str(scope_ref)])
        with self._connect() as c: c.execute('UPDATE governed_optimization_internal_targets SET '+','.join(parts)+' WHERE campaign_id=? AND scope_type=? AND scope_ref=?',vals); c.commit()
        return self.get_internal_target(campaign_id,scope_type,scope_ref)

    def append_audit(self, optimization_id, campaign_id, event_type, payload=None):
        with self._connect() as c:
            _portable_audit_event_id = execute_insert_returning_id(c, 'INSERT INTO governed_optimization_audit_events(optimization_id,campaign_id,event_type,payload_json,created_at) VALUES (?,?,?,?,?)', (str(optimization_id), str(campaign_id), str(event_type), json.dumps(payload or {}, sort_keys=True, default=str), self._now()), identity_column='audit_event_id')
            c.commit()
            return _portable_audit_event_id

    def list_audit(self,optimization_id):
        with self._connect() as c: rows=c.execute('SELECT * FROM governed_optimization_audit_events WHERE optimization_id=? ORDER BY audit_event_id',(str(optimization_id),)).fetchall()
        out=[]
        for r in rows: d=dict(r); d['payload']=json.loads(d.pop('payload_json')); out.append(d)
        return out
