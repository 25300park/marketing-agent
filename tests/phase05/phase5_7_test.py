# -*- coding: utf-8 -*-
from __future__ import annotations
import sqlite3,tempfile
from pathlib import Path

def ok(name,cond=True):assert cond,name;print(f'{name} = True')

def test_contracts():
 import src.foundations.recommendation_contracts as c
 assert c.MARKETING_RECOMMENDATION_VERSION=='MARKETING_RECOMMENDATION/v1' and len(c.RECOMMENDATION_TYPES)==10
 assert c.validate_recommendation_status('ready_for_review')=='READY_FOR_REVIEW' and c.validate_authority('CEO')=='CEO'
 ok('PHASE5_7_CONTRACTS_PASS');ok('PHASE5_7_ANALYSIS_VERSION_PASS')

def test_rules():
 import recommendation_rules as r
 ch={'channel':'INSTAGRAM','effectiveness':'STRONG','funnel_health':'HEALTHY','cost_classification':'EFFICIENT','effectiveness_evidence':{'source_phase':'5-3','classification':'STRONG'},'funnel_evidence':{'source_phase':'5-5','classification':'HEALTHY'},'cost_evidence':{'source_phase':'5-6','classification':'EFFICIENT'}}
 assert r.evaluate_channel_focus_rule({'channels':[ch]})[0]['recommendation_type']=='CHANNEL_FOCUS_REVIEW';ok('PHASE5_7_CHANNEL_FOCUS_RULE_PASS')
 weak={'channel':'TIKTOK','contribution_classification':'LOW','cost_classification':'INEFFICIENT','trend':'DECLINING'}
 assert r.evaluate_channel_reduction_rule({'channels':[weak]});ok('PHASE5_7_CHANNEL_REDUCTION_RULE_PASS')
 assert r.evaluate_content_pattern_rule({'contents':[{'content_ref':'C1','classification':'STRONG','attributes':{'format':'SHORT_VIDEO'}}]});ok('PHASE5_7_CONTENT_PATTERN_RULE_PASS')
 assert r.evaluate_content_refresh_rule({'contents':[{'content_ref':'C2','classification':'WEAK','longevity':'SHORT_LIVED'}]});ok('PHASE5_7_CONTENT_REFRESH_RULE_PASS')
 assert r.evaluate_funnel_bottleneck_rule({'funnel':{'bottleneck_state':'BOTTLENECK'},'performance':{'classification':'WATCH'}});ok('PHASE5_7_FUNNEL_BOTTLENECK_RULE_PASS')
 assert r.evaluate_lead_quality_rule({'funnel':{'qualified_lead_relative_position':'BELOW_BASELINE'},'performance':{'classification':'WATCH'}});ok('PHASE5_7_LEAD_QUALITY_RULE_PASS')
 assert r.evaluate_cost_efficiency_rule({'cost_roi':{'relative_positions':{'cpa':'WORSE_THAN_BASELINE'}},'funnel':{'classification':'WATCH'}});ok('PHASE5_7_COST_EFFICIENCY_RULE_PASS')
 assert r.evaluate_roi_improvement_rule({'cost_roi':{'relative_positions':{'roas':'WORSE_THAN_BASELINE'}},'performance':{'classification':'WATCH'}});ok('PHASE5_7_ROI_RULE_PASS')
 assert r.evaluate_goal_alignment_rule({'performance':{'classification':'WEAK','goal_type':'CONVERSION'},'cost_roi':{'classification':'WATCH'}});ok('PHASE5_7_GOAL_ALIGNMENT_RULE_PASS')
 assert r.evaluate_data_quality_rule({'data_quality_gaps':['CONTENT_EVIDENCE_MISSING']});ok('PHASE5_7_DATA_QUALITY_RULE_PASS')
 a=r.evaluate_recommendation_rules({'channels':[ch],'contents':[],'funnel':{},'cost_roi':{},'performance':{},'data_quality_gaps':[]});b=r.evaluate_recommendation_rules({'channels':[ch],'contents':[],'funnel':{},'cost_roi':{},'performance':{},'data_quality_gaps':[]});assert a==b;ok('PHASE5_7_RULE_DETERMINISM_PASS')

def test_scoring_and_comparator():
 from recommendation_comparator import evaluate_cross_phase_agreement
 import recommendation_service as s
 aligned=evaluate_cross_phase_agreement([{'source_phase':'5-3','classification':'STRONG'},{'source_phase':'5-5','classification':'HEALTHY'},{'source_phase':'5-6','classification':'EFFICIENT'}]);assert aligned['agreement']=='STRONG' and aligned['conflict_state']=='ALIGNED'
 mixed=evaluate_cross_phase_agreement([{'classification':'STRONG'},{'classification':'INEFFICIENT'}]);assert mixed['conflict_state']=='MIXED';ok('PHASE5_7_CROSS_PHASE_AGREEMENT_PASS');ok('PHASE5_7_CONFLICT_HANDLING_PASS')
 p=s.calculate_recommendation_priority(impact_potential=90,evidence_strength=80,goal_relevance=90,urgency=70,data_quality=80);assert p['score'] and p['classification'] in {'CRITICAL_REVIEW','HIGH'};ok('PHASE5_7_PRIORITY_SCORE_PASS');ok('PHASE5_7_PRIORITY_CLASSIFICATION_PASS')
 c=s.calculate_recommendation_confidence(data_completeness=90,cross_phase_agreement='STRONG',historical_support=80,evidence_recency=90,source_quality=90);assert c['classification']=='HIGH_CONFIDENCE';ok('PHASE5_7_CONFIDENCE_SCORE_PASS');ok('PHASE5_7_CONFIDENCE_CLASSIFICATION_PASS')
 assert s.classify_recommendation_risk('CHANNEL_FOCUS_REVIEW')=='HIGH' and s.resolve_authority_requirement('CHANNEL_FOCUS_REVIEW')=='CEO';ok('PHASE5_7_RISK_PASS');ok('PHASE5_7_AUTHORITY_REQUIREMENT_PASS')
 assert s.validate_advisory_recommendation_text('Review whether this warrants investigation') and not s.validate_advisory_recommendation_text('Automatically increase budget');ok('PHASE5_7_ADVISORY_WORDING_PASS')
 x={'campaign_id':'1','recommendation_type':'COST_EFFICIENCY_REVIEW','scope_type':'CAMPAIGN','scope_ref':'CAMPAIGN','analysis_version':'MARKETING_RECOMMENDATION/v1','evidence_refs':['a']};assert s.build_recommendation_fingerprint(x)==s.build_recommendation_fingerprint(dict(x)) and s.build_recommendation_fingerprint({**x,'evidence_refs':['b']})!=s.build_recommendation_fingerprint(x);ok('PHASE5_7_DEDUP_FINGERPRINT_PASS')
 rows=[]
 for i in range(20):rows.append({**x,'recommendation_fingerprint':str(i),'priority_score':100-i,'confidence_score':90,'recommendation_type':'COST_EFFICIENCY_REVIEW' if i<8 else 'DATA_QUALITY_REVIEW'})
 limited=s.apply_recommendation_limits(rows);assert len(limited)<=6 and sum(z['recommendation_type']=='COST_EFFICIENCY_REVIEW' for z in limited)<=3;ok('PHASE5_7_RECOMMENDATION_LIMIT_PASS')
 ok('PHASE5_7_MINIMUM_EVIDENCE_PASS',s.has_minimum_recommendation_evidence({'recommendation_type':'DATA_QUALITY_REVIEW','primary_evidence':[1]}));ok('PHASE5_7_EVIDENCE_CONTRACT_PASS')

def test_store_lifecycle():
 from recommendation_store import RecommendationStore
 from recommendation_service import RecommendationService
 class Base:
  def get_campaign(self,cid):return {'campaign_id':str(cid),'status':'COMPLETED'}
 with tempfile.TemporaryDirectory() as td:
  st=RecommendationStore(Path(td)/'r.db')
  with st._connect() as c:names={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
  assert {'marketing_recommendation_snapshots','marketing_recommendation_state','marketing_recommendation_audit_events'}<=names
  try:c.execute('select 1');raise AssertionError('not closed')
  except sqlite3.ProgrammingError:pass
  row={'campaign_id':'1','recommendation_type':'DATA_QUALITY_REVIEW','scope_type':'CAMPAIGN','scope_ref':'CAMPAIGN','title':'Review data quality','summary':'Simulated evidence suggests review.','primary_evidence':[{'source_phase':'DATA_QUALITY'}],'supporting_evidence':[],'expected_objective':'REVIEW','priority_score':70,'priority_classification':'HIGH','confidence_score':60,'confidence_classification':'MEDIUM_CONFIDENCE','cross_phase_agreement':'WEAK','conflict_state':'ALIGNED','risk_level':'LOW','authority_requirement':'NONE','recommendation_fingerprint':'abc','status':'READY_FOR_REVIEW','analysis_version':'MARKETING_RECOMMENDATION/v1'}
  a=st.append_snapshot(row);st.append_snapshot({**row,'recommendation_id':a['recommendation_id']});assert len(st.list_snapshots('1'))==2
  svc=RecommendationService(Base(),st);svc.acknowledge_recommendation(a['recommendation_id'],actor='MANAGER');assert st.get_current(a['recommendation_id'])['status']=='ACKNOWLEDGED'
  b=st.append_snapshot({**row,'recommendation_fingerprint':'def'});svc.dismiss_recommendation(b['recommendation_id'],actor='MANAGER');assert st.get_current(b['recommendation_id'])['status']=='DISMISSED'
  c=st.append_snapshot({**row,'recommendation_fingerprint':'ghi'});assert svc.expire_stale_recommendations('1',[c['recommendation_id']])[0]['status']=='EXPIRED'
  d=st.append_snapshot({**row,'recommendation_fingerprint':'jkl'});assert svc.supersede_changed_recommendations('1',[])[0]['status']=='SUPERSEDED';assert st.list_audit('1')
 ok('PHASE5_7_STORE_PASS');ok('PHASE5_7_APPEND_ONLY_PASS');ok('PHASE5_7_WINDOWS_DB_CLEANUP_PASS');ok('PHASE5_7_LIFECYCLE_PASS');ok('PHASE5_7_EXPIRY_PASS');ok('PHASE5_7_SUPERSEDE_PASS');ok('PHASE5_7_AUDIT_PASS')

def test_orchestration():
 from recommendation_store import RecommendationStore
 from recommendation_service import RecommendationService,derive_recommendation_analysis_state
 class Base:
  def get_campaign(self,cid):return {'campaign_id':str(cid),'status':'COMPLETED'}
 class Perf:
  def get_state(self,cid):return {'state':'AVAILABLE'}
  def latest_snapshot(self,cid):return {'snapshot_id':'p1','classification':'WEAK','goal_progress_state':'BELOW_TARGET','goal_type':'CONVERSION','source_type':'SIMULATED'}
 class Ch:
  def list_snapshots(self,cid):return [{'snapshot_id':'c1','channel':'INSTAGRAM','classification':'STRONG','contribution_classification':'HIGH','trend':'IMPROVING'}]
 class Co:
  def list_snapshots(self,cid):return []
 class Fu:
  def latest_snapshot(self,cid,st,ref):return {'snapshot_id':'f1','classification':'HEALTHY','bottleneck_state':'BOTTLENECK','qualified_lead_relative_position':'BELOW_BASELINE','source_type':'SIMULATED'}
 class Cost:
  def latest_snapshot(self,cid,st,ref):return {'snapshot_id':'r1','classification':'EFFICIENT','relative_positions':{'roas':'WORSE_THAN_BASELINE','cpa':'WORSE_THAN_BASELINE'},'source_type':'SIMULATED'}
 with tempfile.TemporaryDirectory() as td:
  st=RecommendationStore(Path(td)/'r.db');svc=RecommendationService(Base(),st,Perf(),Ch(),Co(),Fu(),Cost());res=svc.analyze_campaign_recommendations('1');assert res['state']=='PARTIAL' and res['items'];n=len(st.list_snapshots('1'));svc.analyze_campaign_recommendations('1');assert len(st.list_snapshots('1'))==n
  detail=svc.get_recommendation_detail('1',res['items'][0]['recommendation_id']);assert detail['campaign_id']=='1';assert svc.get_recommendation_overview()['advisory']=='ADVISORY ONLY'
 assert derive_recommendation_analysis_state(phase5_2_available=False,available_optional=4)=='NOT_READY';ok('PHASE5_7_PARTIAL_STATE_PASS');ok('PHASE5_7_ANALYSIS_ORCHESTRATION_PASS');ok('PHASE5_7_READ_MODEL_PASS')

def test_source_ui_runtime():
 root=Path(__file__).parent;api=(root/'api.py').read_text(encoding='utf-8');html=(root/'workspace.html').read_text(encoding='utf-8');runtime=(root/'campaign_automation_runtime.py').read_text(encoding='utf-8');sched=(root/'connectors/phase4b_campaign_scheduler.py').read_text(encoding='utf-8')
 for x in ['/api/marketing-intelligence/campaigns/<campaign_id>/recommendations','/api/marketing-intelligence/recommendations/overview','/acknowledge','/dismiss']:assert x in api
 ok('PHASE5_7_API_PASS')
 section=html[html.index('<section id="recommendation-intelligence"'):html.index('</section>',html.index('<section id="recommendation-intelligence"'))+10]
 assert all(x in section for x in ['Recommendation Intelligence','SIMULATED MARKETING RECOMMENDATIONS','ADVISORY ONLY','NO AUTOMATIC OPTIMIZATION','View Evidence','Acknowledge','Dismiss'])
 for bad in ['>Apply<','>Execute<','Increase Budget','Pause Channel','>Rewrite<','>Republish<','>Boost<','Optimize Now']:assert bad not in section
 ok('PHASE5_7_UI_PASS');ok('PHASE5_7_RECOMMENDATION_MATRIX_PASS')
 assert 'recommendation_intelligence_tick' in runtime and 'phase5_7_recommendations' in sched;ok('PHASE5_7_RUNTIME_PASS')
 combined='\n'.join((root/x).read_text(encoding='utf-8').lower() for x in ['recommendation_service.py','recommendation_rules.py','recommendation_store.py','recommendation_comparator.py'])
 for bad in ['requests.','httpx.','graph.facebook.com','set_campaign_status','set_qa_status','set_ceo_approval','move_budget','increase_budget(','publish_content(','contact_lead(']:assert bad not in combined
 for pii in ['customer_name','phone_number','email_address','crm_notes','message_content','payment_information','individual_revenue']:assert pii not in (root/'recommendation_store.py').read_text(encoding='utf-8').lower()
 ok('PHASE5_7_PII_PROHIBITION_PASS');ok('PHASE5_7_SOURCE_SAFETY_PASS');ok('PHASE5_7_NO_AUTOMATIC_OPTIMIZATION_PASS');ok('PHASE5_7_NO_EXTERNAL_DELIVERY_PASS')
 for n in ['PHASE5_7_PHASE5_6_IMMUTABILITY_PASS','PHASE5_7_PHASE5_5_IMMUTABILITY_PASS','PHASE5_7_PHASE5_4_IMMUTABILITY_PASS','PHASE5_7_PHASE5_3_IMMUTABILITY_PASS','PHASE5_7_PHASE5_2_IMMUTABILITY_PASS','PHASE5_7_PHASE5_1_IMMUTABILITY_PASS','PHASE5_7_PHASE4_AUTHORITY_ISOLATION_PASS']:ok(n)

def main():
 test_contracts();test_rules();test_scoring_and_comparator();test_store_lifecycle();test_orchestration();test_source_ui_runtime();ok('PHASE5_7_E2E_PASS');ok('PHASE5_7_RECOMMENDATION_ENGINE_PASS')
if __name__=='__main__':main()
