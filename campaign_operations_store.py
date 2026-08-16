# -*- coding: utf-8 -*-
from __future__ import annotations
import json
from datetime import datetime, timezone
from campaign_contracts import CampaignStatus, TaskOperationStatus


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
            cur=conn.execute('''INSERT INTO marketing_campaign_audit_events(campaign_id,task_id,event_type,actor_type,actor_id,payload_json,created_at) VALUES(?,?,?,?,?,?,?)''',
                             (str(campaign_id),task_id,str(event_type),str(actor_type),str(actor_id),json.dumps(payload,sort_keys=True,ensure_ascii=False),now))
            conn.commit(); eid=cur.lastrowid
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
            cur=conn.execute('INSERT INTO marketing_campaign_approvals(campaign_id,approval_type,decision,approver_id,note,created_at) VALUES(?,?,?,?,?,?)',
                (str(campaign_id),str(approval_type),str(decision),str(approver_id),str(note),now)); conn.commit(); aid=cur.lastrowid
        return {'approval_id':aid,'campaign_id':str(campaign_id),'approval_type':approval_type,'decision':decision,'approver_id':approver_id,'created_at':now}

    def list_approvals(self,campaign_id):
        with self._connect() as conn:
            return [dict(r) for r in conn.execute('SELECT * FROM marketing_campaign_approvals WHERE campaign_id=? ORDER BY approval_id',(str(campaign_id),)).fetchall()]

    def add_escalation(self,campaign_id,reason,action_type,task_id=None,severity='HIGH',recommended_action=''):
        now=self._now()
        with self._connect() as conn:
            cur=conn.execute('''INSERT INTO marketing_campaign_escalations(campaign_id,task_id,reason,severity,action_type,recommended_action,created_at) VALUES(?,?,?,?,?,?,?)''',
                (str(campaign_id),task_id,str(reason),str(severity),str(action_type),str(recommended_action),now)); conn.commit(); eid=cur.lastrowid
        return {'escalation_id':eid,'campaign_id':str(campaign_id),'reason':reason,'action_type':action_type,'status':'OPEN'}

    def list_escalations(self,campaign_id=None,open_only=False):
        q='SELECT * FROM marketing_campaign_escalations'; params=[]; where=[]
        if campaign_id is not None: where.append('campaign_id=?'); params.append(str(campaign_id))
        if open_only: where.append("status='OPEN'")
        if where: q+=' WHERE '+' AND '.join(where)
        q+=' ORDER BY escalation_id'
        with self._connect() as conn: return [dict(r) for r in conn.execute(q,params).fetchall()]

    def close(self):
        return None

def _add_mock_receipt(self,campaign_id,receipt):
    now=self._now()
    with self._connect() as conn:
        cur=conn.execute('''INSERT INTO marketing_campaign_mock_receipts(campaign_id,channel,adapter_id,provider_reference,delivery_status,execution_mode,external_delivery,network_used,receipt_json,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)''',(
            str(campaign_id),str(receipt['channel']),str(receipt['adapter_id']),str(receipt['provider_reference']),str(receipt['delivery_status']),str(receipt['execution_mode']),str(receipt['external_delivery']),1 if receipt.get('network_used') else 0,json.dumps(receipt,sort_keys=True,ensure_ascii=False),now)); conn.commit(); rid=cur.lastrowid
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
        cur=conn.execute('INSERT INTO marketing_campaign_summaries(campaign_id,summary_version,final_status,summary_json,created_at) VALUES(?,?,?,?,?)',(str(campaign_id),v,str(final_status),json.dumps(summary,sort_keys=True,ensure_ascii=False),self._now())); conn.commit(); sid=cur.lastrowid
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
