import sqlite3, json, copy
from pathlib import Path
from contextlib import contextmanager

class LearningMemoryStore:
    def __init__(self,path='learning_memory.db'):
        self.path=str(path); self._init()
    @contextmanager
    def _conn(self):
        c=sqlite3.connect(self.path)
        try: yield c; c.commit()
        finally: c.close()
    def _init(self):
        with self._conn() as c:
            for t in ('marketing_learning_records','marketing_learning_evidence','marketing_learning_conflicts','marketing_learning_events','marketing_learning_revalidations'):
                c.execute(f'CREATE TABLE IF NOT EXISTS {t} (id INTEGER PRIMARY KEY AUTOINCREMENT, learning_id TEXT, fingerprint TEXT, payload TEXT NOT NULL)')
    def _append(self,t,learning_id,payload,fingerprint=None):
        with self._conn() as c: c.execute(f'INSERT INTO {t}(learning_id,fingerprint,payload) VALUES(?,?,?)',(learning_id,fingerprint,json.dumps(payload,sort_keys=True)))
    def _all(self,t,learning_id=None):
        q=f'SELECT payload FROM {t}'; a=[]
        if learning_id is not None: q+=' WHERE learning_id=?'; a=[learning_id]
        q+=' ORDER BY id'
        with self._conn() as c: rows=c.execute(q,a).fetchall()
        return [json.loads(r[0]) for r in rows]
    def append_learning(self,x): self._append('marketing_learning_records',x['learning_id'],copy.deepcopy(x),x.get('fingerprint'))
    def append_evidence(self,lid,x): self._append('marketing_learning_evidence',lid,copy.deepcopy(x),x.get('fingerprint'))
    def append_conflict(self,lid,x): self._append('marketing_learning_conflicts',lid,copy.deepcopy(x))
    def append_event(self,lid,event_type,detail): self._append('marketing_learning_events',lid,{'learning_id':lid,'event_type':event_type,'detail':copy.deepcopy(detail)})
    def append_revalidation(self,lid,x): self._append('marketing_learning_revalidations',lid,copy.deepcopy(x))
    def learning_records(self,lid=None): return self._all('marketing_learning_records',lid)
    def evidence(self,lid=None): return self._all('marketing_learning_evidence',lid)
    def conflicts(self,lid=None): return self._all('marketing_learning_conflicts',lid)
    def events(self,lid=None): return self._all('marketing_learning_events',lid)
    def revalidations(self,lid=None): return self._all('marketing_learning_revalidations',lid)
    def find_fingerprint(self,fp):
        with self._conn() as c: row=c.execute('SELECT payload FROM marketing_learning_records WHERE fingerprint=? ORDER BY id LIMIT 1',(fp,)).fetchone()
        return json.loads(row[0]) if row else None
    def table_names(self):
        with self._conn() as c: rows=c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'marketing_learning_%'").fetchall()
        return {r[0] for r in rows}
    def connection_clean(self):
        with self._conn() as c: c.execute('SELECT 1').fetchone()
        try:
            with self._conn() as c: c.execute('SELECT 1').fetchone()
            return True
        except Exception: return False
