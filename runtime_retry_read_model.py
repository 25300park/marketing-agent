from copy import deepcopy
def build_retry_read_model(retry_preparations,terminal_failures):
    rp=deepcopy(retry_preparations or []); tf=deepcopy(terminal_failures or [])
    return {"retry_preparations":rp,"terminal_failures":tf,"summary":{"retry_preparations":len(rp),"terminal_failures":len(tf)},"mode":"READ_ONLY_RETRY_CONTROL"}
