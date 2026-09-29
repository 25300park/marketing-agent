# -*- coding: utf-8 -*-
import json,sqlite3,uuid
from datetime import datetime,timezone
from memory_store import _AutoClosingConnection
from database_sql import open_store_connection, execute_insert_or_replace
class ProductionActivationStore:
 def __init__(self,db_or_store):
  self.base_store=db_or_store if hasattr(db_or_store,'_connect') else None; self.db_path=getattr(db_or_store,'db_path',str(db_or_store)); self.initialize()
 def _connect(self):
  if self.base_store is not None:return self.base_store._connect()
  c=open_store_connection(self.db_path,factory=_AutoClosingConnection);c.row_factory=sqlite3.Row;return c
 @staticmethod
 def _now():return datetime.now(timezone.utc).isoformat()
 def initialize(self):
  with self._connect() as c:
   c.executescript('''
CREATE TABLE IF NOT EXISTS production_activation_state (id INTEGER PRIMARY KEY CHECK(id=1), global_state TEXT NOT NULL, emergency_reason TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS provider_activation_state (provider TEXT PRIMARY KEY,state TEXT NOT NULL,credential_health TEXT NOT NULL DEFAULT 'UNKNOWN',provider_health TEXT NOT NULL DEFAULT 'UNKNOWN',current_promotion_approval_id TEXT NOT NULL DEFAULT '',last_preflight TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS provider_health_snapshots (snapshot_id TEXT PRIMARY KEY,provider TEXT NOT NULL,health_type TEXT NOT NULL,health_state TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS production_activation_requests (request_id TEXT PRIMARY KEY,request_type TEXT NOT NULL,provider TEXT NOT NULL DEFAULT '',requested_by TEXT NOT NULL,requester_role TEXT NOT NULL,evidence_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS production_activation_approvals (approval_id TEXT PRIMARY KEY,request_id TEXT NOT NULL,provider TEXT NOT NULL DEFAULT '',approved_by TEXT NOT NULL,approver_role TEXT NOT NULL,decision TEXT NOT NULL,reason TEXT NOT NULL,expires_at TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS provider_promotion_requests (promotion_id TEXT PRIMARY KEY,provider TEXT NOT NULL,requested_by TEXT NOT NULL,requester_role TEXT NOT NULL,canary_evidence_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS provider_promotion_approvals (promotion_approval_id TEXT PRIMARY KEY,promotion_id TEXT NOT NULL,provider TEXT NOT NULL,approved_by TEXT NOT NULL,approver_role TEXT NOT NULL,reason TEXT NOT NULL,expires_at TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS production_preflight_results (preflight_id TEXT PRIMARY KEY,provider TEXT NOT NULL,result TEXT NOT NULL,payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS production_activation_audit_events (audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,event_type TEXT NOT NULL,provider TEXT NOT NULL DEFAULT '',payload_json TEXT NOT NULL,created_at TEXT NOT NULL);
''')
   c.execute("INSERT OR IGNORE INTO production_activation_state(id,global_state,updated_at) VALUES(1,'DISABLED',?)",(self._now(),));c.commit()
 def global_state(self):
  with self._connect() as c:return dict(c.execute('SELECT * FROM production_activation_state WHERE id=1').fetchone())
 def set_global(self,state,reason=''):
  with self._connect() as c:c.execute('UPDATE production_activation_state SET global_state=?,emergency_reason=?,updated_at=? WHERE id=1',(state,reason,self._now()));c.commit()
  return self.global_state()
 def provider_state(self,p):
  with self._connect() as c:r=c.execute('SELECT * FROM provider_activation_state WHERE provider=?',(p,)).fetchone();return dict(r) if r else None
 def upsert_provider(self, p, state=None, credential_health=None, provider_health=None, promotion_id=None, last_preflight=None):
     old = self.provider_state(p) or {'state': 'NOT_CONFIGURED', 'credential_health': 'UNKNOWN', 'provider_health': 'UNKNOWN', 'current_promotion_approval_id': '', 'last_preflight': ''}
     vals = (p, state or old['state'], credential_health or old['credential_health'], provider_health or old['provider_health'], promotion_id if promotion_id is not None else old['current_promotion_approval_id'], last_preflight if last_preflight is not None else old['last_preflight'], self._now())
     with self._connect() as c:
         execute_insert_or_replace(c, table='provider_activation_state', columns=('provider', 'state', 'credential_health', 'provider_health', 'current_promotion_approval_id', 'last_preflight', 'updated_at'), values=vals, conflict_columns=('provider',))
         c.commit()
     return self.provider_state(p)
 def append(self,table,row,id_field):
  r=dict(row);r[id_field]=r.get(id_field) or str(uuid.uuid4());r['created_at']=r.get('created_at') or self._now(); cols=','.join(r);qs=','.join('?' for _ in r)
  with self._connect() as c:c.execute(f'INSERT INTO {table}({cols}) VALUES({qs})',tuple(r.values()));c.commit()
  return r
 def audit(self,event_type,provider='',payload=None):
  with self._connect() as c:
   c.execute('INSERT INTO production_activation_audit_events(event_type,provider,payload_json,created_at) VALUES(?,?,?,?)',(event_type,provider,json.dumps(payload or {},ensure_ascii=False),self._now()));c.commit()
  return {'event_type':event_type,'provider':provider}
 def list_providers(self):
  with self._connect() as c:return [dict(x) for x in c.execute('SELECT * FROM provider_activation_state ORDER BY provider').fetchall()]
