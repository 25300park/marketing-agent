import json, sqlite3, uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from database_sql import PortableIntegrityError, open_store_connection
class AttributionStore:
    def __init__(self,path):
        self.path=str(path); self._init()
    @contextmanager
    def connect(self):
        c=open_store_connection(self.path)
        try:
            yield c; c.commit()
        finally:
            c.close()
    def _init(self):
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS attribution_records(
              id TEXT PRIMARY KEY, fingerprint TEXT, conversion_event_id TEXT, lead_id TEXT,
              model TEXT, role TEXT, provider TEXT, campaign_id TEXT, content_id TEXT,
              touchpoint_id TEXT, payload TEXT, created_at TEXT
            );
            CREATE UNIQUE INDEX IF NOT EXISTS uq_attr_primary_fingerprint
            ON attribution_records(fingerprint, role) WHERE role='PRIMARY';
            CREATE TABLE IF NOT EXISTS attribution_reviews(
              id TEXT PRIMARY KEY, attribution_id TEXT, action TEXT, reviewer TEXT, payload TEXT, created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS attribution_events(
              id TEXT PRIMARY KEY, event TEXT, payload TEXT, created_at TEXT
            );
            ''')
    def append_attribution(self,row):
        with self.connect() as c:
            try:
                c.execute('INSERT INTO attribution_records VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(
                    row['attribution_id'],row.get('fingerprint'),row.get('conversion_event_id'),row.get('lead_id'),
                    row.get('model'),row.get('role'),row.get('provider'),row.get('campaign_id'),row.get('content_id'),
                    row.get('touchpoint_id'),json.dumps(row,sort_keys=True),datetime.now(timezone.utc).isoformat()))
                return True
            except PortableIntegrityError:
                return False
    def attributions(self):
        with self.connect() as c:
            return [json.loads(r['payload']) for r in c.execute('SELECT payload FROM attribution_records ORDER BY created_at')]
    def get(self,attribution_id):
        with self.connect() as c:
            r=c.execute('SELECT payload FROM attribution_records WHERE id=?',(attribution_id,)).fetchone()
            return json.loads(r['payload']) if r else None
    def append_review(self,attribution_id,action,reviewer,payload):
        with self.connect() as c:
            c.execute('INSERT INTO attribution_reviews VALUES(?,?,?,?,?,?)',(
                str(uuid.uuid4()),attribution_id,action,reviewer,json.dumps(payload,sort_keys=True),datetime.now(timezone.utc).isoformat()))
    def append_event(self,event,payload):
        with self.connect() as c:
            c.execute('INSERT INTO attribution_events VALUES(?,?,?,?)',(
                str(uuid.uuid4()),event,json.dumps(payload,sort_keys=True),datetime.now(timezone.utc).isoformat()))
