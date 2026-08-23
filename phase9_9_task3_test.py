from executive_corrective_console_variance import build_material_variance_view
r=build_material_variance_view(variance_value=-12,variance_unit="percent",materiality="MATERIAL",source_ref="v1")
assert r["materiality"]=="MATERIAL" and r["mutated"] is False
print("P99_TASK_03_VARIANCE = PASS")