# -*- coding: utf-8 -*-
from __future__ import annotations
import json
from datetime import datetime, timezone
from src.foundations.campaign_contracts import CampaignStatus, TaskOperationStatus
from database_sql import execute_insert_returning_id  # portable inserted-id helper (SQLite + PostgreSQL)


class CampaignOperationsStore:
    def __init__(self, base_store):
        self.base_store = base_store
        self.db_path = base_store.db_path
        self._initialize()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _connect(self):
        return self.base_store._connect()

    def _initialize(self):
        with self._connect() as conn:
            conn.executescript('''
            CREATE TABLE IF NOT EXISTS marketing_campaign_operations (
                campaign_id TEXT PRIMARY KEY,
                instruction TEXT NOT NULL DEFAULT '',
                instruction_hash TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL,
                progress REAL NOT NULL DEFAULT 0,
                retry_count INTEGER NOT NULL DEFAULT 0,
                revision_count INTEGER NOT NULL DEFAULT 0,
                paused_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_campaign_ops_instruction_hash
              ON marketing_campaign_operations(instruction_hash)
              WHERE instruction_hash <> '';
            CREATE TABLE IF NOT EXISTS marketing_campaign_task_operations (
                task_id TEXT PRIMARY KEY,
                task_version INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'PLANNED',
                retry_count INTEGER NOT NULL DEFAULT 0,
                revision_count INTEGER NOT NULL DEFAULT 0,
                result_ref TEXT NOT NULL DEFAULT '',
                last_error_code TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                FOREIGN KEY(task_id) REFERENCES marketing_tasks(task_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_queue (
                queue_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                execution_attempt INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL,
                claimed_by TEXT,
                claimed_at TEXT,
                lease_expires_at TEXT,
                result_ref TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(task_id, execution_attempt),
                FOREIGN KEY(task_id) REFERENCES marketing_tasks(task_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_approvals (
                approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                approval_type TEXT NOT NULL,
                decision TEXT NOT NULL,
                approver_id TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_qa_history (
                qa_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                decision TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                revision_no INTEGER NOT NULL DEFAULT 0,
                responsible_task_keys_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_escalations (
                escalation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                task_id TEXT,
                reason TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'HIGH',
                action_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                recommended_action TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                resolved_by TEXT,
                resolution TEXT NOT NULL DEFAULT '',
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_mock_receipts (
                mock_receipt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                channel TEXT NOT NULL,
                adapter_id TEXT NOT NULL,
                provider_reference TEXT NOT NULL,
                delivery_status TEXT NOT NULL,
                execution_mode TEXT NOT NULL DEFAULT 'NO_NETWORK',
                external_delivery TEXT NOT NULL DEFAULT 'NO_EXTERNAL_DELIVERY',
                network_used INTEGER NOT NULL DEFAULT 0,
                receipt_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_summaries (
                summary_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                summary_version INTEGER NOT NULL DEFAULT 1,
                final_status TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(campaign_id, summary_version),
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS marketing_campaign_audit_events (
                audit_event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                task_id TEXT,
                event_type TEXT NOT NULL,
                actor_type TEXT NOT NULL,
                actor_id TEXT NOT NULL,
                payload_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
            );
            ''')
            conn.commit()

    def initialize_campaign(self, campaign_id, instruction='', instruction_hash=''):
        if self.base_store.get_campaign(campaign_id) is None:
            raise ValueError('CAMPAIGN_NOT_FOUND')
        now = self._now()
        with self._connect() as conn:
            conn.execute('''INSERT OR IGNORE INTO marketing_campaign_operations
                (campaign_id,instruction,instruction_hash,status,created_at,updated_at)
                VALUES (?,?,?,?,?,?)''',
                (str(campaign_id), str(instruction), str(instruction_hash), CampaignStatus.WAITING_APPROVAL, now, now))
            conn.commit()
        return self.get_campaign_operation(campaign_id)

    def get_campaign_operation(self, campaign_id):
        with self._connect() as conn:
            row = conn.execute('SELECT * FROM marketing_campaign_operations WHERE campaign_id=?',(str(campaign_id),)).fetchone()
        return dict(row) if row else None

    def update_campaign_operation_status(self, campaign_id, status):
        now=self._now()
        with self._connect() as conn:
            conn.execute('UPDATE marketing_campaign_operations SET status=?,updated_at=? WHERE campaign_id=?',(str(status),now,str(campaign_id)))
            conn.commit()
        return self.get_campaign_operation(campaign_id)

    def initialize_task(self, task_id, task_version=1):
        if self.base_store.get_campaign_task(task_id) is None:
            raise ValueError('TASK_NOT_FOUND')
        with self._connect() as conn:
            conn.execute('''INSERT OR IGNORE INTO marketing_campaign_task_operations
                (task_id,task_version,status,updated_at) VALUES (?,?,?,?)''',
                (str(task_id),int(task_version),TaskOperationStatus.PLANNED,self._now()))
            conn.commit()
        return self.get_task_operation(task_id)

    def get_task_operation(self, task_id):
        with self._connect() as conn:
            row=conn.execute('SELECT * FROM marketing_campaign_task_operations WHERE task_id=?',(str(task_id),)).fetchone()
        return dict(row) if row else None

    def update_task_operation(self, task_id, *, status=None, retry_count=None, revision_count=None, result_ref=None, last_error_code=None):
        current=self.get_task_operation(task_id)
        if current is None: raise ValueError('TASK_OPERATION_NOT_FOUND')
        values={
            'status': current['status'] if status is None else status,
            'retry_count': current['retry_count'] if retry_count is None else retry_count,
            'revision_count': current['revision_count'] if revision_count is None else revision_count,
            'result_ref': current['result_ref'] if result_ref is None else result_ref,
            'last_error_code': current['last_error_code'] if last_error_code is None else last_error_code,
        }
        with self._connect() as conn:
            conn.execute('''UPDATE marketing_campaign_task_operations SET status=?,retry_count=?,revision_count=?,result_ref=?,last_error_code=?,updated_at=? WHERE task_id=?''',
                         (values['status'],values['retry_count'],values['revision_count'],values['result_ref'],values['last_error_code'],self._now(),str(task_id)))
            conn.commit()
        return self.get_task_operation(task_id)

    def append_audit_event(self,campaign_id,event_type,actor_type,actor_id,payload=None,task_id=None):
        now=self._now(); payload=payload or {}
        with self._connect() as conn:
            eid=execute_insert_returning_id(conn,'''INSERT INTO marketing_campaign_audit_events(campaign_id,task_id,event_type,actor_type,actor_id,payload_json,created_at) VALUES(?,?,?,?,?,?,?)''',
                             (str(campaign_id),task_id,str(event_type),str(actor_type),str(actor_id),json.dumps(payload,sort_keys=True,ensure_ascii=False),now),identity_column='audit_event_id'); conn.commit()
        return {'audit_event_id':eid,'campaign_id':str(campaign_id),'event_type':str(event_type),'created_at':now}

    def list_audit_events(self,campaign_id):
        with self._connect() as conn:
            rows=conn.execute('SELECT * FROM marketing_campaign_audit_events WHERE campaign_id=? ORDER BY audit_event_id',(str(campaign_id),)).fetchall()
        out=[]
        for row in rows:
            item=dict(row); item['payload']=json.loads(item.pop('payload_json') or '{}'); out.append(item)
        return out

    def add_approval(self,campaign_id,approval_type,decision,approver_id,note=''):
        now=self._now()
        with self._connect() as conn:
            aid=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_approvals(campaign_id,approval_type,decision,approver_id,note,created_at) VALUES(?,?,?,?,?,?)',
                (str(campaign_id),str(approval_type),str(decision),str(approver_id),str(note),now),identity_column='approval_id'); conn.commit()
        return {'approval_id':aid,'campaign_id':str(campaign_id),'approval_type':approval_type,'decision':decision,'approver_id':approver_id,'created_at':now}

    def list_approvals(self,campaign_id):
        with self._connect() as conn:
            return [dict(r) for r in conn.execute('SELECT * FROM marketing_campaign_approvals WHERE campaign_id=? ORDER BY approval_id',(str(campaign_id),)).fetchall()]

    def add_escalation(self,campaign_id,reason,action_type,task_id=None,severity='HIGH',recommended_action=''):
        now=self._now()
        with self._connect() as conn:
            eid=execute_insert_returning_id(conn,'''INSERT INTO marketing_campaign_escalations(campaign_id,task_id,reason,severity,action_type,recommended_action,created_at) VALUES(?,?,?,?,?,?,?)''',
                (str(campaign_id),task_id,str(reason),str(severity),str(action_type),str(recommended_action),now),identity_column='escalation_id'); conn.commit()
        return {'escalation_id':eid,'campaign_id':str(campaign_id),'reason':reason,'action_type':action_type,'status':'OPEN'}

    def list_escalations(self,campaign_id=None,open_only=False):
        q='SELECT * FROM marketing_campaign_escalations'; params=[]; where=[]
        if campaign_id is not None: where.append('campaign_id=?'); params.append(str(campaign_id))
        if open_only: where.append("status='OPEN'")
        if where: q+=' WHERE '+' AND '.join(where)
        q+=' ORDER BY escalation_id'
        with self._connect() as conn: return [dict(r) for r in conn.execute(q,params).fetchall()]

    def resolve_escalations(self,campaign_id,action_type,actor_id,resolution):
        now=self._now()
        with self._connect() as conn:
            cur=conn.execute("UPDATE marketing_campaign_escalations SET status='RESOLVED',resolved_at=?,resolved_by=?,resolution=? WHERE campaign_id=? AND action_type=? AND status='OPEN'",
                (now,str(actor_id),str(resolution),str(campaign_id),str(action_type)))
            conn.commit()
            count=cur.rowcount
        if count:
            self.append_audit_event(campaign_id,'ESCALATION_RESOLVED','SYSTEM',actor_id,{'action_type':str(action_type),'resolution':str(resolution),'count':count})
        return count

    def close(self):
        return None

def _add_mock_receipt(self,campaign_id,receipt):
    now=self._now()
    with self._connect() as conn:
        rid=execute_insert_returning_id(conn,'''INSERT INTO marketing_campaign_mock_receipts(campaign_id,channel,adapter_id,provider_reference,delivery_status,execution_mode,external_delivery,network_used,receipt_json,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)''',(
            str(campaign_id),str(receipt['channel']),str(receipt['adapter_id']),str(receipt['provider_reference']),str(receipt['delivery_status']),str(receipt['execution_mode']),str(receipt['external_delivery']),1 if receipt.get('network_used') else 0,json.dumps(receipt,sort_keys=True,ensure_ascii=False),now),identity_column='mock_receipt_id'); conn.commit()
    out=dict(receipt); out['mock_receipt_id']=rid; out['created_at']=now; return out

def _list_mock_receipts(self,campaign_id):
    with self._connect() as conn:
        rows=conn.execute('SELECT * FROM marketing_campaign_mock_receipts WHERE campaign_id=? ORDER BY mock_receipt_id',(str(campaign_id),)).fetchall()
    out=[]
    for r in rows:
        item=json.loads(r['receipt_json']); item['mock_receipt_id']=r['mock_receipt_id']; item['created_at']=r['created_at']; out.append(item)
    return out

def _add_summary(self,campaign_id,final_status,summary):
    with self._connect() as conn:
        v=conn.execute('SELECT COALESCE(MAX(summary_version),0)+1 FROM marketing_campaign_summaries WHERE campaign_id=?',(str(campaign_id),)).fetchone()[0]
        sid=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_summaries(campaign_id,summary_version,final_status,summary_json,created_at) VALUES(?,?,?,?,?)',(str(campaign_id),v,str(final_status),json.dumps(summary,sort_keys=True,ensure_ascii=False),self._now()),identity_column='summary_id'); conn.commit()
    out=dict(summary); out['summary_id']=sid; out['summary_version']=v; return out

def _latest_summary(self,campaign_id):
    with self._connect() as conn:
        row=conn.execute('SELECT * FROM marketing_campaign_summaries WHERE campaign_id=? ORDER BY summary_version DESC LIMIT 1',(str(campaign_id),)).fetchone()
    if not row: return None
    out=json.loads(row['summary_json']); out['summary_id']=row['summary_id']; out['summary_version']=row['summary_version']; out['final_status']=row['final_status']; return out

CampaignOperationsStore.add_mock_receipt=_add_mock_receipt
CampaignOperationsStore.list_mock_receipts=_list_mock_receipts
CampaignOperationsStore.add_summary=_add_summary
CampaignOperationsStore.get_latest_summary=_latest_summary

# Phase 4-B persistence extensions --------------------------------------------
def _phase4b_initialize(self):
    with self._connect() as conn:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS marketing_campaign_templates (
            template_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'DRAFT',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_template_audit_events (
            template_audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            template_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            payload_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(template_id) REFERENCES marketing_campaign_templates(template_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_template_versions (
            template_version_id TEXT PRIMARY KEY,
            template_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            defaults_json TEXT NOT NULL DEFAULT '{}',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(template_id, version),
            FOREIGN KEY(template_id) REFERENCES marketing_campaign_templates(template_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_template_pins (
            campaign_id TEXT PRIMARY KEY,
            template_id TEXT NOT NULL,
            template_version_id TEXT NOT NULL,
            pinned_at TEXT NOT NULL,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_signatures (
            campaign_id TEXT PRIMARY KEY,
            idempotency_key TEXT NOT NULL UNIQUE,
            signature_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_similarity_confirmations (
            confirmation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL,
            similar_campaign_id TEXT NOT NULL,
            similarity_score REAL NOT NULL,
            decision TEXT NOT NULL DEFAULT 'PENDING',
            approver_id TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            decided_at TEXT,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_channel_plans (
            campaign_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            frequency_json TEXT NOT NULL DEFAULT '{}',
            windows_json TEXT NOT NULL DEFAULT '[]',
            approved_snapshot INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(campaign_id, channel),
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_schedules (
            schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            task_id TEXT,
            scheduled_at TEXT NOT NULL,
            window_json TEXT NOT NULL DEFAULT '[]',
            status TEXT NOT NULL DEFAULT 'SCHEDULED',
            reason TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_channel_approvals (
            channel_approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            decision TEXT NOT NULL,
            approver_id TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_amendments (
            amendment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL,
            amendment_version INTEGER NOT NULL,
            requested_by TEXT NOT NULL,
            changes_json TEXT NOT NULL DEFAULT '{}',
            reason TEXT NOT NULL DEFAULT '',
            decision TEXT NOT NULL DEFAULT 'PENDING',
            approver_id TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            decided_at TEXT,
            UNIQUE(campaign_id, amendment_version),
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_amendment_impacts (
            impact_id INTEGER PRIMARY KEY AUTOINCREMENT,
            amendment_id INTEGER NOT NULL,
            impact_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            impact_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY(amendment_id) REFERENCES marketing_campaign_amendments(amendment_id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marketing_campaign_deadline_extensions (
            extension_id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id TEXT NOT NULL,
            current_end_at TEXT NOT NULL,
            proposed_end_at TEXT NOT NULL,
            minimum_extension_seconds INTEGER NOT NULL,
            reason_json TEXT NOT NULL DEFAULT '{}',
            decision TEXT NOT NULL DEFAULT 'PENDING',
            approver_id TEXT NOT NULL DEFAULT '',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            decided_at TEXT,
            FOREIGN KEY(campaign_id) REFERENCES marketing_campaigns(campaign_id) ON DELETE CASCADE
        );
        ''')
        conn.commit()

_old_initialize = CampaignOperationsStore._initialize
def _initialize_phase4b(self):
    _old_initialize(self)
    _phase4b_initialize(self)
CampaignOperationsStore._initialize = _initialize_phase4b


def _create_template(self, template_id, title, created_by):
    now=self._now()
    with self._connect() as conn:
        conn.execute('INSERT INTO marketing_campaign_templates(template_id,title,status,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?)',
                     (str(template_id),str(title),'DRAFT',str(created_by),now,now)); conn.commit()
    return self.get_template(template_id)

def _get_template(self, template_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_templates WHERE template_id=?',(str(template_id),)).fetchone()
    return dict(row) if row else None

def _list_templates(self,status=None):
    q='SELECT * FROM marketing_campaign_templates'; p=[]
    if status: q+=' WHERE status=?'; p=[str(status).upper()]
    q+=' ORDER BY created_at,template_id'
    with self._connect() as conn: return [dict(r) for r in conn.execute(q,p).fetchall()]

def _set_template_status(self,template_id,new_status,actor_id,note=None):
    status=str(new_status).upper()
    if status not in {'DRAFT','ACTIVE','INACTIVE'}: raise ValueError('TEMPLATE_STATUS_INVALID')
    with self._connect() as conn:
        cur=conn.execute('UPDATE marketing_campaign_templates SET status=?,updated_at=? WHERE template_id=?',(status,self._now(),str(template_id))); conn.commit()
    if cur.rowcount==0: raise ValueError('TEMPLATE_NOT_FOUND')
    return self.get_template(template_id)

def _create_template_version(self,template_id,defaults,created_by):
    if self.get_template(template_id) is None: raise ValueError('TEMPLATE_NOT_FOUND')
    with self._connect() as conn:
        v=conn.execute('SELECT COALESCE(MAX(version),0)+1 FROM marketing_campaign_template_versions WHERE template_id=?',(str(template_id),)).fetchone()[0]
        vid=f'{template_id}:v{v}'
        conn.execute('INSERT INTO marketing_campaign_template_versions(template_version_id,template_id,version,defaults_json,created_by,created_at) VALUES(?,?,?,?,?,?)',
                     (vid,str(template_id),v,json.dumps(defaults,sort_keys=True,ensure_ascii=False),str(created_by),self._now())); conn.commit()
    return self.get_template_version(vid)

def _get_template_version(self,version_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_template_versions WHERE template_version_id=?',(str(version_id),)).fetchone()
    if not row: return None
    d=dict(row); d['defaults']=json.loads(d.pop('defaults_json') or '{}'); return d

def _get_latest_active_version(self,template_id):
    t=self.get_template(template_id)
    if not t or t['status']!='ACTIVE': return None
    with self._connect() as conn: row=conn.execute('SELECT template_version_id FROM marketing_campaign_template_versions WHERE template_id=? ORDER BY version DESC LIMIT 1',(str(template_id),)).fetchone()
    return self.get_template_version(row['template_version_id']) if row else None

def _set_campaign_template_pin(self,campaign_id,template_id,version_id):
    existing=self.get_campaign_template_pin(campaign_id)
    if existing:
        if existing['template_id']!=str(template_id) or existing['template_version_id']!=str(version_id): raise ValueError('CAMPAIGN_TEMPLATE_PIN_IMMUTABLE')
        return existing
    if self.base_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
    v=self.get_template_version(version_id)
    if not v or v['template_id']!=str(template_id): raise ValueError('TEMPLATE_VERSION_INVALID')
    with self._connect() as conn:
        conn.execute('INSERT INTO marketing_campaign_template_pins(campaign_id,template_id,template_version_id,pinned_at) VALUES(?,?,?,?)',(str(campaign_id),str(template_id),str(version_id),self._now())); conn.commit()
    return self.get_campaign_template_pin(campaign_id)

def _get_campaign_template_pin(self,campaign_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_template_pins WHERE campaign_id=?',(str(campaign_id),)).fetchone()
    return dict(row) if row else None

def _upsert_channel_plan(self,campaign_id,channel,frequency,windows,approved_snapshot=False,allow_amendment=False):
    from src.foundations.campaign_contracts import validate_channel
    ch=validate_channel(channel); now=self._now()
    existing=self.list_channel_plans(campaign_id,ch)
    if existing:
        current=existing[0]
        changed=(current.get('frequency')!=frequency or current.get('windows')!=windows)
        if current.get('approved_snapshot') and changed and not allow_amendment:
            raise ValueError('CHANNEL_PLAN_AMENDMENT_REQUIRED')
    sql=("INSERT INTO marketing_campaign_channel_plans(campaign_id,channel,frequency_json,windows_json,approved_snapshot,updated_at) "
         "VALUES(?,?,?,?,?,?) ON CONFLICT(campaign_id,channel) DO UPDATE SET frequency_json=excluded.frequency_json,"
         "windows_json=excluded.windows_json,approved_snapshot=excluded.approved_snapshot,updated_at=excluded.updated_at")
    with self._connect() as conn:
        conn.execute(sql,(str(campaign_id),ch,json.dumps(frequency,sort_keys=True),json.dumps(windows),1 if approved_snapshot else 0,now)); conn.commit()
    return self.list_channel_plans(campaign_id,ch)[0]

def _list_channel_plans(self,campaign_id,channel=None):
    q='SELECT * FROM marketing_campaign_channel_plans WHERE campaign_id=?'; p=[str(campaign_id)]
    if channel: q+=' AND channel=?'; p.append(str(channel).upper())
    q+=' ORDER BY channel'
    with self._connect() as conn: rows=conn.execute(q,p).fetchall()
    out=[]
    for r in rows:
        d=dict(r); d['frequency']=json.loads(d.pop('frequency_json')); d['windows']=json.loads(d.pop('windows_json')); d['approved_snapshot']=bool(d['approved_snapshot']); out.append(d)
    return out

def _insert_schedule(self,campaign_id,channel,task_id,scheduled_at,window):
    from src.foundations.campaign_contracts import validate_channel
    ch=validate_channel(channel); now=self._now()
    with self._connect() as conn:
        sid=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_schedules(campaign_id,channel,task_id,scheduled_at,window_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(str(campaign_id),ch,task_id,str(scheduled_at),json.dumps(window),now,now),identity_column='schedule_id'); conn.commit()
    return self.get_schedule(sid)

def _get_schedule(self,schedule_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_schedules WHERE schedule_id=?',(int(schedule_id),)).fetchone()
    if not row:return None
    d=dict(row); d['window']=json.loads(d.pop('window_json')); return d

def _list_schedules(self,campaign_id,channel=None):
    q='SELECT * FROM marketing_campaign_schedules WHERE campaign_id=?'; p=[str(campaign_id)]
    if channel:q+=' AND channel=?';p.append(str(channel).upper())
    q+=' ORDER BY scheduled_at,schedule_id'
    with self._connect() as conn: rows=conn.execute(q,p).fetchall()
    return [dict(r,window=json.loads(r['window_json'])) for r in rows]

def _update_schedule(self,schedule_id,scheduled_at,reason=''):
    with self._connect() as conn:
        conn.execute('UPDATE marketing_campaign_schedules SET scheduled_at=?,reason=?,updated_at=? WHERE schedule_id=?',(str(scheduled_at),str(reason),self._now(),int(schedule_id))); conn.commit()
    return self.get_schedule(schedule_id)

def _record_channel_approval(self,campaign_id,channel,decision,approver_id,note=''):
    from src.foundations.campaign_contracts import validate_channel
    ch=validate_channel(channel); dec=str(decision).upper()
    if dec not in {'APPROVED','HOLD','REJECTED'}: raise ValueError('CHANNEL_APPROVAL_DECISION_INVALID')
    with self._connect() as conn:
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_channel_approvals(campaign_id,channel,decision,approver_id,note,created_at) VALUES(?,?,?,?,?,?)',(str(campaign_id),ch,dec,str(approver_id),str(note),self._now()),identity_column='channel_approval_id'); conn.commit()
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_channel_approvals WHERE channel_approval_id=?',(i,)).fetchone()
    return dict(row)

def _latest_channel_approval(self,campaign_id,channel):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_channel_approvals WHERE campaign_id=? AND channel=? ORDER BY channel_approval_id DESC LIMIT 1',(str(campaign_id),str(channel).upper())).fetchone()
    return dict(row) if row else None

def _create_amendment(self,campaign_id,requested_by,changes,reason):
    with self._connect() as conn:
        v=conn.execute('SELECT COALESCE(MAX(amendment_version),1)+1 FROM marketing_campaign_amendments WHERE campaign_id=?',(str(campaign_id),)).fetchone()[0]
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_amendments(campaign_id,amendment_version,requested_by,changes_json,reason,created_at) VALUES(?,?,?,?,?,?)',(str(campaign_id),v,str(requested_by),json.dumps(changes,sort_keys=True),str(reason),self._now()),identity_column='amendment_id'); conn.commit()
    return self.get_amendment(i)

def _get_amendment(self,amendment_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_amendments WHERE amendment_id=?',(int(amendment_id),)).fetchone()
    if not row:return None
    d=dict(row); d['changes']=json.loads(d.pop('changes_json')); return d

def _record_amendment_impact(self,amendment_id,impact_type,entity_id,impact):
    with self._connect() as conn:
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_amendment_impacts(amendment_id,impact_type,entity_id,impact_json,created_at) VALUES(?,?,?,?,?)',(int(amendment_id),str(impact_type),str(entity_id),json.dumps(impact,sort_keys=True),self._now()),identity_column='impact_id'); conn.commit()
    return {'impact_id':i,'amendment_id':int(amendment_id),'impact_type':str(impact_type),'entity_id':str(entity_id),'impact':impact}

def _set_amendment_decision(self,amendment_id,decision,approver_id,note=''):
    with self._connect() as conn:
        conn.execute('UPDATE marketing_campaign_amendments SET decision=?,approver_id=?,note=?,decided_at=? WHERE amendment_id=?',(str(decision).upper(),str(approver_id),str(note),self._now(),int(amendment_id))); conn.commit()
    return self.get_amendment(amendment_id)

def _create_deadline_extension(self,campaign_id,current_end_at,proposed_end_at,minimum_extension_seconds,reason):
    with self._connect() as conn:
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_deadline_extensions(campaign_id,current_end_at,proposed_end_at,minimum_extension_seconds,reason_json,created_at) VALUES(?,?,?,?,?,?)',(str(campaign_id),str(current_end_at),str(proposed_end_at),int(minimum_extension_seconds),json.dumps(reason,sort_keys=True),self._now()),identity_column='extension_id'); conn.commit()
    return self.get_deadline_extension(i)

def _get_deadline_extension(self,extension_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_deadline_extensions WHERE extension_id=?',(int(extension_id),)).fetchone()
    if not row:return None
    d=dict(row); d['reason']=json.loads(d.pop('reason_json')); return d

def _set_deadline_extension_decision(self,extension_id,decision,approver_id,note=''):
    with self._connect() as conn:
        conn.execute('UPDATE marketing_campaign_deadline_extensions SET decision=?,approver_id=?,note=?,decided_at=? WHERE extension_id=?',(str(decision).upper(),str(approver_id),str(note),self._now(),int(extension_id))); conn.commit()
    return self.get_deadline_extension(extension_id)


def _append_template_audit_event(self,template_id,event_type,actor_id,payload=None):
    with self._connect() as conn:
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_template_audit_events(template_id,event_type,actor_id,payload_json,created_at) VALUES(?,?,?,?,?)',(str(template_id),str(event_type),str(actor_id),json.dumps(payload or {},sort_keys=True,ensure_ascii=False),self._now()),identity_column='template_audit_id'); conn.commit()
    return {'template_audit_id':i,'template_id':str(template_id),'event_type':str(event_type),'actor_id':str(actor_id)}

def _list_template_audit_events(self,template_id):
    with self._connect() as conn: rows=conn.execute('SELECT * FROM marketing_campaign_template_audit_events WHERE template_id=? ORDER BY template_audit_id',(str(template_id),)).fetchall()
    out=[]
    for r in rows:
        d=dict(r); d['payload']=json.loads(d.pop('payload_json') or '{}'); out.append(d)
    return out


def _register_campaign_signature(self,campaign_id,idempotency_key,signature):
    with self._connect() as conn:
        try:
            conn.execute('INSERT INTO marketing_campaign_signatures(campaign_id,idempotency_key,signature_json,created_at) VALUES(?,?,?,?)',(str(campaign_id),str(idempotency_key),json.dumps(signature,sort_keys=True,ensure_ascii=False),self._now())); conn.commit()
        except Exception as exc:
            if 'UNIQUE' in str(exc).upper(): raise ValueError('CAMPAIGN_SIGNATURE_DUPLICATE') from exc
            raise
    return self.get_campaign_signature(campaign_id)

def _get_campaign_signature(self,campaign_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_signatures WHERE campaign_id=?',(str(campaign_id),)).fetchone()
    if not row:return None
    d=dict(row); d['signature']=json.loads(d.pop('signature_json') or '{}'); return d

def _list_campaign_signatures(self):
    with self._connect() as conn: rows=conn.execute('SELECT * FROM marketing_campaign_signatures ORDER BY created_at,campaign_id').fetchall()
    out=[]
    for r in rows:
        d=dict(r); d['signature']=json.loads(d.pop('signature_json') or '{}'); out.append(d)
    return out

def _create_similarity_confirmation(self,campaign_id,similar_campaign_id,similarity_score):
    with self._connect() as conn:
        i=execute_insert_returning_id(conn,'INSERT INTO marketing_campaign_similarity_confirmations(campaign_id,similar_campaign_id,similarity_score,created_at) VALUES(?,?,?,?)',(str(campaign_id),str(similar_campaign_id),float(similarity_score),self._now()),identity_column='confirmation_id'); conn.commit()
    return self.get_similarity_confirmation(i)

def _get_similarity_confirmation(self,confirmation_id):
    with self._connect() as conn: row=conn.execute('SELECT * FROM marketing_campaign_similarity_confirmations WHERE confirmation_id=?',(int(confirmation_id),)).fetchone()
    return dict(row) if row else None

def _get_pending_similarity_confirmation(self,campaign_id):
    with self._connect() as conn: row=conn.execute("SELECT * FROM marketing_campaign_similarity_confirmations WHERE campaign_id=? AND decision='PENDING' ORDER BY confirmation_id DESC LIMIT 1",(str(campaign_id),)).fetchone()
    return dict(row) if row else None

def _decide_similarity_confirmation(self,confirmation_id,decision,approver_id,note=''):
    if str(approver_id).upper()!='CEO': raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_CEO_REQUIRED')
    dec=str(decision).upper()
    if dec not in {'APPROVED','REJECTED'}: raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_DECISION_INVALID')
    row=self.get_similarity_confirmation(confirmation_id)
    if row is None: raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_NOT_FOUND')
    if row['decision']!='PENDING': raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_ALREADY_DECIDED')
    with self._connect() as conn:
        conn.execute('UPDATE marketing_campaign_similarity_confirmations SET decision=?,approver_id=?,note=?,decided_at=? WHERE confirmation_id=?',(dec,str(approver_id),str(note),self._now(),int(confirmation_id))); conn.commit()
    self.append_audit_event(row['campaign_id'],'SIMILAR_CAMPAIGN_'+dec,'CEO',approver_id,{'confirmation_id':int(confirmation_id),'similar_campaign_id':row['similar_campaign_id'],'similarity_score':row['similarity_score']})
    return self.get_similarity_confirmation(confirmation_id)

for _name,_fn in {
'register_campaign_signature':_register_campaign_signature,'get_campaign_signature':_get_campaign_signature,'list_campaign_signatures':_list_campaign_signatures,
'create_similarity_confirmation':_create_similarity_confirmation,'get_similarity_confirmation':_get_similarity_confirmation,'get_pending_similarity_confirmation':_get_pending_similarity_confirmation,'decide_similarity_confirmation':_decide_similarity_confirmation,
'append_template_audit_event':_append_template_audit_event,'list_template_audit_events':_list_template_audit_events,
'create_template':_create_template,'get_template':_get_template,'list_templates':_list_templates,'set_template_status':_set_template_status,
'create_template_version':_create_template_version,'get_template_version':_get_template_version,'get_latest_active_version':_get_latest_active_version,
'set_campaign_template_pin':_set_campaign_template_pin,'get_campaign_template_pin':_get_campaign_template_pin,
'upsert_channel_plan':_upsert_channel_plan,'list_channel_plans':_list_channel_plans,
'insert_schedule':_insert_schedule,'get_schedule':_get_schedule,'list_schedules':_list_schedules,'update_schedule':_update_schedule,
'record_channel_approval':_record_channel_approval,'get_latest_channel_approval':_latest_channel_approval,
'create_amendment':_create_amendment,'get_amendment':_get_amendment,'record_amendment_impact':_record_amendment_impact,'set_amendment_decision':_set_amendment_decision,
'create_deadline_extension':_create_deadline_extension,'get_deadline_extension':_get_deadline_extension,'set_deadline_extension_decision':_set_deadline_extension_decision,
}.items(): setattr(CampaignOperationsStore,_name,_fn)
