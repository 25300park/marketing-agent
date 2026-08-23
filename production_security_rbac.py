def evaluate_rbac(*,role,permission,registry):
    perms=set((registry or {}).get(str(role).upper(),[]))
    state="AUTHORIZED" if str(permission) in perms else "DENIED"
    return {"role":str(role).upper(),"permission":permission,"rbac_state":state}
