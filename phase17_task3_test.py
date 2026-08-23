from production_acceptance_ceo_command import evaluate_ceo_command_intake
r=evaluate_ceo_command_intake(command_id="cmd1",identity="ceo1",role="CEO",authorized=True,payload_valid=True)
assert r["acceptance_state"]=="PASS" and r["command_state"]=="REQUEST_ACCEPTED"
print("PHASE17_TASK_03_CEO_COMMAND = PASS")