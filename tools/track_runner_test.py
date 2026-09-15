# -*- coding: utf-8 -*-
import importlib.util
import tempfile
from pathlib import Path

p = Path(__file__).with_name('track_runner.py')
s = importlib.util.spec_from_file_location('r', p)
r = importlib.util.module_from_spec(s)
s.loader.exec_module(r)

def ok(v, m):
    if not v:
        raise AssertionError(m)
    print(m, '= PASS')

print('=== TRACK RUNNER V3 CONTRACT ===')

state = {'completed':['4-H-1','4-H-2','4-H-3']}
ok(r.next_track(state) == '4-H-4', 'NEXT_4H4')
state['completed'] += ['4-H-4','4-H-5','4-H-6','4-H-7']
ok(r.next_track(state) == '5-A', 'TRACK4H_CONTINUES_TO_5A')

state5 = {'completed':[
    '4-H-1','4-H-2','4-H-3','4-H-4','4-H-5','4-H-6','4-H-7',
    '5-A','5-B','5-C','5-D','5-E'
]}
ok(r.next_track(state5) == '5-F', 'NEXT_5F')
state5['completed'].append('5-F')
ok(r.next_track(state5) == '6-A', 'TRACK5_CONTINUES_TO_6A')

state6 = {'completed':[
    '4-H-1','4-H-2','4-H-3','4-H-4','4-H-5','4-H-6','4-H-7',
    '5-A','5-B','5-C','5-D','5-E','5-F'
]}
ok(r.next_track(state6) == '6-A', 'NEXT_6A')
state6['completed'] += ['6-A','6-B','6-C','6-D']
ok(r.next_track(state6) == '6-E', 'NEXT_6E')
state6['completed'].append('6-E')
ok(r.next_track(state6) == '7-A', 'TRACK6_CONTINUES_TO_7A')

with tempfile.TemporaryDirectory() as td:
    oldR, oldP = r.ROOT, r.REPORTS
    r.ROOT = Path(td)
    r.REPORTS = Path(td) / 'reports'
    q = r.report('6-A', [('x', True, 'ok')], True)
    ok('Result: **PASS**' in q.read_text(encoding='utf-8'), 'REPORT')
    r.ROOT, r.REPORTS = oldR, oldP

synthetic = [
    {'Name':'python.exe','CommandLine':'python.exe production_supervisor.py'},
    {'Name':'python.exe','CommandLine':'python.exe production_server.py'},
    {'Name':'powershell.exe','CommandLine':"Where-Object { $_.CommandLine -match 'production_supervisor.py|production_server.py' }"},
]
sup, srv = r.count_runtime_processes(synthetic)
ok((sup, srv) == (1, 1), 'PROCESS_COUNT_EXCLUDES_DIAGNOSTIC_SHELL')


source = p.read_text(encoding='utf-8')
ok("d2.get('summary') is None" in source, 'SUMMARY_NULL_READ_CONTRACT')


state7={'completed':['4-H-1','4-H-2','4-H-3','4-H-4','4-H-5','4-H-6','4-H-7','5-A','5-B','5-C','5-D','5-E','5-F','6-A','6-B','6-C','6-D','6-E']}
ok(r.next_track(state7)=='7-A','NEXT_7A')
state7['completed'] += ['7-A','7-B','7-C','7-D']
ok(r.next_track(state7)=='7-E','NEXT_7E')
state7['completed'].append('7-E')
ok(r.next_track(state7) == '8-A','TRACK7_CONTINUES_TO_8A')


original_run = r.subprocess.run
class _FakeCompleted:
    returncode = 0
    stdout = 'SECURITY_STABILITY = PASS\n' + ('X' * 3000) + '\nPHASE20_FINAL_GATE = PASS\n'
    stderr = ''
def _fake_run(*args, **kwargs):
    return _FakeCompleted()
r.subprocess.run = _fake_run
try:
    rc_full, out_full = r._phase20_output()
    ok(rc_full == 0, 'PHASE20_FULL_OUTPUT_RC')
    ok('SECURITY_STABILITY = PASS' in out_full, 'PHASE20_FULL_OUTPUT_CONTRACT')
finally:
    r.subprocess.run = original_run


state8={'completed':['4-H-1','4-H-2','4-H-3','4-H-4','4-H-5','4-H-6','4-H-7','5-A','5-B','5-C','5-D','5-E','5-F','6-A','6-B','6-C','6-D','6-E','7-A','7-B','7-C','7-D','7-E']}
ok(r.next_track(state8)=='8-A','NEXT_8A')
state8['completed'] += ['8-A','8-B','8-C']
ok(r.next_track(state8)=='8-D','NEXT_8D')
state8['completed'].append('8-D')
ok(r.next_track(state8) == '9-A','TRACK8_CONTINUES_TO_9A')


state9={'completed':['4-H-1','4-H-2','4-H-3','4-H-4','4-H-5','4-H-6','4-H-7','5-A','5-B','5-C','5-D','5-E','5-F','6-A','6-B','6-C','6-D','6-E','7-A','7-B','7-C','7-D','7-E','8-A','8-B','8-C','8-D']}
ok(r.next_track(state9)=='9-A','NEXT_9A')
state9['completed'] += ['9-A','9-B']
ok(r.next_track(state9)=='9-C','NEXT_9C')
state9['completed'].append('9-C')
ok(r.next_track(state9) is None,'TRACK9_COMPLETE')

print('TRACK_RUNNER_V3_CONTRACT = PASS')
