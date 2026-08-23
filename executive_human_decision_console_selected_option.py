def build_selected_option_view(*,option_id,label,selected):
    return {"option_id":str(option_id),"label":str(label),"selected":bool(selected),"execution_authority":"NONE"}
