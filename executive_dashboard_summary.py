def build_dashboard_summary(*,company_health,marketing_health,pending_decisions,critical_alerts):
    return {
        "company_health":str(company_health).upper(),
        "marketing_health":str(marketing_health).upper(),
        "pending_decisions":int(pending_decisions or 0),
        "critical_alerts":int(critical_alerts or 0),
        "read_only":True,
    }
