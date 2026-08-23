def build_advisory_summary_view(*,total,ready,blocked,critical):
    return {"total":int(total or 0),"ready":int(ready or 0),"blocked":int(blocked or 0),"critical":int(critical or 0),"read_only":True}
