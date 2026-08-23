# -*- coding: utf-8 -*-
import sqlite3,json,time,uuid
class _AutoClosingConnection(sqlite3.Connection):
    def __enter__(self):return self
    def __exit__(self,*args):
        try:self.commit()
        finally:self.close()
class CrossChannelE2EStore:
    def __init__(self,path):self.path=str(path);self._init()
    def connect(self):
        c=sqlite3.connect(self.path,factory=_AutoClosingConnection);c.row_factory=sqlite3.Row;return c
    def _init(self):
        with self.connect() as c:c.execute('CREATE TABLE IF NOT EXISTS cross_channel_events (id TEXT PRIMARY KEY, run_id TEXT, provider TEXT, kind TEXT, event TEXT, created_at REAL, data TEXT)')
    def append(self,run_id,provider,kind,event,**data):
        row={'event_id':'CCE-'+uuid.uuid4().hex,'run_id':str(run_id or ''),'provider':str(provider or '').upper(),'kind':str(kind),'event':str(event),'created_at':time.time(),**data}
        with self.connect() as c:c.execute('INSERT INTO cross_channel_events VALUES (?,?,?,?,?,?,?)',(row['event_id'],row['run_id'],row['provider'],row['kind'],row['event'],row['created_at'],json.dumps(row,ensure_ascii=False,sort_keys=True)))
        return row
    def evidence(self,run_id=None,provider=None,kind=None):
        q='SELECT data FROM cross_channel_events';args=[];where=[]
        for col,val in [('run_id',run_id),('provider',str(provider).upper() if provider else None),('kind',kind)]:
            if val:where.append(f'{col}=?');args.append(val)
        if where:q+=' WHERE '+' AND '.join(where)
        q+=' ORDER BY created_at,id'
        with self.connect() as c:return [json.loads(x['data']) for x in c.execute(q,args).fetchall()]
