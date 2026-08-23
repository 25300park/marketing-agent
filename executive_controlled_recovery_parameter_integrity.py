import json,hashlib
def _fp(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def validate_recovery_parameter_integrity(*,authorized_parameters,prepared_parameters,requested_parameters):
    f1,f2,f3=_fp(authorized_parameters),_fp(prepared_parameters),_fp(requested_parameters)
    return {"parameter_integrity_valid":f1==f2==f3,"fingerprint":f1}
