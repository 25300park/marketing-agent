import json, copy
from pathlib import Path
from contextlib import contextmanager

from database_sql import PortableIntegrityError, open_store_connection
class ExperimentStore:
    def __init__(self,path):
        self.path=str(path); self._init()
    @contextmanager
    def connect(self):
        c=open_store_connection(self.path)
        try:
            yield c; c.commit()
        finally: c.close()
    def _init(self):
        with self.connect() as c:
            c.execute('create table if not exists experiments(id integer primary key, experiment_id text, payload text)')
            c.execute('create table if not exists variants(id integer primary key, experiment_id text, payload text)')
            c.execute('create table if not exists bindings(id integer primary key, experiment_id text, payload text)')
            c.execute('create table if not exists results(id integer primary key, experiment_id text, fingerprint text unique, payload text)')
            c.execute('create table if not exists events(id integer primary key, experiment_id text, event_type text, payload text)')
    def append_experiment(self,e):
        with self.connect() as c: c.execute('insert into experiments(experiment_id,payload) values(?,?)',(e['experiment_id'],json.dumps(e,sort_keys=True)))
    def append_variant(self,eid,v):
        with self.connect() as c: c.execute('insert into variants(experiment_id,payload) values(?,?)',(eid,json.dumps(v,sort_keys=True)))
    def append_binding(self,eid,b):
        with self.connect() as c: c.execute('insert into bindings(experiment_id,payload) values(?,?)',(eid,json.dumps(b,sort_keys=True)))
    def append_result(self,eid,fp,r):
        try:
            with self.connect() as c: c.execute('insert into results(experiment_id,fingerprint,payload) values(?,?,?)',(eid,fp,json.dumps(r,sort_keys=True)))
            return True
        except PortableIntegrityError: return False
    def append_event(self,eid,t,p=None):
        with self.connect() as c: c.execute('insert into events(experiment_id,event_type,payload) values(?,?,?)',(eid,t,json.dumps(p or {},sort_keys=True)))
    def _rows(self,table,eid=None):
        q=f'select payload from {table}'; args=()
        if eid is not None: q+=' where experiment_id=?'; args=(eid,)
        with self.connect() as c: rows=c.execute(q,args).fetchall()
        return [json.loads(r[0]) for r in rows]
    def experiments(self): return copy.deepcopy(self._rows('experiments'))
    def variants(self,eid): return copy.deepcopy(self._rows('variants',eid))
    def bindings(self,eid): return copy.deepcopy(self._rows('bindings',eid))
    def results(self,eid=None): return copy.deepcopy(self._rows('results',eid))
    def events(self,eid=None): return copy.deepcopy(self._rows('events',eid))
