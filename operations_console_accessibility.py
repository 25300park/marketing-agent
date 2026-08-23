def evaluate_console_accessibility(*,status_labels_present,keyboard_navigation,critical_action_confirmation,read_only_state_distinguishable,evidence_visible):
    ok=all((status_labels_present,keyboard_navigation,critical_action_confirmation,read_only_state_distinguishable,evidence_visible))
    return {"accessibility_state":"PASS" if ok else "BLOCKED"}
