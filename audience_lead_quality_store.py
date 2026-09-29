import json, sqlite3
from database_sql import open_store_connection

class AudienceLeadQualityStore:
    def __init__(self, db_path='lead_quality.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        con=open_store_connection(self.db_path); con.row_factory=sqlite3.Row; return con
    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS lead_quality_records(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audience_segment_snapshots(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audience_learning_records(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audience_learning_evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, learning_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audience_learning_conflicts(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS audience_learning_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            '''); con.commit()
        finally: con.close()
    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True
    def _insert_ignore(self,table,idv,payload):
        con=self._connect()
        try: con.execute(f'INSERT OR IGNORE INTO {table}(id,payload) VALUES(?,?)',(idv,json.dumps(payload,sort_keys=True))); con.commit()
        finally: con.close()
    def append_quality(self,rec): self._insert_ignore('lead_quality_records',rec['lead_quality_record_id'],rec)
    def append_segment(self,rec): self._insert_ignore('audience_segment_snapshots',rec['segment_snapshot_id'],rec)
    def append_learning(self,rec):
        con=self._connect()
        try:
            try:
                con.execute('INSERT INTO audience_learning_records(id,fingerprint,payload) VALUES(?,?,?)',(rec['audience_learning_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); out=dict(rec); out['deduplicated']=False; return out
            except sqlite3.IntegrityError:
                row=con.execute('SELECT payload FROM audience_learning_records WHERE fingerprint=?',(rec['fingerprint'],)).fetchone(); out=json.loads(row['payload']) if row else dict(rec); out['deduplicated']=True; return out
        finally: con.close()
    def append_evidence(self,learning_id,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO audience_learning_evidence(learning_id,payload) VALUES(?,?)',(learning_id,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def append_conflict(self,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO audience_learning_conflicts(payload) VALUES(?)',(json.dumps(data,sort_keys=True),)); con.commit()
        finally: con.close()
    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO audience_learning_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def _all(self,table):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()
    def quality_records(self): return self._all('lead_quality_records')
    def segments(self): return self._all('audience_segment_snapshots')
    def learnings(self): return self._all('audience_learning_records')
    def conflicts(self): return self._all('audience_learning_conflicts')
    def evidence(self): return self._all('audience_learning_evidence')
    def history(self): return self._all('audience_learning_events')
