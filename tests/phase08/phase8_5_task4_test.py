from executive_portfolio_dependencies import *
g=build_dependency_graph({"b":["a"],"a":[]})
assert g["b"]==["a"] and has_dependency_cycle(g) is False
assert has_dependency_cycle({"a":["b"],"b":["a"]}) is True
print("EI_854_DEPENDENCY_GATE_PASS = True")