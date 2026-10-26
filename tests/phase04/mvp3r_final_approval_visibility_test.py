# -*- coding: utf-8 -*-
"""MVP-3R: a campaign at WAITING_FINAL_APPROVAL that already has the CEO FINAL_PUBLISH_APPROVAL row is shown as
approved (not "Awaiting CEO review") and no longer raises the 24h FINAL_APPROVAL_REQUIRED action.
The operation status itself stays WAITING_FINAL_APPROVAL (canonical; publishing moves it on)."""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _ui_label(snap):
    """Run workspace.html's own finalApproved/campaignLabel functions in node."""
    html = (ROOT / 'workspace.html').read_text(encoding='utf-8')
    fns = [re.search(r'  function %s\(snap\)\{.*?\n  \}\n' % name, html, re.S) for name in ('finalApproved', 'campaignLabel')]
    assert all(fns), 'MVP3R_UI_FUNCTIONS_FOUND'
    script = ''.join(f.group(0) for f in fns) + '\nprocess.stdout.write(campaignLabel(%s));' % json.dumps(snap)
    out = subprocess.run(['node', '-e', script], capture_output=True, encoding='utf-8', check=True)
    return out.stdout


def test_ui_label():
    waiting = {'operation': {'status': 'WAITING_FINAL_APPROVAL'}, 'approvals': [
        {'approval_type': 'BRIEF_APPROVAL', 'decision': 'APPROVED'}]}
    require(_ui_label(waiting) == 'Awaiting CEO review', 'MVP3R_UI_NO_APPROVAL_AWAITING_REVIEW_PASS')
    approved = dict(waiting, approvals=waiting['approvals'] + [{'approval_type': 'FINAL_PUBLISH_APPROVAL', 'decision': 'APPROVED'}])
    require(_ui_label(approved) == 'CEO approved — not published', 'MVP3R_UI_APPROVED_NOT_PUBLISHED_PASS')
    require(_ui_label({'operation': {'status': 'RUNNING'}, 'approvals': approved['approvals']}) == 'Running',
            'MVP3R_UI_OTHER_STATUSES_UNCHANGED_PASS')
    require(_ui_label({'operation': {'status': 'WAITING_FINAL_APPROVAL'}}) == 'Awaiting CEO review',
            'MVP3R_UI_MISSING_APPROVALS_SAFE_PASS')


def _stores():
    from memory_store import MemoryStore
    from campaign_operations_store import CampaignOperationsStore
    td = tempfile.TemporaryDirectory()
    base = MemoryStore(os.path.join(td.name, 'test.db'))
    return td, base, CampaignOperationsStore(base)


def _waiting_24h(base, ops, cid):
    base.create_campaign({'campaign_id': cid, 'title': 'MVP3R', 'objective': 'test', 'status': 'DRAFT', 'priority': 'NORMAL',
                          'owner_agent_id': '01', 'created_by': 'CEO', 'start_at': '2026-10-01T09:00:00+08:00',
                          'due_at': '2026-12-31T18:00:00+08:00', 'metadata': {}})
    ops.initialize_campaign(cid, 'goal', 'hash-' + cid)
    ops.update_campaign_operation_status(cid, 'WAITING_FINAL_APPROVAL')
    old = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    with ops._connect() as conn:
        conn.execute('UPDATE marketing_campaign_operations SET updated_at=? WHERE campaign_id=?', (old, cid)); conn.commit()


def test_action_required_24h():
    from campaign_dashboard_service import CampaignDashboardService
    from campaign_approval_service import CampaignApprovalService
    td, base, ops = _stores()
    try:
        svc = CampaignDashboardService(base); svc.ops_store = ops
        now = datetime.now(timezone.utc)
        _waiting_24h(base, ops, 'CMP-MVP3R-A')
        acts = svc.phase4b_action_required('CMP-MVP3R-A', now=now)
        require(any(a['action_type'] == 'FINAL_APPROVAL_REQUIRED' for a in acts), 'MVP3R_24H_NO_APPROVAL_ALERTS_PASS')

        _waiting_24h(base, ops, 'CMP-MVP3R-B')
        CampaignApprovalService(ops).approve_final_publish('CMP-MVP3R-B', 'CEO', 'approved')
        with ops._connect() as conn:   # approval must not be what suppresses the alert via updated_at
            old = (now - timedelta(hours=25)).isoformat()
            conn.execute('UPDATE marketing_campaign_operations SET updated_at=? WHERE campaign_id=?', (old, 'CMP-MVP3R-B')); conn.commit()
        acts = svc.phase4b_action_required('CMP-MVP3R-B', now=now)
        require(not any(a['action_type'] == 'FINAL_APPROVAL_REQUIRED' for a in acts), 'MVP3R_24H_APPROVED_NO_ALERT_PASS')
        require(ops.get_campaign_operation('CMP-MVP3R-B')['status'] == 'WAITING_FINAL_APPROVAL', 'MVP3R_STATUS_STAYS_CANONICAL_PASS')
        require(ops.list_mock_receipts('CMP-MVP3R-B') == [], 'MVP3R_NO_PUBLISH_TRIGGERED_PASS')
    finally:
        td.cleanup()


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
