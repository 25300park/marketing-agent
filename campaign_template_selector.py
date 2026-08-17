# -*- coding: utf-8 -*-
from __future__ import annotations

KEYWORDS={
'BGC_RENTAL':('bgc','rental','rent','임대'),
'SALE_PROMOTION':('sale','sell','매매','판매'),
'NEW_LISTING_LAUNCH':('new listing','신규 매물','launch'),
'BRAND_AWARENESS':('brand','awareness','브랜드'),
'LEAD_GENERATION':('lead','inquiry','문의','리드'),
'PROJECT_PROMOTION':('project','development','프로젝트','분양'),
}
class CampaignTemplateSelector:
    def __init__(self,ops_store): self.store=ops_store
    def recommend(self,*,ceo_goal,active_templates=None):
        active=active_templates if active_templates is not None else self.store.list_templates('ACTIVE')
        text=str(ceo_goal or '').lower(); best=None; score=-1
        for t in active:
            words=KEYWORDS.get(t['template_id'],())
            s=sum(1 for w in words if w.lower() in text)
            if s>score: best=t; score=s
        if best is None or score<=0:
            return {'status':'TEMPLATE_REQUIRED','reason':'NO_SUITABLE_ACTIVE_TEMPLATE','confidence':0.0}
        v=self.store.get_latest_active_version(best['template_id'])
        if not v: return {'status':'TEMPLATE_REQUIRED','reason':'ACTIVE_TEMPLATE_VERSION_REQUIRED','confidence':0.0}
        return {'status':'RECOMMENDED','template_id':best['template_id'],'template_version_id':v['template_version_id'],'reason':'KEYWORD_MATCH','confidence':min(1.0,0.5+0.1*score)}
