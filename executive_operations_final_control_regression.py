def build_regression_summary(*,phase9_pass,phase8_pass,phase7_pass):
    ok=all([phase9_pass,phase8_pass,phase7_pass])
    return {"phase9_pass":bool(phase9_pass),"phase8_pass":bool(phase8_pass),"phase7_pass":bool(phase7_pass),"regression_state":"PASS" if ok else "FAIL"}
