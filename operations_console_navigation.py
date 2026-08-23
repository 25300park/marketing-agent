def build_console_navigation(sections):
    items=tuple(dict.fromkeys(str(x).upper() for x in (sections or [])))
    return {"navigation_ready":bool(items),"sections":items,"immutable":True}
