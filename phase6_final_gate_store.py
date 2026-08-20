# -*- coding: utf-8 -*-
import sqlite3,json,time,uuid
class _AutoClosingConnection(sqlite3.Connection):
    def __enter__(self): return self
    def __exit__(self,*args):
        try:self.commit()
        finally:self.close()
class Phase6FinalGateStore:
    def __init__(self,path):self.path=str(path);self._init()
    def connect(self):
        c=sqlite3.connect(self.path,factory=_AutoClosingConnection);c.row_factory=sqlite3.Row;return c
    def _init(self):
        with self.connect() as c:c.execute('CREATE TABLE IF NOT EXISTS phase6_final_gate_snapshots (id TEXT PRIMARY KEY, created_at REAL, data TEXT)')
    def append(self,snapshot):
        row=dict(snapshot);row.setdefault('final_gate_id','FG6-'+uuid.uuid4().hex);row.setdefault('evaluated_at',time.time())
        with self.connect() as c:c.execute('INSERT INTO phase6_final_gate_snapshots VALUES (?,?,?)',(row['final_gate_id'],row['evaluated_at'],json.dumps(row,ensure_ascii=False,sort_keys=True)))
        return row
    def history(self):
        with self.connect() as c:return [json.loads(r['data']) for r in c.execute('SELECT data FROM phase6_final_gate_snapshots ORDER BY created_at,id').fetchall()]
    def latest(self):
        h=self.history();return h[-1] if h else None
    def get(self,final_gate_id):
        with self.connect() as c:
            r=c.execute('SELECT data FROM phase6_final_gate_snapshots WHERE id=?',(final_gate_id,)).fetchone();return json.loads(r['data']) if r else None
