# Phase 23-0E5C Publishing / System Navigation Trace

- Publishing classification: **PUBLISHING_MULTIPLE_OR_UNEXPECTED_PATHS**
- System classification: **SYSTEM_LEGACY_OVERLAY_PRIMARY_PATH**

## Publishing controls
- line 30: id=None onclick=openPublishingDashboard()
- line 1254: id=publishing-refresh-btn onclick=refreshPublishingDashboard()
- line 1414: id=publishing-recovery-submit onclick=submitPublishingRecovery()
- line 1482: id=None onclick=openPublishingRecoveryModal(

## System controls
- line 38: id=dashboard-open-btn onclick=openSystemDashboard()

## Relevant functions
- line 411: loadPhase4bCompletedCampaignDashboard (publishing=True, system=True, phase23=False)
- line 1436: openPublishingDashboard (publishing=True, system=False, phase23=False)
- line 1442: closePublishingDashboard (publishing=True, system=False, phase23=False)
- line 2151: openSystemDashboard (publishing=False, system=True, phase23=False)
- line 2166: closeSystemDashboard (publishing=False, system=True, phase23=False)
- line 2660: refreshSystemDashboard (publishing=False, system=True, phase23=False)
- line 3551: showPhase23OperationsWorkspace (publishing=False, system=False, phase23=True)
- line 3562: showPhase23DefaultWorkspace (publishing=False, system=False, phase23=True)
