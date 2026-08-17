# -*- coding: utf-8 -*-
from __future__ import annotations

KPI_DEFINITIONS_V1 = {
'engagement_rate': {'version':'v1','numerator':'engagements','denominator':'reach'},
'ctr': {'version':'v1','numerator':'clicks','denominator':'impressions'},
'inquiry_rate': {'version':'v1','numerator':'inquiries','denominator':'clicks'},
'lead_conversion_rate': {'version':'v1','numerator':'leads','denominator':'inquiries'},
'qualified_lead_rate': {'version':'v1','numerator':'qualified_leads','denominator':'leads'},
'appointment_rate': {'version':'v1','numerator':'appointments','denominator':'qualified_leads'},
'conversion_rate': {'version':'v1','numerator':'conversions','denominator':'leads'},
'cpl': {'version':'v1','numerator':'spend','denominator':'leads'},
'cpa': {'version':'v1','numerator':'spend','denominator':'conversions'},
'roas': {'version':'v1','numerator':'revenue','denominator':'spend'},
'roi': {'version':'v1','formula':'(revenue-spend)/spend'},
}

class MarketingKPIService:
    def __init__(self, metric_store=None):
        self.metric_store=metric_store
        if metric_store is not None:
            for name, definition in KPI_DEFINITIONS_V1.items():
                metric_store.put_definition(name, 'v1', definition)
    def get_definition(self,kpi_name,version='v1'):
        if version!='v1' or kpi_name not in KPI_DEFINITIONS_V1: raise ValueError('KPI_DEFINITION_NOT_FOUND')
        return {'name':kpi_name,**KPI_DEFINITIONS_V1[kpi_name]}
    @staticmethod
    def _ratio(num,den):
        if den is None or float(den)==0: return {'value':None,'availability':'NOT_AVAILABLE'}
        if num is None: return {'value':None,'availability':'INSUFFICIENT_DATA'}
        return {'value':float(num)/float(den),'availability':'AVAILABLE'}
    def calculate(self,metric_totals,*,definition_version='v1'):
        if definition_version!='v1': raise ValueError('KPI_DEFINITION_NOT_FOUND')
        out={}
        for name,definition in KPI_DEFINITIONS_V1.items():
            if name=='roi':
                spend=metric_totals.get('spend'); revenue=metric_totals.get('revenue')
                result=self._ratio(None if revenue is None or spend is None else float(revenue)-float(spend),spend)
            else:
                result=self._ratio(metric_totals.get(definition['numerator']),metric_totals.get(definition['denominator']))
            out[name]={'name':name,'version':'v1',**result}
        return out
    def build_and_store_snapshots(self,campaign_id,aggregation):
        if self.metric_store is None: raise ValueError('METRIC_STORE_REQUIRED')
        result={'campaign':None,'channels':[],'contents':[]}
        c={'campaign_id':str(campaign_id),'scope_key':str(campaign_id),'definition_version':'v1','source_type':'SIMULATED','kpis':self.calculate(aggregation.get('campaign',{}))}
        result['campaign']=self.metric_store.save_kpi_snapshot('CAMPAIGN',c)
        for channel,totals in aggregation.get('channels',{}).items():
            row={'campaign_id':str(campaign_id),'scope_key':channel,'definition_version':'v1','source_type':'SIMULATED','kpis':self.calculate(totals)}
            result['channels'].append(self.metric_store.save_kpi_snapshot('CHANNEL',row))
        for content,totals in aggregation.get('contents',{}).items():
            row={'campaign_id':str(campaign_id),'scope_key':content,'definition_version':'v1','source_type':'SIMULATED','kpis':self.calculate(totals)}
            result['contents'].append(self.metric_store.save_kpi_snapshot('CONTENT',row))
        return result
