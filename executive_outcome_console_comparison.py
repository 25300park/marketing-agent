def build_expected_actual_comparison(*,expected_value,actual_value,comparison_state):
    return {"expected_value":expected_value,"actual_value":actual_value,"comparison_state":str(comparison_state).upper(),"recalculated":False,"read_only":True}
