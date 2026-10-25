# -*- coding: utf-8 -*-
"""MVP-2A-R1: campaign_operations_store inserted-id contract on SQLite and (simulated) PostgreSQL."""
import re
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _store(td):
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    base = MemoryStore(str(Path(td) / 'r1.db'))
    base.create_campaign({'campaign_id': 'R1-C1', 'title': 'R1', 'objective': 'o', 'status': 'DRAFT', 'priority': 'NORMAL'})
    base.create_campaign({'campaign_id': 'R1-C2', 'title': 'R1b', 'objective': 'o', 'status': 'DRAFT', 'priority': 'NORMAL'})
    ops = CampaignOperationsStore(base)
    ops.initialize_campaign('R1-C1', instruction='r1', instruction_hash='r1hash')
    from campaign_template_service import CampaignTemplateService
    CampaignTemplateService(ops).seed_default_templates()   # FK target for template audit events
    ops.template_id = ops.list_templates()[0]['template_id']
    return base, ops


def _calls(ops):
    """Every insert-returning-id method with the PK column it must return."""
    receipt = {'channel': 'WORDPRESS', 'adapter_id': 'a', 'provider_reference': 'p', 'delivery_status': 'SIMULATED',
               'execution_mode': 'NO_NETWORK', 'external_delivery': 'NO_EXTERNAL_DELIVERY', 'network_used': False}
    return [
        ('audit_event_id', 'marketing_campaign_audit_events', lambda: ops.append_audit_event('R1-C1', 'T', 'SYSTEM', 'X', {})),
        ('approval_id', 'marketing_campaign_approvals', lambda: ops.add_approval('R1-C1', 'BRIEF_APPROVAL', 'APPROVED', 'CEO')),
        ('escalation_id', 'marketing_campaign_escalations', lambda: ops.add_escalation('R1-C1', 'R', 'QA_BLOCK_REVIEW')),
        ('mock_receipt_id', 'marketing_campaign_mock_receipts', lambda: ops.add_mock_receipt('R1-C1', dict(receipt))),
        ('summary_id', 'marketing_campaign_summaries', lambda: ops.add_summary('R1-C1', 'COMPLETED', {'k': 1})),
        ('schedule_id', 'marketing_campaign_schedules', lambda: ops.insert_schedule('R1-C1', 'WORDPRESS', None, '2026-11-01T09:00:00+00:00', ['09:00', '18:00'])),
        ('channel_approval_id', 'marketing_campaign_channel_approvals', lambda: ops.record_channel_approval('R1-C1', 'WORDPRESS', 'APPROVED', 'CEO')),
        ('amendment_id', 'marketing_campaign_amendments', lambda: ops.create_amendment('R1-C1', 'CEO', {'a': 1}, 'why')),
        ('impact_id', 'marketing_campaign_amendment_impacts', lambda: ops.record_amendment_impact(1, 'TASK', 'T1', {'i': 1})),
        ('extension_id', 'marketing_campaign_deadline_extensions', lambda: ops.create_deadline_extension('R1-C1', '2026-11-01', '2026-11-05', 3600, {'r': 1})),
        ('template_audit_id', 'marketing_campaign_template_audit_events', lambda: ops.append_template_audit_event(ops.template_id, 'CREATED', 'CEO', {})),
        ('confirmation_id', 'marketing_campaign_similarity_confirmations', lambda: ops.create_similarity_confirmation('R1-C1', 'R1-C2', 0.8)),
    ]


def _id_of(result, col):
    if isinstance(result, dict):
        return result.get(col)
    return result


def test_no_lastrowid_left_in_campaign_operations_store():
    src = (ROOT / 'campaign_operations_store.py').read_text(encoding='utf-8')
    require('lastrowid' not in src, 'MVP2A_R1_LASTROWID_REMAINING_0_PASS')
    require(src.count('execute_insert_returning_id(') == 12, 'MVP2A_R1_TWELVE_SITES_USE_HELPER_PASS')


def test_sqlite_returns_same_integer_ids_as_the_rows():
    with tempfile.TemporaryDirectory() as td:
        base, ops = _store(td)
        for col, table, call in _calls(ops):
            first = _id_of(call(), col)
            second = _id_of(call(), col)
            with base._connect() as conn:
                maxid = conn.execute('SELECT MAX(%s) FROM %s' % (col, table)).fetchone()[0]
            require(isinstance(first, int) and isinstance(second, int), 'MVP2A_R1_SQLITE_%s_INT_PASS' % col)
            require(second == first + 1 and second == maxid, 'MVP2A_R1_SQLITE_%s_MATCHES_ROW_PASS' % col)


class _FakeCursor:
    def __init__(self, sql, new_id):
        self.sql, self.new_id = sql, new_id
        self.rowcount = 1

    def fetchone(self):
        if re.search(r'\bRETURNING\b', self.sql, re.I):
            return (self.new_id,)          # psycopg default tuple rows
        return (3,)

    def fetchall(self):
        return []


class _FakePgConnection:
    """Mimics StoreConnectionAdapter for PostgreSQL: no cursor.lastrowid attribute at all."""

    def __init__(self, log, new_id):
        self.config = SimpleNamespace(is_postgres=True, is_sqlite=False)
        self.log, self.new_id = log, new_id

    def execute(self, sql, parameters=()):
        self.log.append((sql, tuple(parameters)))
        return _FakeCursor(sql, self.new_id)

    def commit(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_postgres_path_uses_returning_and_passes_the_id_through():
    with tempfile.TemporaryDirectory() as td:
        base, ops = _store(td)
        new_id = 777
        for col, table, call in _calls(ops):
            log = []
            ops._connect = lambda log=log: _FakePgConnection(log, new_id)
            try:
                result = call()
            except Exception:
                result = None   # follow-up SELECT on the fake returns tuples; the INSERT is what matters
            inserts = [(s, p) for s, p in log if re.match(r'\s*INSERT\s+INTO\s+%s\b' % table, s, re.I)]
            require(len(inserts) == 1, 'MVP2A_R1_PG_%s_ONE_INSERT_PASS' % col)
            sql = inserts[0][0].strip().rstrip(';')
            require(re.search(r'RETURNING\s+%s$' % col, sql, re.I) is not None, 'MVP2A_R1_PG_%s_RETURNING_PASS' % col)
            if result is not None and isinstance(result, dict) and col in result:
                require(result[col] == new_id, 'MVP2A_R1_PG_%s_RETURNED_ID_PASS' % col)
            else:
                # id flowed into the follow-up read (get_schedule/get_amendment/... use the new id)
                follow = [p for s, p in log if s is not inserts[0][0] and not s.lstrip().upper().startswith('INSERT')]
                require(any(new_id in p or str(new_id) in map(str, p) for p in follow) or result == new_id,
                        'MVP2A_R1_PG_%s_ID_FLOWS_PASS' % col)
        del ops._connect


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
