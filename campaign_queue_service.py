# -*- coding: utf-8 -*-
from __future__ import annotations
from datetime import datetime, timezone
from src.foundations.campaign_contracts import QueueStatus, TaskOperationStatus
from database_sql import begin_write_transaction  # portable BEGIN (SQLite IMMEDIATE / PostgreSQL)

class CampaignQueueService:
    def __init__(self, ops_store, max_concurrency=3): self.store=ops_store; self.max_concurrency=max_concurrency
    @staticmethod
    def _iso(value=None):
        return (value or datetime.now(timezone.utc)).isoformat()
    def enqueue(self,task_id):
        op=self.store.get_task_operation(task_id)
        if op is None: raise ValueError('TASK_OPERATION_NOT_FOUND')
        now=self._iso()
        with self.store._connect() as conn:
            latest=conn.execute('SELECT * FROM marketing_campaign_queue WHERE task_id=? ORDER BY execution_attempt DESC LIMIT 1',(task_id,)).fetchone()
            if latest is not None and latest['status'] == QueueStatus.QUEUED:
                row=latest
            else:
                attempt=(int(latest['execution_attempt'])+1) if latest is not None else 1
                conn.execute('INSERT INTO marketing_campaign_queue(task_id,execution_attempt,status,created_at,updated_at) VALUES(?,?,?,?,?)',(task_id,attempt,QueueStatus.QUEUED,now,now)); conn.commit()
                row=conn.execute('SELECT * FROM marketing_campaign_queue WHERE task_id=? AND execution_attempt=?',(task_id,attempt)).fetchone()
        self.store.update_task_operation(task_id,status=TaskOperationStatus.QUEUED)
        return dict(row)
    def active_claim_count(self):
        with self.store._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM marketing_campaign_queue WHERE status='CLAIMED'").fetchone()[0]
    def claim_next(self,worker_id,now=None,lease_seconds=300):
        from datetime import timedelta
        now=now or datetime.now(timezone.utc)
        if self.active_claim_count() >= self.max_concurrency: return None
        with self.store._connect() as conn:
            begin_write_transaction(conn)
            row=conn.execute("SELECT q.* FROM marketing_campaign_queue q JOIN marketing_tasks t ON t.task_id=q.task_id JOIN marketing_campaign_operations c ON c.campaign_id=t.campaign_id WHERE q.status='QUEUED' AND c.status NOT IN ('PAUSED','CANCELLED','ESCALATED') ORDER BY q.queue_id LIMIT 1").fetchone()
            if row is None: conn.commit(); return None
            lease=(now+timedelta(seconds=lease_seconds)).isoformat()
            conn.execute("UPDATE marketing_campaign_queue SET status='CLAIMED',claimed_by=?,claimed_at=?,lease_expires_at=?,updated_at=? WHERE queue_id=?",(worker_id,now.isoformat(),lease,now.isoformat(),row['queue_id'])); conn.commit()
            claimed=conn.execute('SELECT * FROM marketing_campaign_queue WHERE queue_id=?',(row['queue_id'],)).fetchone()
        self.store.update_task_operation(claimed['task_id'],status=TaskOperationStatus.CLAIMED)
        return dict(claimed)
    def complete(self,queue_id,result_ref):
        with self.store._connect() as conn:
            row=conn.execute('SELECT * FROM marketing_campaign_queue WHERE queue_id=?',(queue_id,)).fetchone()
            if not row: raise ValueError('QUEUE_ITEM_NOT_FOUND')
            conn.execute("UPDATE marketing_campaign_queue SET status='COMPLETED',result_ref=?,updated_at=? WHERE queue_id=?",(str(result_ref),self._iso(),queue_id)); conn.commit()
        self.store.update_task_operation(row['task_id'],status=TaskOperationStatus.COMPLETED,result_ref=str(result_ref))
        return self.get(queue_id)
    def get(self,queue_id):
        with self.store._connect() as conn:
            row=conn.execute('SELECT * FROM marketing_campaign_queue WHERE queue_id=?',(queue_id,)).fetchone()
        return dict(row) if row else None
    def recover_expired(self,now=None):
        now=now or datetime.now(timezone.utc); recovered=[]
        with self.store._connect() as conn:
            rows=conn.execute("SELECT * FROM marketing_campaign_queue WHERE status='CLAIMED' AND lease_expires_at IS NOT NULL AND lease_expires_at < ?",(now.isoformat(),)).fetchall()
        for row in rows:
            op=self.store.get_task_operation(row['task_id'])
            if op.get('result_ref'):
                with self.store._connect() as conn:
                    conn.execute("UPDATE marketing_campaign_queue SET status='COMPLETED',result_ref=?,updated_at=? WHERE queue_id=?",(op['result_ref'],self._iso(now),row['queue_id'])); conn.commit()
                recovered.append(self.get(row['queue_id'])); continue
            retry=int(op['retry_count'])+1
            if retry <= 1:
                self.store.update_task_operation(row['task_id'],status=TaskOperationStatus.RETRY_WAIT,retry_count=retry,last_error_code='LEASE_EXPIRED')
                status=QueueStatus.RETRY_WAIT
            else:
                self.store.update_task_operation(row['task_id'],status=TaskOperationStatus.ESCALATED,retry_count=retry,last_error_code='LEASE_EXPIRED')
                status=QueueStatus.FAILED
            with self.store._connect() as conn:
                conn.execute('UPDATE marketing_campaign_queue SET status=?,error_code=?,updated_at=? WHERE queue_id=?',(status,'LEASE_EXPIRED',self._iso(now),row['queue_id'])); conn.commit()
            recovered.append(self.get(row['queue_id']))
        return recovered

def _fail(self, queue_id, error_code):
    row=self.get(queue_id)
    if row is None: raise ValueError('QUEUE_ITEM_NOT_FOUND')
    op=self.store.get_task_operation(row['task_id'])
    retry=int(op['retry_count'])+1
    if retry <= 1:
        task_status=TaskOperationStatus.RETRY_WAIT; queue_status=QueueStatus.RETRY_WAIT
    else:
        task_status=TaskOperationStatus.ESCALATED; queue_status=QueueStatus.FAILED
    self.store.update_task_operation(row['task_id'],status=task_status,retry_count=retry,last_error_code=str(error_code))
    with self.store._connect() as conn:
        conn.execute('UPDATE marketing_campaign_queue SET status=?,error_code=?,updated_at=? WHERE queue_id=?',(queue_status,str(error_code),self._iso(),queue_id)); conn.commit()
    return self.get(queue_id)
CampaignQueueService.fail = _fail

# Phase 4-B priority-aware Claim ordering ------------------------------------
_phase4a_claim_next = CampaignQueueService.claim_next
def _phase4b_claim_next(self,worker_id,now=None,lease_seconds=300):
    from datetime import timedelta, datetime, timezone
    from campaign_priority_service import CampaignPriorityService
    now=now or datetime.now(timezone.utc)
    if self.active_claim_count() >= self.max_concurrency: return None
    pri=CampaignPriorityService()
    with self.store._connect() as conn:
        begin_write_transaction(conn)
        rows=conn.execute("""SELECT q.*, t.priority AS task_priority, c.status AS campaign_status
        FROM marketing_campaign_queue q
        JOIN marketing_tasks t ON t.task_id=q.task_id
        JOIN marketing_campaign_operations c ON c.campaign_id=t.campaign_id
        WHERE q.status='QUEUED' AND c.status NOT IN ('PAUSED','CANCELLED','ESCALATED')
        ORDER BY q.queue_id""").fetchall()
        if not rows: conn.commit(); return None
        candidates=[]
        for row in rows:
            d=dict(row)
            try: queued=datetime.fromisoformat(d['created_at'])
            except Exception: queued=now
            if queued.tzinfo is None: queued=queued.replace(tzinfo=timezone.utc)
            d['_key']=pri.sort_key(priority=d.get('task_priority') or 'NORMAL',queued_at=queued,claim_at=now,sequence=int(d['queue_id']))
            candidates.append(d)
        candidates.sort(key=lambda x:x['_key'])
        chosen=candidates[0]
        lease=(now+timedelta(seconds=lease_seconds)).isoformat()
        conn.execute("UPDATE marketing_campaign_queue SET status='CLAIMED',claimed_by=?,claimed_at=?,lease_expires_at=?,updated_at=? WHERE queue_id=?",(worker_id,now.isoformat(),lease,now.isoformat(),chosen['queue_id'])); conn.commit()
        claimed=conn.execute('SELECT * FROM marketing_campaign_queue WHERE queue_id=?',(chosen['queue_id'],)).fetchone()
    self.store.update_task_operation(claimed['task_id'],status=TaskOperationStatus.CLAIMED)
    return dict(claimed)
CampaignQueueService.claim_next=_phase4b_claim_next
