import json, sqlite3
from database_sql import open_store_connection, execute_insert_or_replace

class ControlledOptimizationExecutionStore:
    def __init__(self,db_path='controlled_optimization_executions.db'):
        self.db_path=str(db_path); self._init()
    def _connect(self):
        con=open_store_connection(self.db_path); con.row_factory=sqlite3.Row; return con
    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS optimization_executions(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_steps(id TEXT PRIMARY KEY, execution_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_attempts(id TEXT PRIMARY KEY, execution_id TEXT, request_fingerprint TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_receipts(id TEXT PRIMARY KEY, execution_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_verifications(id INTEGER PRIMARY KEY AUTOINCREMENT, execution_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_rollbacks(id TEXT PRIMARY KEY, execution_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_execution_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS optimization_measurement_handoffs(id TEXT PRIMARY KEY, execution_id TEXT, payload TEXT NOT NULL);
            '''); con.commit()
        finally: con.close()
    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True
    def upsert_execution(self,rec):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_executions WHERE fingerprint=?',(rec['fingerprint'],)).fetchone()
            if row: return json.loads(row['payload'])
            con.execute('INSERT INTO optimization_executions(id,fingerprint,payload) VALUES(?,?,?)',(rec['execution_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); return dict(rec)
        finally: con.close()
    def get(self,execution_id):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_executions WHERE id=?',(execution_id,)).fetchone(); return json.loads(row['payload']) if row else None
        finally: con.close()
    def replace(self,execution_id,rec):
        con=self._connect()
        try: con.execute('UPDATE optimization_executions SET payload=? WHERE id=?',(json.dumps(rec,sort_keys=True),execution_id)); con.commit(); return dict(rec)
        finally: con.close()
    def append_attempt(self,rec):
        con=self._connect()
        try:
            row=con.execute('SELECT payload FROM optimization_execution_attempts WHERE request_fingerprint=? ORDER BY rowid DESC LIMIT 1',(rec['request_fingerprint'],)).fetchone()
            if row: return json.loads(row['payload'])
            con.execute('INSERT INTO optimization_execution_attempts(id,execution_id,request_fingerprint,payload) VALUES(?,?,?,?)',(rec['attempt_id'],rec['execution_id'],rec['request_fingerprint'],json.dumps(rec,sort_keys=True))); con.commit(); return dict(rec)
        finally: con.close()
    def attempts_for(self,execution_id): return self._where('optimization_execution_attempts','execution_id',execution_id)
    def append_receipt(self, rec):
        con = self._connect()
        try:
            execute_insert_or_replace(con, table='optimization_execution_receipts', columns=('id', 'execution_id', 'payload'), values=(rec['receipt_id'], rec['execution_id'], json.dumps(rec, sort_keys=True)), conflict_columns=('id',))
            con.commit()
            return dict(rec)
        finally:
            con.close()
    def latest_receipt(self,execution_id):
        items=self._where('optimization_execution_receipts','execution_id',execution_id); return items[-1] if items else None
    def append_verification(self,execution_id,payload):
        con=self._connect()
        try: con.execute('INSERT INTO optimization_execution_verifications(execution_id,payload) VALUES(?,?)',(execution_id,json.dumps(payload,sort_keys=True))); con.commit(); return dict(payload)
        finally: con.close()
    def latest_verification(self,execution_id):
        items=self._where('optimization_execution_verifications','execution_id',execution_id); return items[-1] if items else None
    def append_rollback(self, rec):
        con = self._connect()
        try:
            execute_insert_or_replace(con, table='optimization_execution_rollbacks', columns=('id', 'execution_id', 'payload'), values=(rec['rollback_execution_id'], rec['original_execution_id'], json.dumps(rec, sort_keys=True)), conflict_columns=('id',))
            con.commit()
            return dict(rec)
        finally:
            con.close()
    def latest_rollback(self,execution_id):
        items=self._where('optimization_execution_rollbacks','execution_id',execution_id); return items[-1] if items else None
    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try: con.execute('INSERT INTO optimization_execution_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()
    def append_measurement_handoff(self, rec):
        con = self._connect()
        try:
            execute_insert_or_replace(con, table='optimization_measurement_handoffs', columns=('id', 'execution_id', 'payload'), values=(rec['execution_id'], rec['execution_id'], json.dumps(rec, sort_keys=True)), conflict_columns=('id',))
            con.commit()
            return dict(rec)
        finally:
            con.close()
    def measurement_handoff(self,execution_id):
        items=self._where('optimization_measurement_handoffs','execution_id',execution_id); return items[-1] if items else None
    def _where(self,table,col,val):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} WHERE {col}=? ORDER BY rowid',(val,)).fetchall()]
        finally: con.close()
    def _all(self,table):
        con=self._connect()
        try: return [json.loads(r['payload']) for r in con.execute(f'SELECT payload FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()
    def executions(self): return self._all('optimization_executions')
    def history(self): return self._all('optimization_execution_events')
