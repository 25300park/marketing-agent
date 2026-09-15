from executive_material_variance_review import review_material_variance
r=review_material_variance([{"metric":"ROAS","variance_class":"MATERIAL_NEGATIVE"},{"metric":"CPL","variance_class":"WITHIN_TOLERANCE"}])
assert r["material_negative_count"]==1 and r["variance_state"]=="REVIEW_REQUIRED"
print("EI_8174_VARIANCE_REVIEW_GATE_PASS = True")