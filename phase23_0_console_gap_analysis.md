# Phase 23-0B — Console Connectivity Gap Analysis

## Legacy Console Structure
- agent_selector_signal: True
- chat_stream_signal: True
- shared_memory_signal: True

## Operational Area Classification

| Area | Classification |
|---|---|
| 10_AGENT_COMMAND_CENTER | CONNECTED_CANDIDATE |
| CAMPAIGN_MANAGEMENT | CONNECTED_CANDIDATE |
| QA_REVIEW | CONNECTED_CANDIDATE |
| CEO_APPROVAL | CONNECTED_CANDIDATE |
| PUBLISHER | CONNECTED_CANDIDATE |
| FACEBOOK_DELIVERY | CONNECTED_CANDIDATE |
| INSTAGRAM_DELIVERY | CONNECTED_CANDIDATE |
| WORDPRESS_DELIVERY | CONNECTED_CANDIDATE |
| CANARY_CONTROL | CONNECTED_CANDIDATE |
| DELIVERY_RECEIPT | CONNECTED_CANDIDATE |
| AUDIT | CONNECTED_CANDIDATE |
| KILL_SWITCH | UI_ONLY_CANDIDATE |
| HEALTH_MONITORING | CONNECTED_CANDIDATE |
| SHARED_MEMORY | CONNECTED_CANDIDATE |

## Endpoint Mapping
- Frontend endpoints: 20
- Backend routes: 186
- Matched normalized endpoints: 20
- Frontend unmatched candidates: 0

## Button Wiring
- Button IDs: 3
- addEventListener targets: 0
- Direct onclick handlers: 19
- Unbound candidates: 3

## intranet-style Structural Alignment
- CONTROL_ROOM_FIRST: True
- STRUCTURED_STATE_OVER_CHAT: True
- HUMAN_AUTHORITY_VISIBLE: True
- EXPLICIT_STATE: True
- AUDIT_VISIBILITY: True
- VISUAL_QA_REQUIRED: NEEDS_BROWSER_UAT

## Gap Candidates
- {'area': 'KILL_SWITCH', 'classification': 'UI_ONLY_CANDIDATE'}
