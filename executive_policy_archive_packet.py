from copy import deepcopy
PACKET_VERSION = "EXECUTIVE_POLICY_ARCHIVE_PACKET/v1"

def build_archive_packet(*, closure_record, version_record, lifecycle_state, knowledge_entries, retention_state, evidence_refs):
    return {
        "closure_record":deepcopy(closure_record),
        "version_record":deepcopy(version_record),
        "lifecycle_state":str(lifecycle_state),
        "knowledge_entries":deepcopy(knowledge_entries or []),
        "retention_state":str(retention_state),
        "evidence_refs":sorted(set(deepcopy(evidence_refs or []))),
        "archive_authority":"HUMAN_ONLY",
        "mutation_mode":"NONE",
    }
