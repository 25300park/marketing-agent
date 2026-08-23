# -*- coding: utf-8 -*-
from __future__ import annotations

_ACTION_FIELDS={
    'CAMPAIGN_PRIORITY_ADJUSTMENT':'campaign_review_priority',
    'CHANNEL_PRIORITY_ADJUSTMENT':'channel_review_priority',
    'CONTENT_REVIEW_FLAG':'content_review_flag',
    'CAMPAIGN_REVIEW_FLAG':'campaign_followup_flag',
    'SCHEDULE_REVIEW_FLAG':'schedule_review_flag',
    'BUDGET_REVIEW_PROPOSAL':'budget_review_proposal',
}


def verify_internal_action(store, optimization, receipt):
    current=store.get_internal_target(optimization['campaign_id'],optimization.get('scope_type') or 'CAMPAIGN',optimization.get('scope_ref') or 'CAMPAIGN')
    expected=dict(receipt.get('after_state') or {})
    action=optimization['action_type']; field=_ACTION_FIELDS.get(action)
    if not field:return {'verified':False,'reason':'UNSUPPORTED_ACTION','current_state':current}
    if current.get(field)!=expected.get(field):return {'verified':False,'reason':'EXPECTED_STATE_MISMATCH','current_state':current}
    before=dict(receipt.get('before_state') or {})
    protected={'campaign_review_priority','channel_review_priority','content_review_flag','campaign_followup_flag','schedule_review_flag','budget_review_proposal'}-{field}
    if any(current.get(k)!=before.get(k) for k in protected):return {'verified':False,'reason':'UNRELATED_FIELD_CHANGED','current_state':current}
    return {'verified':True,'reason':'','current_state':current}
