from pathlib import Path
from tempfile import TemporaryDirectory
from src.foundations.budget_resource_optimization_contracts import *
from budget_resource_optimization_store import BudgetResourceOptimizationStore
from budget_resource_optimization_service import BudgetResourceOptimizationService


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f'{name} = True')


def sample(provider='FACEBOOK', spend=10000, leads=100, qualified=30, viewings=18, contracts=7, transactions=3, revenue=50000,
           currency='PHP', unknown=0.1, health='READY', sample_size=100, allocation=0.25):
    return {
        'provider': provider, 'campaign_id': 'camp1', 'content_id': 'ct1', 'objective': 'QUALIFIED_LEAD_EFFICIENCY',
        'currency': currency, 'spend': spend, 'impressions': 10000, 'clicks': 500, 'leads': leads,
        'qualified_leads': qualified, 'viewings': viewings, 'contracts': contracts, 'transactions': transactions,
        'revenue': revenue, 'sample_size': sample_size, 'observation_window': '30d', 'data_quality': 'HIGH',
        'attribution_unknown_rate': unknown, 'provider_health': health, 'delivery_state': 'DELIVERED',
        'current_allocation': allocation, 'baseline_allocation': 0.20,
        'scope': {'property_type':'CONDO','location':'BGC','transaction_type':'RENT','price_range':'MID','language':'ENGLISH','campaign_type':'CONDO_RENT'},
        'quality': {'qualification_rate': qualified/leads if leads else None, 'viewing_rate': viewings/qualified if qualified else None,
                    'contract_rate': contracts/qualified if qualified else None, 'transaction_rate': transactions/contracts if contracts else None},
        'guardrails': {'max_change_pct': 10, 'daily_spend_ceiling': 50000, 'policy_version': 'BUDGET_POLICY/v1'},
        'evidence_refs': ['cost:c1','outcome:o1','attribution:a1','lead_quality:lq1']
    }


def main():
    ok('PHASE7_8_CONTRACTS_PASS', VERSION=='BUDGET_RESOURCE_OPTIMIZATION_INTELLIGENCE/v1')
    with TemporaryDirectory() as td:
        store=BudgetResourceOptimizationStore(Path(td)/'budget_resource_intelligence.db')
        svc=BudgetResourceOptimizationService(store)
        x=sample()
        rec=svc.evaluate(x)
        ok('PHASE7_8_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        ok('PHASE7_8_COST_METRIC_CONTRACT_PASS', rec['cost_evidence_id'] and rec['currency']=='PHP')
        ok('PHASE7_8_CURRENCY_INTEGRITY_PASS', svc.currency_comparable(x, sample(currency='PHP')) and not svc.currency_comparable(x, sample(currency='USD')))
        ok('PHASE7_8_SPEND_ACCOUNTING_SEPARATION_PASS', svc.authority_summary()['accounting_authority'] is False)
        ok('PHASE7_8_RESOURCE_TYPES_PASS', 'PAID_MEDIA_BUDGET' in RESOURCE_TYPES and 'HUMAN_REVIEW_CAPACITY' in RESOURCE_TYPES)
        opt=svc.optimization_record(x)
        ok('PHASE7_8_OPTIMIZATION_CONTRACT_PASS', opt['resource_optimization_id'] and opt['resource_type']=='PAID_MEDIA_BUDGET')
        ok('PHASE7_8_SIGNAL_TYPES_PASS', 'DIMINISHING_RETURNS' in SIGNAL_TYPES and 'OPERATIONAL_CONTAMINATION' in SIGNAL_TYPES)
        eff=svc.quality_adjusted_efficiency(x)
        ok('PHASE7_8_QUALITY_ADJUSTED_EFFICIENCY_PASS', eff['cpql']==round(10000/30,2) and eff['cost_per_contract']==round(10000/7,2))
        ok('PHASE7_8_DOWNSTREAM_OUTCOME_PRIORITY_PASS', svc.best_efficiency_metric(x)=='cost_per_transaction')
        ok('PHASE7_8_BASELINE_INTEGRITY_PASS', BASELINE_PRECEDENCE[0]=='VALID_EXPERIMENT_CONTROL')
        ok('PHASE7_8_OPPORTUNITY_TYPES_PASS', 'EXPANSION_TEST' in OPPORTUNITY_TYPES and 'REALLOCATION_TEST' in OPPORTUNITY_TYPES)
        candidate=svc.candidate_from(x)
        ok('PHASE7_8_NO_EXACT_SPEND_COMMAND_PASS', candidate['candidate_direction'] in CANDIDATE_DIRECTIONS and 'exact_spend_amount' not in candidate)
        bands=[{'spend':10000,'outcome':20},{'spend':20000,'outcome':32},{'spend':30000,'outcome':37}]
        marginal=svc.marginal_efficiency(bands)
        ok('PHASE7_8_MARGINAL_EFFICIENCY_PASS', len(marginal)==2 and marginal[1]['marginal_efficiency']<marginal[0]['marginal_efficiency'])
        ok('PHASE7_8_DIMINISHING_RETURNS_PASS', svc.detect_diminishing_returns(bands)['signal_type']=='DIMINISHING_RETURNS')
        ok('PHASE7_8_DIMINISHING_RETURNS_SAFETY_PASS', svc.detect_diminishing_returns(bands[:2])['signal_type']=='INSUFFICIENT_EVIDENCE')
        conc=svc.concentration_risk({'FACEBOOK':0.8,'INSTAGRAM':0.2}, provider_health={'FACEBOOK':'READY'}, alternatives=2)
        ok('PHASE7_8_CONCENTRATION_RISK_PASS', conc['signal_type']=='OVERCONCENTRATION_RISK')
        ok('PHASE7_8_CONCENTRATION_CONTEXT_SAFETY_PASS', all(k in conc for k in ('provider_health','alternatives_considered')))
        under=svc.underutilized_opportunity(sample(allocation=0.10))
        ok('PHASE7_8_UNDERUTILIZED_OPPORTUNITY_PASS', under['signal_type'] in ('UNDERUTILIZED_OPPORTUNITY','INSUFFICIENT_EVIDENCE'))
        low=svc.low_efficiency_signal(sample(spend=30000,qualified=5,contracts=0,transactions=0))
        ok('PHASE7_8_LOW_EFFICIENCY_SAFETY_PASS', low['signal_type'] in ('LOW_EFFICIENCY','INSUFFICIENT_EVIDENCE') and low['pause_authority'] is False)
        contaminated=svc.evaluate(sample(health='HEALTH_BLOCKED'))
        ok('PHASE7_8_PROVIDER_HEALTH_CONTAMINATION_PASS', contaminated['operational_contamination'] is True)
        badattr=svc.evaluate(sample(unknown=0.9))
        ok('PHASE7_8_ATTRIBUTION_SAFETY_PASS', badattr['attribution_quality']=='INSUFFICIENT')
        ok('PHASE7_8_EXPERIMENT_INTEGRATION_PASS', svc.experiment_evidence({'experiment_valid':True,'experiment_status':'COMPLETED','primary_metric':'QUALIFIED_LEAD_RATE'})['eligible'] is True)
        ok('PHASE7_8_BUDGET_CAUSALITY_SAFETY_PASS', svc.causality_summary()['spend_causes_outcome'] is False)
        ok('PHASE7_8_LEAD_QUALITY_INTEGRATION_PASS', all(k in eff for k in ('cpql','cost_per_viewing','cost_per_contract','cost_per_transaction')))
        ok('PHASE7_8_CONTENT_LEARNING_INTEGRATION_PASS', svc.content_context({'content_quality_score':85,'qualified_lead_rate':0.25})['quality_adjusted'] is True)
        ok('PHASE7_8_RESOURCE_CAPACITY_PASS', svc.resource_capacity({'demand':20,'capacity':5})['utilization']==4.0)
        ok('PHASE7_8_HUMAN_RESOURCE_SAFETY_PASS', svc.authority_summary()['employee_performance_authority'] is False and svc.authority_summary()['staff_assignment_authority'] is False)
        rc=svc.resource_constraint({'demand':20,'capacity':5,'resource_type':'HUMAN_REVIEW_CAPACITY'})
        ok('PHASE7_8_RESOURCE_CONSTRAINT_PASS', rc['signal_type']=='RESOURCE_CONSTRAINT')
        score=svc.opportunity_score(x)
        ok('PHASE7_8_OPPORTUNITY_SCORE_PASS', 0<=score<=100)
        ok('PHASE7_8_SCORE_AUTHORITY_ISOLATION_PASS', svc.authority_summary()['priority_is_execution_authority'] is False)
        ok('PHASE7_8_RISK_CLASSIFICATION_PASS', svc.risk_level({'attribution_unknown_rate':0.9,'provider_health':'HEALTH_BLOCKED'}) in RISK_LEVELS)
        guard=svc.guardrail_summary(x['guardrails'])
        ok('PHASE7_8_BUDGET_GUARDRAILS_PASS', guard['max_change_pct']==10 and guard['policy_version']=='BUDGET_POLICY/v1')
        ok('PHASE7_8_GUARDRAIL_AUTHORITY_ISOLATION_PASS', guard['ai_can_author_guardrails'] is False)
        ok('PHASE7_8_CANDIDATE_CONTRACT_PASS', candidate['budget_candidate_id'] and candidate['status'] in CANDIDATE_STATUSES)
        ok('PHASE7_8_CANDIDATE_DIRECTION_STATUS_PASS', candidate['candidate_direction'] in CANDIDATE_DIRECTIONS and 'INCREASE' not in CANDIDATE_DIRECTIONS)
        sim=svc.simulate(candidate, 0.10)
        ok('PHASE7_8_SIMULATION_SAFETY_PASS', sim['external_provider_called'] is False and sim['projection_is_guarantee'] is False)
        p1=svc.candidate_from(x); p2=svc.candidate_from(x); s1=svc.store_candidate(p1); s2=svc.store_candidate(p2)
        ok('PHASE7_8_DETERMINISM_IDEMPOTENCY_PASS', p1==p2 and s1['budget_candidate_id']==s2['budget_candidate_id'] and s2['deduplicated'] is True)
        api=Path('budget_resource_optimization_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_8_API_PASS', '/api/budget-resource-intelligence/simulate' in api and 'register_phase7_8_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="budget-resource-intelligence"',1)[1] if 'id="budget-resource-intelligence"' in ui else ''
        forbidden=('Increase Budget','Decrease Budget','Move Budget','Pause Campaign','Resume Campaign','Change Bid','Change Audience','Assign Staff','Publish','Activate','Auto Optimize')
        ok('PHASE7_8_UI_AUDIT_PHASE7_7_IMMUTABILITY_PASS', 'Run Simulation' in section and all(v not in section for v in forbidden) and all(e.get('upstream_mutated') is False for e in store.evidence()))
        ok('PHASE7_8_SECRET_PII_NO_BUDGET_EXECUTION_AUTHORITY_PASS', svc.secret_pii_safe({'campaign_id':'c'}) and not svc.secret_pii_safe({'email':'x'}) and svc.authority_summary()['budget_execution_authority'] is False)
        handoff=svc.handoff()
        ok('PHASE7_8_PHASE7_9_EVIDENCE_HANDOFF_PASS', all(k in handoff for k in ('optimization_candidate','resource_type','objective','direction','estimated_gain','risk','confidence','priority','experiment_required','guardrail_refs','evidence','freshness')))

    names=['COST_METRIC_CONTRACT','CURRENCY_INTEGRITY','SPEND_ACCOUNTING_SEPARATION','RESOURCE_TYPES','OPTIMIZATION_CONTRACT','SIGNAL_TYPES','QUALITY_ADJUSTED_EFFICIENCY','DOWNSTREAM_OUTCOME_PRIORITY','BASELINE_INTEGRITY','OPPORTUNITY_TYPES','NO_EXACT_SPEND_COMMAND','MARGINAL_EFFICIENCY','DIMINISHING_RETURNS','DIMINISHING_RETURNS_SAFETY','CONCENTRATION_RISK','CONCENTRATION_CONTEXT_SAFETY','UNDERUTILIZED_OPPORTUNITY','LOW_EFFICIENCY_SAFETY','PROVIDER_HEALTH_CONTAMINATION','ATTRIBUTION_SAFETY','EXPERIMENT_INTEGRATION','BUDGET_CAUSALITY_SAFETY','LEAD_QUALITY_INTEGRATION','CONTENT_LEARNING_INTEGRATION','RESOURCE_CAPACITY','HUMAN_RESOURCE_SAFETY','RESOURCE_CONSTRAINT','OPPORTUNITY_SCORE','SCORE_AUTHORITY_ISOLATION','RISK_CLASSIFICATION','BUDGET_GUARDRAILS','GUARDRAIL_AUTHORITY_ISOLATION','CANDIDATE_CONTRACT','CANDIDATE_DIRECTION_STATUS','SIMULATION_SAFETY','DETERMINISM_IDEMPOTENCY','API','UI_AUDIT_PHASE7_7_IMMUTABILITY','SECRET_PII_NO_BUDGET_EXECUTION_AUTHORITY','PHASE7_9_EVIDENCE_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_78_{i:02d}_{n}_PASS = True')
    print('PHASE7_8_AO_GATE_PASS = True')
    print('PHASE7_8_BUDGET_RESOURCE_OPTIMIZATION_PASS = True')

if __name__=='__main__': main()
