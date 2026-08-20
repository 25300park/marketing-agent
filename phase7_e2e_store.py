import json, sqlite3

class Phase7E2EStore:
    def __init__(self,db_path='phase7_e2e.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        con=sqlite3.connect(self.db_path); con.row_factory=sqlite3.Row; return con
    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS phase7_e2e_runs(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_e2e_scenarios(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, scenario_type TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_e2e_assertions(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_e2e_lineage(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_e2e_regressions(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_e2e_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            '''); con.commit()
        finally: con.close()
    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True
    def upsert_run(self,rec):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM phase7_e2e_runs WHERE fingerprint=?',(rec['fingerprint'],)).fetchone()
            if row:
                old=json.loads(row['payload']); old['duplicate_prevented']=True; return old
            con.execute('INSERT INTO phase7_e2e_runs(id,fingerprint,payload) VALUES(?,?,?)',(rec['e2e_run_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); return dict(rec)
        finally: con.close()
    def get(self,run_id):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM phase7_e2e_runs WHERE id=?',(run_id,)).fetchone(); return json.loads(row['payload']) if row else None
        finally: con.close()
    def runs(self): return self._all('phase7_e2e_runs')
    def append_scenario(self,run_id,scenario_type,payload):
        con=self._connect()
        try: con.execute('INSERT INTO phase7_e2e_scenarios(run_id,scenario_type,payload) VALUES(?,?,?)',(run_id,scenario_type,json.dumps(payload,sort_keys=True))); con.commit(); return dict(payload)
        finally: con.close()
    def scenarios(self,run_id): return self._where('phase7_e2e_scenarios','run_id',run_id)
    def append_lineage(self,run_id,payload):
        con=self._connect()
        try: con.execute('INSERT INTO phase7_e2e_lineage(run_id,payload) VALUES(?,?)',(run_id,json.dumps(payload,sort_keys=True))); con.commit(); return dict(payload)
        finally: con.close()
    def lineage(self,run_id): return self._where('phase7_e2e_lineage','run_id',run_id)
    def append_regression(self,run_id,payload):
        con=self._connect()
        try: con.execute('INSERT INTO phase7_e2e_regressions(run_id,payload) VALUES(?,?)',(run_id,json.dumps(payload,sort_keys=True))); con.commit(); return dict(payload)
        finally: con.close()
    def regressions(self,run_id): return self._where('phase7_e2e_regressions','run_id',run_id)
    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO phase7_e2e_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def events(self): return self._all('phase7_e2e_events')
    def _where(self,table,col,val):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} WHERE {col}=? ORDER BY rowid',(val,)).fetchall()]
        finally: con.close()
    def _all(self,table):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()
