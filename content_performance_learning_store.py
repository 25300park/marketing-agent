import json, sqlite3
from pathlib import Path
from database_sql import open_store_connection

class ContentPerformanceLearningStore:
    def __init__(self, db_path='content_learning.db'):
        self.db_path=str(db_path)
        self._init()

    def _connect(self):
        con=open_store_connection(self.db_path)
        con.row_factory=sqlite3.Row
        return con

    def _init(self):
        con=self._connect()
        try:
            con.executescript('''
            CREATE TABLE IF NOT EXISTS content_performance_records(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_feature_records(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_learning_records(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_learning_evidence(id INTEGER PRIMARY KEY AUTOINCREMENT, learning_id TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_learning_conflicts(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_learning_events(id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS content_fatigue_signals(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL);
            ''')
            con.commit()
        finally: con.close()

    def connection_clean(self):
        con=self._connect(); con.execute('SELECT 1').fetchone(); con.close(); return True

    def append_performance(self, rec):
        con=self._connect()
        try:
            con.execute('INSERT OR IGNORE INTO content_performance_records(id,payload) VALUES(?,?)',(rec['content_performance_id'],json.dumps(rec,sort_keys=True)))
            con.commit()
        finally: con.close()

    def append_feature(self, rec):
        con=self._connect()
        try:
            con.execute('INSERT OR IGNORE INTO content_feature_records(id,payload) VALUES(?,?)',(rec['feature_hash'],json.dumps(rec,sort_keys=True)))
            con.commit()
        finally: con.close()

    def append_learning(self, rec):
        con=self._connect()
        try:
            try:
                con.execute('INSERT INTO content_learning_records(id,fingerprint,payload) VALUES(?,?,?)',(rec['content_learning_id'],rec['fingerprint'],json.dumps(rec,sort_keys=True)))
                dedup=False
            except sqlite3.IntegrityError:
                row=con.execute('SELECT id,payload FROM content_learning_records WHERE fingerprint=?',(rec['fingerprint'],)).fetchone()
                dedup=True
                if row:
                    existing=json.loads(row['payload']); existing['deduplicated']=True; con.commit(); return existing
            con.commit(); out=dict(rec); out['deduplicated']=dedup; return out
        finally: con.close()

    def append_evidence(self, learning_id, rec):
        payload=dict(rec); payload['upstream_mutated']=False
        con=self._connect()
        try:
            con.execute('INSERT INTO content_learning_evidence(learning_id,payload) VALUES(?,?)',(learning_id,json.dumps(payload,sort_keys=True))); con.commit()
        finally: con.close()

    def append_event(self,event_type,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try:
            con.execute('INSERT INTO content_learning_events(event_type,payload) VALUES(?,?)',(event_type,json.dumps(data,sort_keys=True))); con.commit()
        finally: con.close()

    def append_conflict(self,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try:
            con.execute('INSERT INTO content_learning_conflicts(payload) VALUES(?)',(json.dumps(data,sort_keys=True),)); con.commit()
        finally: con.close()

    def append_fatigue(self,payload):
        data=dict(payload); data['upstream_mutated']=False
        con=self._connect()
        try:
            con.execute('INSERT INTO content_fatigue_signals(payload) VALUES(?)',(json.dumps(data,sort_keys=True),)); con.commit()
        finally: con.close()

    def _all(self, table, col='payload'):
        con=self._connect()
        try: return [json.loads(r[col]) for r in con.execute(f'SELECT {col} FROM {table} ORDER BY rowid').fetchall()]
        finally: con.close()

    def performances(self): return self._all('content_performance_records')
    def features(self): return self._all('content_feature_records')
    def learnings(self): return self._all('content_learning_records')
    def conflicts(self): return self._all('content_learning_conflicts')
    def fatigue(self): return self._all('content_fatigue_signals')
    def history(self): return self._all('content_learning_events')
    def evidence(self): return self._all('content_learning_evidence')
