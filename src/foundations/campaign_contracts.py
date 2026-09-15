# -*- coding: utf-8 -*-
from __future__ import annotations


class CampaignStatus:
    DRAFT = 'DRAFT'
    WAITING_APPROVAL = 'WAITING_APPROVAL'
    APPROVED = 'APPROVED'
    PLANNED = 'PLANNED'
    RUNNING = 'RUNNING'
    WAITING_FINAL_APPROVAL = 'WAITING_FINAL_APPROVAL'
    PUBLISHING = 'PUBLISHING'
    COMPLETED = 'COMPLETED'
    PAUSED = 'PAUSED'
    ESCALATED = 'ESCALATED'
    CANCELLED = 'CANCELLED'
    FAILED = 'FAILED'


class TaskOperationStatus:
    PLANNED = 'PLANNED'
    QUEUED = 'QUEUED'
    CLAIMED = 'CLAIMED'
    RUNNING = 'RUNNING'
    WAITING_QA = 'WAITING_QA'
    REVISING = 'REVISING'
    RETRY_WAIT = 'RETRY_WAIT'
    ESCALATED = 'ESCALATED'
    SUPERSEDED = 'SUPERSEDED'
    FAILED = 'FAILED'
    CANCELLED = 'CANCELLED'
    SKIPPED = 'SKIPPED'
    COMPLETED = 'COMPLETED'


class QueueStatus:
    SCHEDULED = 'SCHEDULED'
    QUEUED = 'QUEUED'
    CLAIMED = 'CLAIMED'
    DISPATCHED = 'DISPATCHED'
    COMPLETED = 'COMPLETED'
    RETRY_WAIT = 'RETRY_WAIT'
    LEASE_EXPIRED = 'LEASE_EXPIRED'
    CANCELLED = 'CANCELLED'
    FAILED = 'FAILED'


class ApprovalType:
    BRIEF_APPROVAL = 'BRIEF_APPROVAL'
    FINAL_PUBLISH_APPROVAL = 'FINAL_PUBLISH_APPROVAL'
    AMENDMENT_APPROVAL = 'AMENDMENT_APPROVAL'


class QaDecision:
    PASS = 'PASS'
    REVISE = 'REVISE'
    BLOCK = 'BLOCK'


CAMPAIGN_PROGRESS_WEIGHTS = {
    'brief': 10.0,
    'planning': 15.0,
    'production': 40.0,
    'qa': 15.0,
    'final_approval': 10.0,
    'mock_publish': 10.0,
}


def calculate_campaign_progress(stage_progress):
    total = 0.0
    for stage, weight in CAMPAIGN_PROGRESS_WEIGHTS.items():
        value = float(stage_progress.get(stage, 0.0))
        value = max(0.0, min(1.0, value))
        total += weight * value
    return round(total, 2)

# Phase 4-B automated campaign contracts --------------------------------------
PHASE4B_CHANNELS = ('WORDPRESS', 'FACEBOOK', 'INSTAGRAM', 'TELEGRAM', 'YOUTUBE', 'TIKTOK')
CAMPAIGN_PRIORITIES = ('HIGH', 'NORMAL', 'LOW')
CHANNEL_STATES = (
    'PLANNED', 'CONTENT_READY', 'QA_PASS', 'WAITING_APPROVAL',
    'WAITING_CHANNEL_APPROVAL', 'APPROVED', 'HOLD', 'MOCK_PUBLISHED',
    'BLOCKED', 'CANCELLED', 'SUPERSEDED',
)


def validate_campaign_priority(value):
    normalized = str(value or '').strip().upper()
    if normalized not in CAMPAIGN_PRIORITIES:
        raise ValueError('CAMPAIGN_PRIORITY_INVALID')
    return normalized


def validate_channel(value):
    normalized = str(value or '').strip().upper()
    if normalized not in PHASE4B_CHANNELS:
        raise ValueError('CAMPAIGN_CHANNEL_INVALID')
    return normalized


def validate_channel_state(value):
    normalized = str(value or '').strip().upper()
    if normalized not in CHANNEL_STATES:
        raise ValueError('CAMPAIGN_CHANNEL_STATE_INVALID')
    return normalized
