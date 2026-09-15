TERMINAL={"AUTHORIZED","REJECTED"}
class PublishAuthorizationDuplicateGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,publish_preparation_id,payload_fingerprint,publish_target,publish_channel,authorization_state):
        key=(str(publish_preparation_id),str(payload_fingerprint),str(publish_target).upper(),str(publish_channel).upper())
        if key in self._terminal:return False
        if str(authorization_state).upper() in TERMINAL:self._terminal.add(key)
        return True
