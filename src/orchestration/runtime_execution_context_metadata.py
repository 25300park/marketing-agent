from src.foundations.runtime_execution_context_contracts import EXECUTION_MODES
def bind_execution_metadata(*,execution_mode,provider,model,configuration_ref):
    mode=str(execution_mode or "").upper()
    valid=mode in set(EXECUTION_MODES)
    return {"execution_mode":mode,"provider":provider,"model":model,"configuration_ref":configuration_ref,"metadata_read_only":True,"binding_state":"VALID" if valid else "BLOCKED"}
