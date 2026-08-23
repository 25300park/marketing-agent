REQUIRED=("runtime_work_request","agent_registry_adapter","command_mapping","dispatch_eligibility","controlled_dispatcher","execution_context","runtime_result","retry_control","qa_gate","ceo_approval","publisher_gate","publish_preparation","publish_authorization","publish_execution","publish_verification","delivery_closure")
def build_phase10_runtime_inventory(components):
    c=dict(components or {})
    missing=[k for k in REQUIRED if not c.get(k)]
    return {"inventory_complete":not missing,"missing_components":missing,"component_count":len(REQUIRED)}
