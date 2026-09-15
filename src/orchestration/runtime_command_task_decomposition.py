def decompose_command(*,command_type):
    c=str(command_type or "").upper()
    tasks=[]
    if c=="FULL_CAMPAIGN_REQUEST":
        tasks=[
            {"task":"strategy","work_type":"PREPARE_STRATEGY","target_agent":"AGENT.STRATEGY","depends_on":[]},
            {"task":"content","work_type":"PREPARE_CONTENT","target_agent":"AGENT.CONTENT","depends_on":["strategy"]},
            {"task":"copy","work_type":"PREPARE_COPY","target_agent":"AGENT.COPY","depends_on":["content"]},
            {"task":"design","work_type":"PREPARE_DESIGN","target_agent":"AGENT.DESIGN","depends_on":["content","copy"]},
        ]
    return {"command_type":c,"tasks":tasks,"dispatch_performed":False}
