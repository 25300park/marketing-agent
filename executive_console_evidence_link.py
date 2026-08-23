def build_evidence_link(*,evidence_id,label,source_type,source_ref,freshness):
    return {"evidence_id":str(evidence_id),"label":str(label),"source_type":str(source_type).upper(),"source_ref":str(source_ref),"freshness":str(freshness).upper(),"read_only":True}
