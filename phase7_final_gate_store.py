import json, sqlite3
class Phase7FinalGateStore:
    def __init__(self,db_path='phase7_final_gate.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        c=sqlite3.connect(self.db_path); c.row_factory=sqlite3.Row; return c
    def _init(self):
        c=self._connect()
        try:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS phase7_final_gate_runs(gate_id TEXT PRIMARY KEY,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_final_gate_evidence(gate_id TEXT,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_final_gate_domains(gate_id TEXT,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_final_gate_providers(gate_id TEXT,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_final_gate_findings(gate_id TEXT,payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS phase7_final_gate_events(event_type TEXT,payload TEXT NOT NULL);
            '''); c.commit()
        finally: c.close()
    def connection_clean(self):
        c=self._connect(); c.close(); return True
    def save_run(self,rec):
        c=self._connect()
        try:
            c.execute('INSERT OR IGNORE INTO phase7_final_gate_runs(gate_id,payload) VALUES(?,?)',(rec['final_gate_id'],json.dumps(rec,sort_keys=True))); c.commit()
            row=c.execute('SELECT payload FROM phase7_final_gate_runs WHERE gate_id=?',(rec['final_gate_id'],)).fetchone(); return json.loads(row['payload'])
        finally: c.close()
    def append(self,table,gate_id,payload):
        c=self._connect()
        try: c.execute(f'INSERT INTO {table}(gate_id,payload) VALUES(?,?)',(gate_id,json.dumps(payload,sort_keys=True))); c.commit()
        finally: c.close()
    def all_runs(self):
        c=self._connect()
        try: return [json.loads(r['payload']) for r in c.execute('SELECT payload FROM phase7_final_gate_runs ORDER BY rowid').fetchall()]
        finally: c.close()
    def get(self,gate_id):
        c=self._connect()
        try:
            r=c.execute('SELECT payload FROM phase7_final_gate_runs WHERE gate_id=?',(gate_id,)).fetchone(); return json.loads(r['payload']) if r else None
        finally: c.close()
    def rows(self,table,gate_id):
        c=self._connect()
        try: return [json.loads(r['payload']) for r in c.execute(f'SELECT payload FROM {table} WHERE gate_id=? ORDER BY rowid',(gate_id,)).fetchall()]
        finally: c.close()
    def event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        c=self._connect()
        try: c.execute('INSERT INTO phase7_final_gate_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); c.commit()
        finally: c.close()
