from src.ops.executive_controlled_execution_audit import ExecutionAuditLog
a=ExecutionAuditLog(); a.append("x1","EXECUTION_REQUESTED",{"ref":"e1"}); a.append("x1","EXECUTION_STARTED",{})
rows=a.list("x1")
assert len(rows)==2 and rows[0]["immutable"] is True
print("P913_TASK_15_AUDIT = PASS")