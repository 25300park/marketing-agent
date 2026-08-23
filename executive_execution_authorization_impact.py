def acknowledge_execution_impact(*,impact_level,blast_radius,acknowledged):
    return {"impact_level":str(impact_level).upper(),"blast_radius":str(blast_radius).upper(),"impact_acknowledged":bool(acknowledged),"execution_performed":False}
