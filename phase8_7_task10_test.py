from executive_learning_pattern_registry import LearningPatternRegistry
r=LearningPatternRegistry();r.register("p1",{"count":1});r.register("p1",{"count":1});assert len(r.list())==1
print("EI_8710_PATTERN_REGISTRY_GATE_PASS = True")