def build_financial_efficiency_summary(*,roas,roi,cac,cpl,confidence):
    return {
        "roas":roas,
        "roi":roi,
        "cac":cac,
        "cpl":cpl,
        "confidence":float(confidence or 0),
        "read_only":True,
    }
