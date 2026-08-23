def build_task_dependencies(depends_on):
    return {"dependencies":sorted(set(depends_on or [])),"dispatch_performed":False}
