def build_console_panel(*,panel_id,title,panel_type,widget_ids):
    return {"panel_id":str(panel_id),"title":str(title),"panel_type":str(panel_type).upper(),"widget_ids":sorted(set(str(x) for x in (widget_ids or []))),"read_only":True}
