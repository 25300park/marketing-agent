# -*- coding: utf-8 -*-
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService

def register_phase6_1_routes(app, request, json_utf8_response, memory_store):
    def service():
        return ProductionActivationService(ProductionActivationStore(memory_store))

    def payload():
        body = request.get_json(silent=True) or {}
        actor_id = str(body.get('actor_id') or '').strip()
        actor_role = str(body.get('actor_role') or '').strip()
        reason = str(body.get('reason') or '').strip()
        if not actor_id or not actor_role:
            raise ValueError('PRODUCTION_ACTIVATION_ACTOR_IDENTITY_REQUIRED')
        return body, actor_id, actor_role, reason

    def safe(fn, status=409):
        try:
            return fn()
        except ValueError as exc:
            return json_utf8_response({'ok': False, 'error': str(exc)}, status)

    app.add_url_rule('/api/production-activation','phase6_1_activation_read_model_api',lambda: json_utf8_response({'ok':True,'production_activation':service().read_model()}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers','phase6_1_providers_api',lambda: json_utf8_response({'ok':True,'providers':service().read_model()['providers']}),methods=['GET'])
    app.add_url_rule('/api/production-activation/providers/<provider>','phase6_1_provider_api',lambda provider: json_utf8_response({'ok':True,'provider':service().get_provider_activation(provider)}),methods=['GET'])

    def enable_canary():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'global':service().enable_global_canary(a,r,n)})
    app.add_url_rule('/api/production-activation/global/enable-canary','phase6_1_enable_canary_api',lambda: safe(enable_canary,403),methods=['POST'])

    def request_global():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'request':service().request_global_production(a,r,n,p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/global/request-production','phase6_1_request_global_production_api',lambda: safe(request_global,403),methods=['POST'])

    def approve_global():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'global':service().approve_global_production(str(p.get('request_id') or ''),a,r,n)})
    app.add_url_rule('/api/production-activation/global/approve-production','phase6_1_approve_global_production_api',lambda: safe(approve_global,403),methods=['POST'])

    def request_canary(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().request_provider_canary(provider,a,r,n)})
    app.add_url_rule('/api/production-activation/providers/<provider>/request-canary','phase6_1_request_canary_api',lambda provider: safe(lambda: request_canary(provider)),methods=['POST'])

    def activate_canary(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().activate_provider_canary(provider,a,r)})
    app.add_url_rule('/api/production-activation/providers/<provider>/activate-canary','phase6_1_activate_canary_api',lambda provider: safe(lambda: activate_canary(provider)),methods=['POST'])

    def verify_canary(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().verify_provider_canary(provider,p.get('evidence_refs') or [],a,r,n)})
    app.add_url_rule('/api/production-activation/providers/<provider>/verify-canary','phase6_1_verify_canary_api',lambda provider: safe(lambda: verify_canary(provider)),methods=['POST'])

    def request_provider(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'promotion':service().request_provider_production(provider,a,r,p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/providers/<provider>/request-production','phase6_1_request_provider_production_api',lambda provider: safe(lambda: request_provider(provider)),methods=['POST'])

    def approve_provider(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'approval':service().approve_provider_production(str(p.get('promotion_id') or ''),provider,a,r,n,str(p.get('requester_id') or ''))})
    app.add_url_rule('/api/production-activation/providers/<provider>/approve-production','phase6_1_approve_provider_production_api',lambda provider: safe(lambda: approve_provider(provider)),methods=['POST'])

    def activate_provider(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().activate_provider_production(provider,str(p.get('promotion_approval_id') or ''),a,r)})
    app.add_url_rule('/api/production-activation/providers/<provider>/activate-production','phase6_1_activate_provider_production_api',lambda provider: safe(lambda: activate_provider(provider)),methods=['POST'])

    def suspend_provider(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().suspend_provider(provider,a,r,n)})
    app.add_url_rule('/api/production-activation/providers/<provider>/suspend','phase6_1_suspend_provider_api',lambda provider: safe(lambda: suspend_provider(provider),403),methods=['POST'])

    def revoke_provider(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'provider':service().revoke_provider(provider,a,r,n)})
    app.add_url_rule('/api/production-activation/providers/<provider>/revoke','phase6_1_revoke_provider_api',lambda provider: safe(lambda: revoke_provider(provider),403),methods=['POST'])

    def emergency_stop():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'global':service().activate_emergency_stop(a,r,n)})
    app.add_url_rule('/api/production-activation/emergency-stop','phase6_1_emergency_stop_api',lambda: safe(emergency_stop,403),methods=['POST'])

    def release_emergency():
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'global':service().release_emergency_stop(a,r,n,p.get('evidence_refs') or [])})
    app.add_url_rule('/api/production-activation/emergency-stop/release','phase6_1_release_emergency_stop_api',lambda: safe(release_emergency,403),methods=['POST'])

    def preflight(provider):
        p,a,r,n=payload(); return json_utf8_response({'ok':True,'preflight':service().preflight(provider,p.get('context') or {})})
    app.add_url_rule('/api/production-activation/providers/<provider>/preflight','phase6_1_preflight_api',lambda provider: safe(lambda: preflight(provider)),methods=['POST'])

    # Phase 6-2 provider-specific routes share the Phase 6-1 authority/store boundary.
    from wordpress_production_activation_api import register_phase6_2_routes
    register_phase6_2_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-3 Facebook routes reuse the same Phase 6-1 authority/store boundary.
    from facebook_production_activation_api import register_phase6_3_routes
    register_phase6_3_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-4 Instagram routes reuse the same Phase 6-1 authority/store boundary.
    from instagram_production_activation_api import register_phase6_4_routes
    register_phase6_4_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-5 Telegram routes reuse the same Phase 6-1 authority/store boundary.
    from telegram_production_activation_api import register_phase6_5_routes
    register_phase6_5_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-6 YouTube routes reuse the same Phase 6-1 authority/store boundary.
    from youtube_production_activation_api import register_phase6_6_routes
    register_phase6_6_routes(app, request, json_utf8_response, memory_store)
    # Phase 6-7 TikTok routes reuse the same Phase 6-1 authority/store boundary.
    from tiktok_production_activation_api import register_phase6_7_routes
    register_phase6_7_routes(app, request, json_utf8_response, memory_store)
    # Phase 6-8 credential/provider health operations share the Phase 6-1 authority/store boundary.
    from production_health_api import register_phase6_8_routes
    register_phase6_8_routes(app, request, json_utf8_response, memory_store)
    # Phase 6-9 live monitoring/receipt/reconciliation share the same evidence boundary.
    from live_monitoring_api import register_phase6_9_routes
    register_phase6_9_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-10 Canary-to-Production promotion operations preserve Phase 6-1 activation authority.
    from production_promotion_api import register_phase6_10_routes
    register_phase6_10_routes(app, request, json_utf8_response, memory_store)

    # Phase 6-11 controlled cross-channel E2E/readiness routes never publish externally.
    from cross_channel_e2e_api import register_phase6_11_routes
    register_phase6_11_routes(app, request, json_utf8_response, memory_store)
    # Phase 6-12 final technical gate aggregates evidence only; it never activates or publishes.
    from phase6_final_gate_api import register_phase6_12_routes
    register_phase6_12_routes(app, request, json_utf8_response, memory_store)

    # Phase 7-1 reads verified live outcome analytics only; it never publishes or optimizes.
    from live_outcome_api import register_phase7_1_routes
    register_phase7_1_routes(app, request, json_utf8_response, memory_store)

# Phase 7-2 measures attribution/conversion only; it never optimizes, mutates budgets, activates providers, or publishes.
def register_phase7_2_attribution_routes(app, request, json_utf8_response, memory_store):
    from attribution_api import register_phase7_2_routes
    register_phase7_2_routes(app, request, json_utf8_response, memory_store)

# Phase 7-3 controls experiment lifecycle/evaluation only; Phase 6 retains execution/publishing authority.
def register_phase7_3_experiment_routes(app, request, json_utf8_response, memory_store):
    from experiment_api import register_phase7_3_routes
    register_phase7_3_routes(app, request, json_utf8_response, memory_store)

# Phase 7-4 stores evidence-bound learning only; it has no execution or optimization authority.
def register_phase7_4_learning_routes(app, request, json_utf8_response, memory_store):
    from learning_memory_api import register_phase7_4_routes
    register_phase7_4_routes(app, request, json_utf8_response, memory_store)

# Phase 7-5 computes cross-channel intelligence only; it never executes optimization, budget, activation, or publishing actions.
def register_phase7_5_intelligence_routes(app, request, json_utf8_response, memory_store):
    from cross_channel_intelligence_api import register_phase7_5_routes
    register_phase7_5_routes(app, request, json_utf8_response, memory_store)

# Phase 7-6 learns content performance only; it never publishes, boosts, activates providers, mutates budgets, or executes optimization.
def register_phase7_6_content_learning_routes(app, request, json_utf8_response, memory_store):
    from content_performance_learning_api import register_phase7_6_routes
    register_phase7_6_routes(app, request, json_utf8_response, memory_store)

# Phase 7-7 learns audience/source lead quality from aggregated evidence only; it never changes CRM status, sales assignment, targeting, budgets, or publishing.
def register_phase7_7_lead_quality_routes(app, request, json_utf8_response, memory_store):
    from audience_lead_quality_api import register_phase7_7_routes
    register_phase7_7_routes(app, request, json_utf8_response, memory_store)

# Phase 7-8 produces budget/resource intelligence and bounded simulations only; it never mutates spend, campaigns, audiences, staff assignments, publishing, or provider activation.
def register_phase7_8_budget_resource_routes(app, request, json_utf8_response, memory_store):
    from budget_resource_optimization_api import register_phase7_8_routes
    register_phase7_8_routes(app, request, json_utf8_response, memory_store)

# Phase 7-9 converts evidence-bound optimization intelligence into governed proposals only; approval remains human-governed and execution is deferred to Phase 7-10.
def register_phase7_9_optimization_proposal_routes(app, request, json_utf8_response, memory_store):
    from optimization_proposal_api import register_phase7_9_routes
    register_phase7_9_routes(app, request, json_utf8_response, memory_store)

# Phase 7-10 consumes only approved Phase 7-9 handoffs and performs fail-closed controlled execution; it cannot bypass approval, guardrails, emergency stop, provider health, or rollback policy.
def register_phase7_10_controlled_execution_routes(app, request, json_utf8_response, memory_store):
    from controlled_optimization_execution_api import register_phase7_10_routes
    register_phase7_10_routes(app, request, json_utf8_response, memory_store)

# Phase 7-11 validates the complete continuous-learning closed loop with deterministic fixtures only; it creates no new approval, execution, publishing, budget, or provider authority.
def register_phase7_11_e2e_routes(app, request, json_utf8_response, memory_store):
    from phase7_e2e_api import register_phase7_11_routes
    register_phase7_11_routes(app, request, json_utf8_response, memory_store)

# Phase 7-12 is a read-only final readiness gate. It aggregates and verifies Phase 7 evidence and creates no approval, execution, publishing, budget, or provider activation authority.
def register_phase7_12_final_gate_routes(app, request, json_utf8_response, memory_store):
    from phase7_final_gate_api import register_phase7_12_routes
    register_phase7_12_routes(app, request, json_utf8_response, memory_store)
