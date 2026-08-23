def build_kpi_drilldown_context(*,company,channel,campaign,audience,creative):
    path=[company,channel,campaign,audience,creative]
    return {"company":company,"channel":channel,"campaign":campaign,"audience":audience,"creative":creative,"path":path,"read_only":True}
