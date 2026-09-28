import json,sqlite3,uuid
from contextlib import contextmanager
from datetime import datetime,timezone

from database_sql import PortableIntegrityError, open_store_connection
class LiveOutcomeStore:
    def __init__(self,path): self.path=str(path); self._init()
    @contextmanager
    def connect(self):
        c=open_store_connection(self.path)

        try: yield c; c.commit()
        finally: c.close()
    def _init(self):
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS live_outcome_snapshots(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE, provider TEXT, provider_object_id TEXT, campaign_id TEXT, content_id TEXT, execution_id TEXT, receipt_id TEXT, lineage_type TEXT, observed_at TEXT, freshness TEXT, quality TEXT, payload TEXT, created_at TEXT);
            CREATE TABLE IF NOT EXISTS live_conversion_events(id TEXT PRIMARY KEY, lead_id TEXT, campaign_id TEXT, content_id TEXT, provider TEXT, event_type TEXT, occurred_at TEXT, value REAL, currency TEXT, source TEXT, evidence_ref TEXT, created_at TEXT);
            CREATE TABLE IF NOT EXISTS live_outcome_events(id TEXT PRIMARY KEY, event TEXT, provider TEXT, payload TEXT, created_at TEXT);
            ''')
    def append_snapshot(self,row):
        with self.connect() as c:
            try:
                c.execute('INSERT INTO live_outcome_snapshots VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(
                    row['outcome_snapshot_id'],row['fingerprint'],row['provider'],row['provider_object_id'],row.get('campaign_id'),row.get('content_id'),row.get('execution_id'),row.get('receipt_id'),row['lineage_type'],row['observed_at'],row['freshness'],row['quality'],json.dumps(row,sort_keys=True),datetime.now(timezone.utc).isoformat()))
                return True
            except PortableIntegrityError: return False
    def snapshots(self, provider=None):
        with self.connect() as c:
            q='SELECT payload FROM live_outcome_snapshots'; args=[]
            if provider: q+=' WHERE provider=?'; args=[provider]
            q+=' ORDER BY created_at'
            return [json.loads(r['payload']) for r in c.execute(q,args)]
    def snapshot_by_fingerprint(self,fingerprint):
        with self.connect() as c:
            row=c.execute(
                'SELECT payload FROM live_outcome_snapshots WHERE fingerprint=?',
                (str(fingerprint),),
            ).fetchone()
        return json.loads(row['payload']) if row else None

    def append_conversion(self,row):
        if row.get('value') is not None and not row.get('currency'): raise ValueError('CURRENCY_REQUIRED')
        with self.connect() as c:
            c.execute('INSERT INTO live_conversion_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(
                row.get('conversion_event_id',str(uuid.uuid4())),row.get('lead_id'),row.get('campaign_id'),row.get('content_id'),row.get('provider'),row.get('event_type'),row.get('occurred_at'),row.get('value'),row.get('currency'),row.get('source'),row.get('evidence_ref'),datetime.now(timezone.utc).isoformat()))
    def append_event(self,event,provider,payload):
        with self.connect() as c: c.execute('INSERT INTO live_outcome_events VALUES(?,?,?,?,?)',(str(uuid.uuid4()),event,provider,json.dumps(payload,sort_keys=True),datetime.now(timezone.utc).isoformat()))
