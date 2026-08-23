# Phase 10-2 — Existing Agent Registry Adapter

Goal: adapt existing Marketing Agent definitions into canonical read-only runtime agent descriptors without creating or replacing agents or registries.

Hard boundaries:
- Existing agents only.
- No agent creation, deletion, replacement, or duplicate registry.
- Canonical IDs map to existing source/runtime/service references.
- Agent roles/capabilities/work-type compatibility must be explicit.
- Existing availability may be exposed but no new health engine is created.
- Provider/model/config metadata is read-only.
- Existing safety policies and approval gates are bound, not recreated.
- Registry API is read-only.
- No runtime dispatch.
- No provider/model/secret mutation.
- No external delivery.
- Existing tracked source remains immutable.

Tasks:
1 Agent Registry Adapter Contracts
2 Existing Agent Source Intake
3 Canonical Agent ID Mapping
4 Agent Role Mapping
5 Agent Capability Mapping
6 Agent Work-Type Compatibility
7 Agent Availability State
8 Agent Runtime Target Binding
9 Agent Service Binding
10 Agent Model / Provider Metadata View
11 Existing Safety Policy Binding
12 Existing Approval Gate Binding
13 Agent Registry Read Model
14 Registry Consistency Validator
15 Duplicate Agent Detection
16 Runtime Agent Lookup API
17 Existing-Agent-Only Enforcement
18 Safety / Determinism / Regression
19 Phase 10-2 Final Gate
