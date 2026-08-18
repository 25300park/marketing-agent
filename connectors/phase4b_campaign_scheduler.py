# -*- coding: utf-8 -*-
from __future__ import annotations
import os
import threading
import time

_LOCK = threading.RLock()
_STOP = threading.Event()
_THREAD = None
_LAST_RESULT = None


def _interval_seconds():
    raw = str(os.getenv('PHASE4B_AUTOMATION_INTERVAL_SECONDS', '60')).strip()
    try:
        value = int(raw)
    except ValueError:
        value = 60
    return max(5, min(value, 3600))


def _enabled():
    raw = str(os.getenv('PHASE4B_AUTOMATION_ENABLED', '1')).strip().lower()
    return raw not in {'0','false','no','off'}


def _loop():
    global _LAST_RESULT
    from memory_store import memory_store
    from campaign_operations_store import CampaignOperationsStore
    from campaign_automation_runtime import CampaignAutomationRuntime
    from api import bridge
    runtime = CampaignAutomationRuntime(
        memory_store,
        CampaignOperationsStore(memory_store),
        agent_executor=bridge.chat_with_agent,
    )
    while not _STOP.is_set():
        try:
            operation_result = runtime.tick()
            intelligence_result = runtime.intelligence_tick()
            performance_result = runtime.performance_tick()
            channel_intelligence_result = runtime.channel_intelligence_tick()
            content_intelligence_result = runtime.content_intelligence_tick()
            lead_conversion_result = runtime.lead_conversion_intelligence_tick()
            cost_roi_result = runtime.cost_roi_intelligence_tick()
            recommendation_result = runtime.recommendation_intelligence_tick()
            optimization_result = runtime.governed_optimization_tick()
            dashboard_result = runtime.intelligence_dashboard_tick()
            _LAST_RESULT = {
                'ok': bool(operation_result.get('ok')) and bool(intelligence_result.get('ok')) and bool(performance_result.get('ok')) and bool(channel_intelligence_result.get('ok')) and bool(content_intelligence_result.get('ok')) and bool(lead_conversion_result.get('ok')) and bool(cost_roi_result.get('ok')) and bool(recommendation_result.get('ok')) and bool(optimization_result.get('ok')) and bool(dashboard_result.get('ok')),
                'phase4b_operation': operation_result,
                'phase5_1_intelligence': intelligence_result,
                'phase5_2_performance': performance_result,
                'phase5_3_channels': channel_intelligence_result,
                'phase5_4_contents': content_intelligence_result,
                'phase5_5_lead_conversion': lead_conversion_result,
                'phase5_6_cost_roi': cost_roi_result,
                'phase5_7_recommendations': recommendation_result,
                'phase5_8_governed_optimization': optimization_result,
                'phase5_9_dashboard': dashboard_result,
            }
        except Exception as exc:
            _LAST_RESULT = {'ok': False, 'error': type(exc).__name__}
        _STOP.wait(_interval_seconds())


def start_phase4b_campaign_scheduler():
    global _THREAD
    with _LOCK:
        if not _enabled():
            return {'ok': True, 'started': False, 'enabled': False}
        if _THREAD is not None and _THREAD.is_alive():
            return {'ok': True, 'started': False, 'already_started': True}
        _STOP.clear()
        _THREAD = threading.Thread(target=_loop, name='phase4b-campaign-scheduler', daemon=True)
        _THREAD.start()
        return {'ok': True, 'started': True, 'enabled': True, 'interval_seconds': _interval_seconds()}


def stop_phase4b_campaign_scheduler():
    global _THREAD
    with _LOCK:
        thread = _THREAD
        if thread is None:
            return {'ok': True, 'stopped': False, 'already_stopped': True}
        _STOP.set()
        thread.join(timeout=10)
        alive = thread.is_alive()
        if not alive:
            _THREAD = None
        return {'ok': not alive, 'stopped': not alive}


def get_phase4b_campaign_scheduler_state():
    return {
        'enabled': _enabled(),
        'running': bool(_THREAD is not None and _THREAD.is_alive()),
        'last_result': _LAST_RESULT,
    }
