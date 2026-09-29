# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib,json,sqlite3,uuid
from datetime import datetime,timezone
from src.foundations.marketing_metric_contracts import validate_metric_event,validate_live_metric_event,validate_intelligence_state
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_returning_id

class MarketingMetricStore:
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
        conn=open_store_connection(self.db_path, factory=_AutoClosingConnection); conn.row_factory=sqlite3.Row; return conn
    def initialize(self):
        with self._connect() as conn:
            conn.executescript('''
CREATE TABLE IF NOT EXISTS marketing_metric_definitions (definition_name TEXT NOT NULL, definition_version TEXT NOT NULL, definition_json TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(definition_name,definition_version));
CREATE TABLE IF NOT EXISTS marketing_metric_simulation_runs (simulation_run_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,simulator_version TEXT NOT NULL,seed TEXT NOT NULL,status TEXT NOT NULL,started_at TEXT NOT NULL,completed_at TEXT,UNIQUE(campaign_id,simulator_version,seed));
CREATE TABLE IF NOT EXISTS marketing_metric_events (metric_event_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,channel TEXT NOT NULL,content_ref TEXT NOT NULL DEFAULT '',metric_type TEXT NOT NULL,metric_value REAL NOT NULL,occurred_at TEXT NOT NULL,source_type TEXT NOT NULL,source_ref TEXT NOT NULL DEFAULT '',simulation_run_id TEXT NOT NULL DEFAULT '',confidence REAL NOT NULL,quality TEXT NOT NULL,idempotency_key TEXT NOT NULL UNIQUE,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_metric_snapshots (snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,dimension TEXT NOT NULL,scope_key TEXT NOT NULL,snapshot_json TEXT NOT NULL,definition_version TEXT NOT NULL,source_type TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_campaign_kpi_snapshots (snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_key TEXT NOT NULL,snapshot_json TEXT NOT NULL,definition_version TEXT NOT NULL,source_type TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_channel_kpi_snapshots (snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_key TEXT NOT NULL,snapshot_json TEXT NOT NULL,definition_version TEXT NOT NULL,source_type TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_content_kpi_snapshots (snapshot_id TEXT PRIMARY KEY,campaign_id TEXT NOT NULL,scope_key TEXT NOT NULL,snapshot_json TEXT NOT NULL,definition_version TEXT NOT NULL,source_type TEXT NOT NULL,calculated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_intelligence_state (campaign_id TEXT PRIMARY KEY,state TEXT NOT NULL,last_error TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marketing_intelligence_audit_events (audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id TEXT NOT NULL,event_type TEXT NOT NULL,payload_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
'''); conn.commit()
    def put_definition(self,name,version,definition):
        with self._connect() as conn:
            conn.execute('INSERT OR IGNORE INTO marketing_metric_definitions VALUES (?,?,?,?)',(name,version,json.dumps(definition,sort_keys=True),self._now())); conn.commit()
    def create_simulation_run(self,campaign_id,simulator_version,seed):
        run_id=hashlib.sha256(f'{campaign_id}|{simulator_version}|{seed}'.encode()).hexdigest()[:32]; now=self._now()
        with self._connect() as conn:
            conn.execute('INSERT OR IGNORE INTO marketing_metric_simulation_runs VALUES (?,?,?,?,?,?,NULL)',(run_id,str(campaign_id),simulator_version,seed,'RUNNING',now)); conn.commit()
            row=conn.execute('SELECT * FROM marketing_metric_simulation_runs WHERE simulation_run_id=?',(run_id,)).fetchone()
        return dict(row)
    def complete_simulation_run(self,simulation_run_id,status):
        with self._connect() as conn:
            conn.execute('UPDATE marketing_metric_simulation_runs SET status=?,completed_at=? WHERE simulation_run_id=?',(status,self._now(),simulation_run_id)); conn.commit(); row=conn.execute('SELECT * FROM marketing_metric_simulation_runs WHERE simulation_run_id=?',(simulation_run_id,)).fetchone()
        return dict(row) if row else None
    @staticmethod
    def metric_event_idempotency_key(event):
        raw='|'.join(str(event.get(k,'')) for k in ('campaign_id','channel','content_ref','metric_type','occurred_at','simulation_run_id'))
        return hashlib.sha256(raw.encode()).hexdigest()
    def _append_metric_event_validated(self,event,validator):
        e=validator(event); key=e.get('idempotency_key') or self.metric_event_idempotency_key(e); eid=e.get('metric_event_id') or str(uuid.uuid4()); now=self._now()
        payload=(eid,str(e['campaign_id']),e['channel'],str(e.get('content_ref') or ''),e['metric_type'],e['metric_value'],str(e['occurred_at']),e['source_type'],str(e.get('source_ref') or ''),str(e.get('simulation_run_id') or ''),e['confidence'],e['quality'],key,now)
        with self._connect() as conn:
            existing=conn.execute('SELECT * FROM marketing_metric_events WHERE idempotency_key=?',(key,)).fetchone()
            if existing:
                old=dict(existing)
                if float(old['metric_value'])!=float(e['metric_value']) or old['metric_type']!=e['metric_type']: raise ValueError('METRIC_EVENT_IDEMPOTENCY_CONFLICT')
                return old
            conn.execute('INSERT INTO marketing_metric_events VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',payload); conn.commit(); row=conn.execute('SELECT * FROM marketing_metric_events WHERE metric_event_id=?',(eid,)).fetchone()
        self.append_audit(str(e['campaign_id']),'METRIC_EVENT_RECORDED',{'metric_event_id':eid,'metric_type':e['metric_type'],'source_type':e['source_type']})
        return dict(row)

    def append_metric_event(self,event):
        return self._append_metric_event_validated(
            event,
            validate_metric_event,
        )

    def append_live_metric_event(self,event):
        return self._append_metric_event_validated(
            event,
            validate_live_metric_event,
        )
    def list_metric_events(self,*,campaign_id=None,channel=None,content_ref=None):
        clauses=[]; params=[]
        if campaign_id is not None: clauses.append('campaign_id=?'); params.append(str(campaign_id))
        if channel is not None: clauses.append('channel=?'); params.append(str(channel).upper())
        if content_ref is not None: clauses.append('content_ref=?'); params.append(str(content_ref))
        q='SELECT * FROM marketing_metric_events'+((' WHERE '+' AND '.join(clauses)) if clauses else '')+' ORDER BY occurred_at,metric_event_id'
        with self._connect() as conn: rows=conn.execute(q,params).fetchall()
        return [dict(r) for r in rows]
    def save_metric_snapshot(self,snapshot):
        sid=str(uuid.uuid4()); now=snapshot.get('calculated_at') or self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO marketing_metric_snapshots VALUES (?,?,?,?,?,?,?,?)',(sid,str(snapshot['campaign_id']),snapshot['dimension'],str(snapshot['scope_key']),json.dumps(snapshot['metrics'],sort_keys=True),snapshot.get('definition_version','v1'),snapshot.get('source_type','SIMULATED'),now)); conn.commit()
        self.append_audit(str(snapshot['campaign_id']),'METRIC_SNAPSHOT_CREATED',{'snapshot_id':sid,'dimension':snapshot['dimension']})
        return {'snapshot_id':sid,**snapshot,'calculated_at':now}
    def save_kpi_snapshot(self,scope,snapshot):
        table={'CAMPAIGN':'marketing_campaign_kpi_snapshots','CHANNEL':'marketing_channel_kpi_snapshots','CONTENT':'marketing_content_kpi_snapshots'}[scope]
        sid=str(uuid.uuid4()); now=self._now()
        with self._connect() as conn:
            conn.execute(f'INSERT INTO {table} VALUES (?,?,?,?,?,?,?)',(sid,str(snapshot['campaign_id']),str(snapshot['scope_key']),json.dumps(snapshot['kpis'],sort_keys=True),snapshot.get('definition_version','v1'),snapshot.get('source_type','SIMULATED'),now)); conn.commit()
        self.append_audit(str(snapshot['campaign_id']),'KPI_SNAPSHOT_CREATED',{'snapshot_id':sid,'scope':scope})
        return {'snapshot_id':sid,**snapshot,'calculated_at':now}
    def set_state(self,campaign_id,state,last_error=''):
        state=validate_intelligence_state(state); now=self._now()
        with self._connect() as conn:
            conn.execute('INSERT INTO marketing_intelligence_state VALUES (?,?,?,?) ON CONFLICT(campaign_id) DO UPDATE SET state=excluded.state,last_error=excluded.last_error,updated_at=excluded.updated_at',(str(campaign_id),state,str(last_error),now)); conn.commit()
        return self.get_state(campaign_id)
    def get_state(self,campaign_id):
        with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_intelligence_state WHERE campaign_id=?',(str(campaign_id),)).fetchone()
        return dict(row) if row else {'campaign_id':str(campaign_id),'state':'NOT_READY','last_error':''}
    def append_audit(self, campaign_id, event_type, payload=None):
        with self._connect() as conn:
            _portable_audit_event_id = execute_insert_returning_id(conn, 'INSERT INTO marketing_intelligence_audit_events(campaign_id,event_type,payload_json,created_at) VALUES (?,?,?,?)', (str(campaign_id), event_type, json.dumps(payload or {}, sort_keys=True), self._now()), identity_column='audit_event_id')
            conn.commit()
        return _portable_audit_event_id
    def list_audit(self,campaign_id):
        with self._connect() as conn: rows=conn.execute('SELECT * FROM marketing_intelligence_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        return [dict(r) for r in rows]
    def list_simulation_runs(self,campaign_id=None):
        with self._connect() as conn:
            rows=conn.execute('SELECT * FROM marketing_metric_simulation_runs'+(' WHERE campaign_id=?' if campaign_id is not None else '')+' ORDER BY started_at',((str(campaign_id),) if campaign_id is not None else ())).fetchall()
        return [dict(r) for r in rows]
