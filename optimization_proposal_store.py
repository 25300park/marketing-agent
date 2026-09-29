import json, sqlite3
from database_sql import open_store_connection

class OptimizationProposalStore:
    def __init__(self, db_path='optimization_proposals.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        con=open_store_connection(self.db_path); con.row_factory=sqlite3.Row; return con
    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS optimization_proposals(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_proposal_evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, proposal_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_proposal_reviews(id INTEGER PRIMARY KEY AUTOINCREMENT, proposal_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_proposal_approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, proposal_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_proposal_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_proposal_handoffs(id TEXT PRIMARY KEY, proposal_id TEXT, payload TEXT NOT NULL);
            '''); con.commit()
        finally: con.close()
    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True
    def upsert_proposal(self,rec):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_proposals WHERE fingerprint=?',(rec['fingerprint'],)).fetchone()
            if row: return json.loads(row['payload'])
            con.execute('INSERT INTO optimization_proposals(id,fingerprint,payload) VALUES(?,?,?)',(rec['proposal_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); return dict(rec)
        finally: con.close()
    def get(self,proposal_id):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_proposals WHERE id=?',(proposal_id,)).fetchone(); return json.loads(row['payload']) if row else None
        finally: con.close()
    def replace(self,proposal_id,rec):
        con=self._connect()
        try: con.execute('UPDATE optimization_proposals SET payload=? WHERE id=?',(json.dumps(rec,sort_keys=True),proposal_id)); con.commit(); return dict(rec)
        finally: con.close()
    def append_evidence(self,proposal_id,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO optimization_proposal_evidence(proposal_id,payload) VALUES(?,?)',(proposal_id,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def append_review(self,proposal_id,payload):
        con=self._connect()
        try: con.execute('INSERT INTO optimization_proposal_reviews(proposal_id,payload) VALUES(?,?)',(proposal_id,json.dumps(payload,sort_keys=True))); con.commit()
        finally: con.close()
    def append_approval(self,proposal_id,payload):
        con=self._connect()
        try: con.execute('INSERT INTO optimization_proposal_approvals(proposal_id,payload) VALUES(?,?)',(proposal_id,json.dumps(payload,sort_keys=True))); con.commit()
        finally: con.close()
    def latest_approval(self,proposal_id):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_proposal_approvals WHERE proposal_id=? ORDER BY id DESC LIMIT 1',(proposal_id,)).fetchone(); return json.loads(row['payload']) if row else None
        finally: con.close()
    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO optimization_proposal_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def append_handoff(self,rec):
        con=self._connect()
        try: con.execute('INSERT OR IGNORE INTO optimization_proposal_handoffs(id,proposal_id,payload) VALUES(?,?,?)',(rec['execution_handoff_id'],rec['proposal_id'],json.dumps(rec,sort_keys=True))); con.commit(); return dict(rec)
        finally: con.close()
    def _all_payload(self,table):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()
    def proposals(self): return self._all_payload('optimization_proposals')
    def evidence(self): return self._all_payload('optimization_proposal_evidence')
    def history(self): return self._all_payload('optimization_proposal_events')
    def handoffs(self): return self._all_payload('optimization_proposal_handoffs')
