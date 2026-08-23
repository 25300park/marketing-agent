from datetime import datetime, timezone
SCHEDULE_VERSION = "EXECUTIVE_REVIEW_SCHEDULE/v1"

def evaluate_review_due(*, review_at, reference_at):
    def parse(v):
        if isinstance(v, datetime): d=v
        else: d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
        if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    r=parse(review_at); ref=parse(reference_at)
    return {"review_due": ref >= r, "review_state":"READY" if ref >= r else "PENDING"}
