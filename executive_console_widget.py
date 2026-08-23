def build_console_widget(*,widget_id,widget_type,source_key,read_only=True):
    return {"widget_id":str(widget_id),"widget_type":str(widget_type).upper(),"source_key":str(source_key),"read_only":bool(read_only),"execution_authority":"NONE"}
