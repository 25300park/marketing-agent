import sqlite3, json, copy
from contextlib import contextmanager
from database_sql import open_store_connection

class CrossChannelIntelligenceStore:
    def __init__(self,path='cross_channel_intelligence.db'):
        self.path=str(path); self._init()
    @contextmanager
    def _conn(self):
        c=open_store_connection(self.path)
        try: yield c; c.commit()
        finally: c.close()
    def _init(self):
        with self._conn() as c:
            for t in ('cross_channel_intelligence','cross_channel_comparisons','optimization_opportunities','optimization_signals','optimization_evidence','optimization_events'):
                c.execute(f'CREATE TABLE IF NOT EXISTS {t} (id INTEGER PRIMARY KEY AUTOINCREMENT, intelligence_id TEXT, fingerprint TEXT, payload TEXT NOT NULL)')
    def _append(self,t,i,p,fp=None):
        with self._conn() as c: c.execute(f'INSERT INTO {t}(intelligence_id,fingerprint,payload) VALUES(?,?,?)',(i,fp,json.dumps(p,sort_keys=True)))
    def _all(self,t):
        with self._conn() as c: rows=c.execute(f'SELECT payload FROM {t} ORDER BY id').fetchall()
        return [json.loads(x[0]) for x in rows]
    def append_intelligence(self,x): self._append('cross_channel_intelligence',x['intelligence_id'],copy.deepcopy(x),x.get('fingerprint'))
    def append_comparison(self,i,x): self._append('cross_channel_comparisons',i,copy.deepcopy(x))
    def append_opportunity(self,i,x): self._append('optimization_opportunities',i,copy.deepcopy(x))
    def append_signal(self,i,x): self._append('optimization_signals',i,copy.deepcopy(x))
    def append_evidence(self,i,x): self._append('optimization_evidence',i,copy.deepcopy(x))
    def append_event(self,i,event_type,detail): self._append('optimization_events',i,{'intelligence_id':i,'event_type':event_type,'detail':copy.deepcopy(detail)})
    def intelligence(self): return self._all('cross_channel_intelligence')
    def comparisons(self): return self._all('cross_channel_comparisons')
    def opportunities(self): return self._all('optimization_opportunities')
    def signals(self): return self._all('optimization_signals')
    def evidence(self): return self._all('optimization_evidence')
    def events(self): return self._all('optimization_events')
    def find_fingerprint(self,fp):
        with self._conn() as c: row=c.execute('SELECT payload FROM cross_channel_intelligence WHERE fingerprint=? ORDER BY id LIMIT 1',(fp,)).fetchone()
        return json.loads(row[0]) if row else None
    def connection_clean(self):
        try:
            with self._conn() as c: c.execute('SELECT 1').fetchone()
            with self._conn() as c: c.execute('SELECT 1').fetchone()
            return True
        except Exception: return False
