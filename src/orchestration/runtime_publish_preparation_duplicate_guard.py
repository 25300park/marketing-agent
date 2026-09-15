class PublishPreparationDuplicateGuard:
    def __init__(self): self._prepared=set()
    def claim(self,*,publisher_gate_record_id,publish_target,publish_channel,payload_fingerprint,preparation_state):
        key=(str(publisher_gate_record_id),str(publish_target).upper(),str(publish_channel).upper(),str(payload_fingerprint))
        if key in self._prepared:return False
        if str(preparation_state).upper()=="PREPARED": self._prepared.add(key)
        return True
