from copy import deepcopy
def normalize_console_filters(filters):
    out={}
    for k,v in sorted((deepcopy(filters or {})).items()):
        if isinstance(v,list): out[str(k)]=sorted(set(str(x).strip() for x in v))
        elif isinstance(v,str): out[str(k)]=v.strip()
        else: out[str(k)]=v
    return out
