import json, sqlite3
from database_sql import open_store_connection

class BudgetResourceOptimizationStore:
    def __init__(self, db_path='budget_resource_intelligence.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        con=open_store_connection(self.db_path); con.row_factory=sqlite3.Row; return con
    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS budget_efficiency_records(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS resource_efficiency_records(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budget_opportunities(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budget_simulations(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budget_optimization_evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, candidate_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS budget_optimization_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            '''); con.commit()
        finally: con.close()
    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True
    def _insert_ignore(self,table,idv,payload):
        con=self._connect()
        try: con.execute(f'INSERT OR IGNORE INTO {table}(id,payload) VALUES(?,?)',(idv,json.dumps(payload,sort_keys=True))); con.commit()
        finally: con.close()
    def append_efficiency(self,rec): self._insert_ignore('budget_efficiency_records',rec['cost_evidence_id'],rec)
    def append_resource(self,rec): self._insert_ignore('resource_efficiency_records',rec['resource_optimization_id'],rec)
    def append_candidate(self,rec):
        con=self._connect()
        try:
            try:
                con.execute('INSERT INTO budget_opportunities(id,fingerprint,payload) VALUES(?,?,?)',(rec['budget_candidate_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); out=dict(rec); out['deduplicated']=False; return out
            except sqlite3.IntegrityError:
                row=con.execute('SELECT payload FROM budget_opportunities WHERE fingerprint=?',(rec['fingerprint'],)).fetchone(); out=json.loads(row['payload']) if row else dict(rec); out['deduplicated']=True; return out
        finally: con.close()
    def append_simulation(self,rec): self._insert_ignore('budget_simulations',rec['simulation_id'],rec)
    def append_evidence(self,candidate_id,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO budget_optimization_evidence(candidate_id,payload) VALUES(?,?)',(candidate_id,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO budget_optimization_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def _all(self,table):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()
    def efficiencies(self): return self._all('budget_efficiency_records')
    def resources(self): return self._all('resource_efficiency_records')
    def opportunities(self): return self._all('budget_opportunities')
    def simulations(self): return self._all('budget_simulations')
    def evidence(self): return self._all('budget_optimization_evidence')
    def history(self): return self._all('budget_optimization_events')
