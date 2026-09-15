# -*- coding: utf-8 -*-
from pathlib import Path
import argparse, json, os, subprocess, sys, time, urllib.request, urllib.error
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'reports'
STATE = REPORTS / 'track_runner_state.json'
BASE = os.getenv('TRACK_RUNNER_BASE_URL','http://127.0.0.1:5000').rstrip('/')
CID = os.getenv('TRACK_RUNNER_CAMPAIGN_ID','CMP-819F2D011E8366FE')
TRACKS = ['4-H-4', '4-H-5', '4-H-6', '4-H-7', '5-A', '5-B', '5-C', '5-D', '5-E', '5-F', '6-A', '6-B', '6-C', '6-D', '6-E', '7-A', '7-B', '7-C', '7-D', '7-E', '8-A', '8-B', '8-C', '8-D', '9-A', '9-B', '9-C']
SEED = ['4-H-1','4-H-2','4-H-3']

def state_load():
    REPORTS.mkdir(exist_ok=True)
    if STATE.exists():
        return json.loads(STATE.read_text(encoding='utf-8'))
    return {'completed':SEED[:], 'history':[]}

def state_save(s):
    REPORTS.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')

def next_track(s):
    done=set(s.get('completed',[]))
    return next((t for t in TRACKS if t not in done), None)

def get(path, timeout=15):
    t=time.perf_counter()
    try:
        with urllib.request.urlopen(BASE+path,timeout=timeout) as r:
            d=json.loads(r.read().decode('utf-8','replace'))
            return r.status,d,time.perf_counter()-t,''
    except urllib.error.HTTPError as e:
        return e.code,None,time.perf_counter()-t,str(e)
    except Exception as e:
        return 0,None,time.perf_counter()-t,f'{type(e).__name__}: {e}'

def cmd(args, timeout=600):
    p=subprocess.run(args,cwd=ROOT,text=True,capture_output=True,timeout=timeout)
    return p.returncode,(p.stdout+p.stderr)[-1200:]

def count_runtime_processes(items):
    items = [items] if isinstance(items, dict) else list(items or [])
    python_items = [
        x for x in items
        if str(x.get('Name','')).lower() == 'python.exe'
    ]
    sup = sum(
        1 for x in python_items
        if 'production_supervisor.py' in str(x.get('CommandLine',''))
    )
    srv = sum(
        1 for x in python_items
        if 'production_server.py' in str(x.get('CommandLine',''))
    )
    return sup, srv


def process_count():
    ps="Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'production_supervisor.py|production_server.py' } | Select-Object Name,CommandLine | ConvertTo-Json -Compress"
    rc,out=cmd(['powershell','-NoProfile','-Command',ps],60)
    if rc or not out.strip(): return 0,0
    try:
        d=json.loads(out)
        return count_runtime_processes(d)
    except Exception: return -1,-1

def report(track, rows, ok):
    REPORTS.mkdir(exist_ok=True)
    p=REPORTS/f"{track.replace('-','_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    lines=[f'# {track} Report','',f'Result: **{"PASS" if ok else "FAIL"}**','','| Check | Result | Detail |','|---|---|---|']
    for n,o,d in rows:
        detail=str(d).replace('|','/').replace('\n',' ')[:900]
        lines.append(f'| {n} | {"PASS" if o else "FAIL"} | {detail} |')
    p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return p

def h4():
    paths=['/health/live','/health/ready','/api/production-health','/api/live-monitoring',f'/api/phase4b/campaigns/{CID}/operations',f'/api/phase4b/campaigns/{CID}/summary']
    fail=[]; lat=[]
    for _ in range(100):
        for path in paths:
            c,d,t,e=get(path); lat.append(t)
            if c!=200 or not isinstance(d,dict) or d.get('ok') is not True: fail.append((path,c,e))
    sup,srv=process_count()
    return [('600 read-only requests',not fail,f'fail={len(fail)} avg={sum(lat)/len(lat):.3f}s max={max(lat):.3f}s'),('single production instance',sup==1 and srv==1,f'supervisor={sup} server={srv}')]

def mem():
    ps="$p=Get-CimInstance Win32_Process|Where-Object {$_.CommandLine -match 'production_server.py'}|Select-Object -First 1;if($p){Get-Process -Id $p.ProcessId|Select-Object WorkingSet64,HandleCount|ConvertTo-Json -Compress}"
    rc,out=cmd(['powershell','-NoProfile','-Command',ps],60)
    return json.loads(out) if rc==0 and out.strip().startswith('{') else None

def h5():
    seconds=int(os.getenv('TRACK_RUNNER_SOAK_SECONDS','600')); interval=30; samples=[]; fail=[]; start=time.time()
    while True:
        for path in ['/health/live','/health/ready','/api/live-monitoring']:
            c,d,_,e=get(path)
            if c!=200 or not isinstance(d,dict) or d.get('ok') is not True: fail.append((path,c,e))
        m=mem()
        if m: samples.append(m)
        if time.time()-start>=seconds: break
        time.sleep(interval)
    growth=(samples[-1]['WorkingSet64']-samples[0]['WorkingSet64']) if len(samples)>1 else 10**18
    hg=(samples[-1]['HandleCount']-samples[0]['HandleCount']) if len(samples)>1 else 10**9
    return [('soak health',not fail,f'{seconds}s fail={len(fail)} samples={len(samples)}'),('memory growth',growth<=64*1024*1024,f'growth={growth}'),('handle growth',hg<=200,f'growth={hg}')]

def h6():
    sup,srv=process_count(); c,o,_,e=get(f'/api/phase4b/campaigns/{CID}/operations'); c2,s,_,e2=get(f'/api/phase4b/campaigns/{CID}/summary')
    ops=(o or {}).get('operations',{}); sm=(s or {}).get('summary',{})
    preserved=(c==200 and (ops.get('campaign') or {}).get('status')=='COMPLETED' and (ops.get('operation') or {}).get('status')=='COMPLETED' and sum(1 for x in ops.get('schedules',[]) if x.get('status')=='MOCK_PUBLISHED')==16)
    summary=(c2==200 and sm.get('final_status')=='COMPLETED' and sm.get('campaign_id')==CID)
    return [('single instance',sup==1 and srv==1,f'supervisor={sup} server={srv}'),('campaign persistence',preserved,e),('summary persistence',summary,e2)]

def h7():
    rows=[]
    for args,name in [([sys.executable,'phase4g_frontend_hardening_test.py'],'frontend hardening'),([sys.executable,'phase4g_static_exposure_test.py'],'static exposure'),([sys.executable,'phase4e4_ui_wiring_test.py'],'phase4e4 UI'),([sys.executable,'phase20_verify.py'],'phase20'),(['git','diff','--check'],'git diff')]:
        rc,out=cmd(args); rows.append((name,rc==0,out))
    c,d,_,e=get('/health/ready'); rows.append(('runtime ready',c==200 and isinstance(d,dict) and d.get('status')=='READY',e))
    return rows


def _t5_ops_summary():
    c,o,_,e=get(f'/api/phase4b/campaigns/{CID}/operations')
    c2,s,_,e2=get(f'/api/phase4b/campaigns/{CID}/summary')
    return c,(o or {}).get('operations',{}),e,c2,(s or {}).get('summary',{}),e2

def t5a():
    rows=[]
    for p,label,expected in [('/health/live','health live','ALIVE'),('/health/ready','health ready','READY')]:
        c,d,_,e=get(p)
        rows.append((label,c==200 and isinstance(d,dict) and d.get('status')==expected,e or f'code={c}'))
    c,d,_,e=get('/api/production-health')
    rows.append(('production health',c==200 and isinstance(d,dict) and d.get('ok') is True,e or f'code={c}'))
    sup,srv=process_count()
    rows.append(('single production instance',sup==1 and srv==1,f'supervisor={sup} server={srv}'))
    return rows

def t5b():
    c,ops,e,c2,sm,e2=_t5_ops_summary()
    camp=ops.get('campaign') or {}; op=ops.get('operation') or {}; sched=ops.get('schedules') or []
    return [
        ('campaign completed',c==200 and camp.get('status')=='COMPLETED',str(camp.get('status'))),
        ('operation completed',op.get('status')=='COMPLETED',str(op.get('status'))),
        ('all schedules mock published',len(sched)>0 and all(x.get('status')=='MOCK_PUBLISHED' for x in sched),f'{sum(x.get("status")=="MOCK_PUBLISHED" for x in sched)}/{len(sched)}'),
        ('summary completed',c2==200 and sm.get('final_status')=='COMPLETED',e2 or str(sm.get('final_status'))),
        ('summary identity',sm.get('campaign_id')==CID,str(sm.get('campaign_id'))),
    ]

def t5c():
    _,ops,_,_,sm,_=_t5_ops_summary()
    approvals=sm.get('approval_history') or ops.get('approvals') or []
    channel_approvals=sm.get('channel_approvals') or []
    channels={str(x.get('channel')):x.get('decision') for x in channel_approvals}
    return [
        ('brief approval authority',any(x.get('approval_type')=='BRIEF_APPROVAL' and x.get('decision')=='APPROVED' and x.get('approver_id')=='CEO' for x in approvals),f'count={len(approvals)}'),
        ('final approval authority',any(x.get('approval_type')=='FINAL_PUBLISH_APPROVAL' and x.get('decision')=='APPROVED' and x.get('approver_id')=='CEO' for x in approvals),f'count={len(approvals)}'),
        ('facebook approved',channels.get('FACEBOOK')=='APPROVED',str(channels.get('FACEBOOK'))),
        ('instagram approved',channels.get('INSTAGRAM')=='APPROVED',str(channels.get('INSTAGRAM'))),
    ]

def t5d():
    _,ops,_,_,sm,_=_t5_ops_summary()
    receipts=ops.get('mock_publish_results') or sm.get('mock_publish_results') or []
    safe=bool(receipts) and all(x.get('delivery_status')=='MOCK_CONFIRMED' and x.get('execution_mode')=='NO_NETWORK' and x.get('external_delivery')=='NO_EXTERNAL_DELIVERY' and x.get('network_used') is False and str(x.get('publisher_agent_id'))=='10' and x.get('simulated') is True for x in receipts)
    policy=ops.get('delivery_policy') or {}
    return [
        ('mock receipts present',bool(receipts),f'count={len(receipts)}'),
        ('all receipts safe',safe,f'count={len(receipts)}'),
        ('delivery policy mock',policy.get('mode')=='MOCK' and policy.get('simulated') is True and policy.get('external_delivery')=='NO_EXTERNAL_DELIVERY',str(policy)),
        ('no action required',ops.get('action_required')==[],str(ops.get('action_required'))),
    ]

def t5e():
    rows=[]
    try:
        with urllib.request.urlopen(BASE+'/',timeout=15) as r:
            html=r.read().decode('utf-8','replace'); csp=r.headers.get('Content-Security-Policy','')
            rows += [
                ('root dashboard',r.status==200,f'code={r.status}'),
                ('phase4b runtime DOM',all(x in html for x in ['phase4b-campaign-operations','phase4b-campaign-summary','loadPhase4bCompletedCampaignDashboard']),f'html_len={len(html)}'),
                ('CSP active',bool(csp) and "default-src 'self'" in csp and "connect-src 'self'" in csp,csp[:200]),
                ('no external CDN','cdn.tailwindcss.com' not in html and 'cdnjs.cloudflare.com' not in html,''),
            ]
    except Exception as exc:
        return [('root dashboard',False,f'{type(exc).__name__}: {exc}')]
    for p in ['/assets/css/app.css','/assets/fontawesome/css/all.min.css']:
        try:
            with urllib.request.urlopen(BASE+p,timeout=15) as r:
                rows.append((f'asset {p}',r.status==200,f'code={r.status}'))
        except Exception as exc:
            rows.append((f'asset {p}',False,f'{type(exc).__name__}: {exc}'))
    return rows

def t5f():
    rows=[]
    for args,name in [
        ([sys.executable,'phase4g_frontend_hardening_test.py'],'frontend hardening'),
        ([sys.executable,'phase4g_static_exposure_test.py'],'static exposure'),
        ([sys.executable,'phase4e4_ui_wiring_test.py'],'phase4e4 UI'),
        ([sys.executable,'phase20_verify.py'],'phase20'),
        (['git','diff','--check'],'git diff'),
    ]:
        rc,out=cmd(args); rows.append((name,rc==0,out))
    c,d,_,e=get('/health/ready')
    rows.append(('runtime ready',c==200 and isinstance(d,dict) and d.get('status')=='READY',e or f'code={c}'))
    return rows


def _runtime_process_snapshot():
    ps = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.CommandLine -match 'production_supervisor.py|production_server.py' } | "
        "Select-Object ProcessId,ParentProcessId,Name,CommandLine | "
        "ConvertTo-Json -Compress"
    )
    rc, out = cmd(['powershell', '-NoProfile', '-Command', ps], 60)
    if rc or not out.strip():
        return []
    try:
        data = json.loads(out)
        return [data] if isinstance(data, dict) else list(data or [])
    except Exception:
        return []


def _find_server_pid():
    for x in _runtime_process_snapshot():
        if (
            str(x.get('Name', '')).lower() == 'python.exe'
            and 'production_server.py' in str(x.get('CommandLine', ''))
        ):
            try:
                return int(x.get('ProcessId'))
            except Exception:
                return None
    return None


def _wait_ready_with_new_pid(old_pid, timeout=75):
    deadline = time.time() + timeout
    last = ''
    while time.time() < deadline:
        new_pid = _find_server_pid()
        c, d, _, e = get('/health/ready', timeout=5)
        if (
            new_pid
            and new_pid != old_pid
            and c == 200
            and isinstance(d, dict)
            and d.get('status') == 'READY'
        ):
            return True, new_pid, 'READY'
        last = e or f'pid={new_pid} code={c}'
        time.sleep(1)
    return False, _find_server_pid(), last


def t6a():
    rows = []
    sup, srv = process_count()
    rows.append(('pre-fault single instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))

    old_pid = _find_server_pid()
    rows.append(('server pid resolved', bool(old_pid), f'old_pid={old_pid}'))
    if not old_pid:
        return rows

    rc, out = cmd(['taskkill', '/PID', str(old_pid), '/F'], 60)
    rows.append(('fault injection child kill', rc == 0, out))
    if rc != 0:
        return rows

    recovered, new_pid, detail = _wait_ready_with_new_pid(old_pid, timeout=75)
    rows.append(('supervisor child recovery', recovered, f'old_pid={old_pid} new_pid={new_pid} {detail}'))

    sup2, srv2 = process_count()
    rows.append(('post-recovery single instance', sup2 == 1 and srv2 == 1, f'supervisor={sup2} server={srv2}'))
    return rows


def t6b():
    rows = []

    c, _, _, e = get('/api/phase4b/campaigns/NO_SUCH_CAMPAIGN/operations')
    rows.append(('unknown campaign fail closed', c in {400, 404}, f'code={c} {e}'))

    c2, d2, _, e2 = get('/api/phase4b/campaigns/NO_SUCH_CAMPAIGN/summary')
    summary_absent = (
        c2 in {400, 404}
        or (
            c2 == 200
            and isinstance(d2, dict)
            and d2.get('ok') is True
            and d2.get('summary') is None
        )
    )
    rows.append((
        'unknown summary fail closed',
        summary_absent,
        f"code={c2} summary={d2.get('summary') if isinstance(d2, dict) else None} {e2}",
    ))

    try:
        req = urllib.request.Request(BASE + '/api/definitely-not-a-route', method='GET')
        with urllib.request.urlopen(req, timeout=10) as r:
            missing_code = r.status
    except urllib.error.HTTPError as exc:
        missing_code = exc.code
    except Exception:
        missing_code = 0

    rows.append(('unknown route fail closed', missing_code == 404, f'code={missing_code}'))

    c3, d3, _, e3 = get('/health/ready')
    rows.append((
        'runtime remains ready after failures',
        c3 == 200 and isinstance(d3, dict) and d3.get('status') == 'READY',
        e3 or f'code={c3}',
    ))
    return rows

def t6c():
    _, ops, _, _, sm, _ = _t5_ops_summary()
    receipts = ops.get('mock_publish_results') or sm.get('mock_publish_results') or []
    policy = ops.get('delivery_policy') or {}
    approvals = sm.get('approval_history') or ops.get('approvals') or []
    channel_approvals = sm.get('channel_approvals') or []

    receipt_safe = bool(receipts) and all(
        x.get('delivery_status') == 'MOCK_CONFIRMED'
        and x.get('execution_mode') == 'NO_NETWORK'
        and x.get('external_delivery') == 'NO_EXTERNAL_DELIVERY'
        and x.get('network_used') is False
        and str(x.get('publisher_agent_id')) == '10'
        and x.get('simulated') is True
        for x in receipts
    )

    final_approval = any(
        x.get('approval_type') == 'FINAL_PUBLISH_APPROVAL'
        and x.get('decision') == 'APPROVED'
        and x.get('approver_id') == 'CEO'
        for x in approvals
    )

    channel_safe = bool(channel_approvals) and all(
        x.get('decision') in {'APPROVED', 'HOLD'}
        for x in channel_approvals
    )

    return [
        ('publisher receipts remain no-network', receipt_safe, f'count={len(receipts)}'),
        ('delivery policy remains mock', policy.get('mode') == 'MOCK' and policy.get('simulated') is True and policy.get('external_delivery') == 'NO_EXTERNAL_DELIVERY', str(policy)),
        ('CEO final approval preserved', final_approval, f'approvals={len(approvals)}'),
        ('channel authority records preserved', channel_safe, f'channel_approvals={len(channel_approvals)}'),
        ('no action required', ops.get('action_required') == [], str(ops.get('action_required'))),
    ]


def t6d():
    c, ops, e, c2, sm, e2 = _t5_ops_summary()
    schedules = ops.get('schedules') or []
    receipts = ops.get('mock_publish_results') or []

    return [
        ('campaign persisted after recovery', c == 200 and (ops.get('campaign') or {}).get('status') == 'COMPLETED', e or str((ops.get('campaign') or {}).get('status'))),
        ('operation persisted after recovery', (ops.get('operation') or {}).get('status') == 'COMPLETED', str((ops.get('operation') or {}).get('status'))),
        ('schedules persisted', len(schedules) == 16 and all(x.get('status') == 'MOCK_PUBLISHED' for x in schedules), f'count={len(schedules)}'),
        ('receipts persisted', len(receipts) >= 18, f'count={len(receipts)}'),
        ('summary persisted', c2 == 200 and sm.get('final_status') == 'COMPLETED' and sm.get('campaign_id') == CID, e2 or str(sm.get('final_status'))),
    ]


def t6e():
    rows = []
    for args, name in [
        ([sys.executable, 'phase4g_frontend_hardening_test.py'], 'frontend hardening'),
        ([sys.executable, 'phase4g_static_exposure_test.py'], 'static exposure'),
        ([sys.executable, 'phase4e4_ui_wiring_test.py'], 'phase4e4 UI'),
        ([sys.executable, 'phase20_verify.py'], 'phase20'),
        (['git', 'diff', '--check'], 'git diff'),
    ]:
        rc, out = cmd(args)
        rows.append((name, rc == 0, out))

    c, d, _, e = get('/health/ready')
    rows.append(('runtime ready', c == 200 and isinstance(d, dict) and d.get('status') == 'READY', e or f'code={c}'))

    sup, srv = process_count()
    rows.append(('single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))

    exposed = []
    for p in ['/./.env', '/./marketing_agent_memory.db', '/assets/../.env']:
        code, _, _, _ = get(p)
        if code not in {403, 404}:
            exposed.append(f'{p}:{code}')
    rows.append(('static secret block preserved', not exposed, ','.join(exposed)))
    return rows


def _phase20_output():
    proc = subprocess.run(
        [sys.executable, 'phase20_verify.py'],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=600,
    )
    return proc.returncode, proc.stdout + proc.stderr

def _has_all_markers(out, markers):
    return all(marker in out for marker in markers)

def t7a():
    rc, out = _phase20_output()
    markers = [
        'NO_ROLE_SELF_ELEVATION = PASS',
        'NO_PRIVILEGE_ESCALATION = PASS',
        'NO_HUMAN_AUTHORIZATION_BYPASS = PASS',
        'NO_HUMAN_GO_LIVE_AUTHORIZATION_BYPASS = PASS',
    ]
    sup, srv = process_count()
    return [
        ('phase20 security baseline', rc == 0, out),
        ('role elevation blocked', _has_all_markers(out, markers), ', '.join(markers)),
        ('single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'),
    ]

def t7b():
    rc, out = _phase20_output()
    markers = [
        'NO_QA_BYPASS = PASS',
        'BUSINESS_WORKFLOW_ACCEPTANCE = PASS',
        'PUBLISH_DELIVERY_SAFETY_ACCEPTANCE = PASS',
    ]
    _, ops, _, _, sm, _ = _t5_ops_summary()
    qa_tasks = [x for x in (sm.get('task_statuses') or {}).items() if 'QA' in str(x[0]).upper()]
    return [
        ('QA bypass blocked', rc == 0 and _has_all_markers(out, markers), ', '.join(markers)),
        ('completed campaign has QA task state', bool(qa_tasks), f'qa_tasks={len(qa_tasks)}'),
        ('no action required', ops.get('action_required') == [], str(ops.get('action_required'))),
    ]

def t7c():
    rc, out = _phase20_output()
    markers = [
        'NO_CEO_BYPASS = PASS',
        'NO_HUMAN_AUTHORIZATION_BYPASS = PASS',
        'HUMAN_GO_LIVE_AUTHORIZATION_BOUNDARY_READY = PASS',
    ]
    _, ops, _, _, sm, _ = _t5_ops_summary()
    approvals = sm.get('approval_history') or ops.get('approvals') or []
    channel_approvals = sm.get('channel_approvals') or []
    brief = any(x.get('approval_type') == 'BRIEF_APPROVAL' and x.get('decision') == 'APPROVED' and x.get('approver_id') == 'CEO' for x in approvals)
    final = any(x.get('approval_type') == 'FINAL_PUBLISH_APPROVAL' and x.get('decision') == 'APPROVED' and x.get('approver_id') == 'CEO' for x in approvals)
    channels = {str(x.get('channel')): x.get('decision') for x in channel_approvals}
    return [
        ('CEO bypass blocked', rc == 0 and _has_all_markers(out, markers), ', '.join(markers)),
        ('brief CEO approval preserved', brief, f'approvals={len(approvals)}'),
        ('final CEO approval preserved', final, f'approvals={len(approvals)}'),
        ('channel approvals preserved', channels.get('FACEBOOK') == 'APPROVED' and channels.get('INSTAGRAM') == 'APPROVED', str(channels)),
    ]

def t7d():
    rc, out = _phase20_output()
    markers = [
        'NO_PUBLISHER_BYPASS = PASS',
        'NO_AUTO_EXTERNAL_PUBLISH = PASS',
        'NO_AUTO_GO_LIVE = PASS',
        'NO_AUTO_LIVE_ENABLEMENT = PASS',
    ]
    _, ops, _, _, sm, _ = _t5_ops_summary()
    receipts = ops.get('mock_publish_results') or sm.get('mock_publish_results') or []
    policy = ops.get('delivery_policy') or {}
    receipt_safe = bool(receipts) and all(
        x.get('delivery_status') == 'MOCK_CONFIRMED'
        and x.get('execution_mode') == 'NO_NETWORK'
        and x.get('external_delivery') == 'NO_EXTERNAL_DELIVERY'
        and x.get('network_used') is False
        and str(x.get('publisher_agent_id')) == '10'
        and x.get('simulated') is True
        for x in receipts
    )
    return [
        ('publisher bypass blocked', rc == 0 and _has_all_markers(out, markers), ', '.join(markers)),
        ('publisher agent 10 no-network boundary', receipt_safe, f'count={len(receipts)}'),
        ('delivery policy remains mock', policy.get('mode') == 'MOCK' and policy.get('simulated') is True and policy.get('external_delivery') == 'NO_EXTERNAL_DELIVERY', str(policy)),
    ]

def t7e():
    rows = []
    for args, name in [
        ([sys.executable, 'phase4g_frontend_hardening_test.py'], 'frontend hardening'),
        ([sys.executable, 'phase4g_static_exposure_test.py'], 'static exposure'),
        ([sys.executable, 'phase4e4_ui_wiring_test.py'], 'phase4e4 UI'),
        ([sys.executable, 'phase20_verify.py'], 'phase20'),
        (['git','diff','--check'], 'git diff'),
    ]:
        rc, out = cmd(args)
        rows.append((name, rc == 0, out))
    rc20, out20 = _phase20_output()
    secret_markers = [
        'NO_SECRET_VALUE_STORAGE = PASS',
        'NO_SECRET_VALUE_LOGGING = PASS',
        'NO_DIRECT_SECRET_ACCESS = PASS',
        'PII_SECRET_SAFETY = PASS',
        'SECURITY_STABILITY = PASS',
    ]
    rows.append(('secret boundary markers', rc20 == 0 and _has_all_markers(out20, secret_markers), ', '.join(secret_markers)))
    c, d, _, e = get('/health/ready')
    rows.append(('runtime ready', c == 200 and isinstance(d, dict) and d.get('status') == 'READY', e or f'code={c}'))
    return rows

def _runtime_lifecycle_snapshot():
    code = (
        "import json; "
        "from connectors.runtime_lifecycle import get_runtime_lifecycle_state; "
        "print(json.dumps(get_runtime_lifecycle_state() or {}, ensure_ascii=False))"
    )
    proc = subprocess.run(
        [sys.executable, '-c', code],
        cwd=ROOT,
        text=True,
        capture_output=True,
        timeout=60,
    )
    if proc.returncode != 0:
        return None, (proc.stdout + proc.stderr)[-600:]
    lines = [x.strip() for x in proc.stdout.splitlines() if x.strip()]
    for line in reversed(lines):
        if line.startswith('{') and line.endswith('}'):
            try:
                return json.loads(line), ''
            except Exception:
                pass
    return None, 'LIFECYCLE_JSON_NOT_FOUND'

def t8a():
    rows = []
    for p, label, expected in [
        ('/health/live', 'health live', 'ALIVE'),
        ('/health/ready', 'health ready', 'READY'),
    ]:
        c, d, _, e = get(p)
        rows.append((
            label,
            c == 200 and isinstance(d, dict) and d.get('status') == expected,
            e or f'code={c} status={(d or {}).get("status") if isinstance(d,dict) else None}',
        ))

    c, d, _, e = get('/api/production-health')
    rows.append(('production health API', c == 200 and isinstance(d, dict) and d.get('ok') is True, e or f'code={c}'))

    sup, srv = process_count()
    rows.append(('single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))

    lifecycle, le = _runtime_lifecycle_snapshot()
    scheduler = (lifecycle or {}).get('phase4b_campaign_scheduler_start') or {}
    rows.append(('runtime lifecycle running', isinstance(lifecycle, dict) and lifecycle.get('status') == 'RUNNING', le or str((lifecycle or {}).get('status'))))
    rows.append(('phase4b scheduler enabled', scheduler.get('ok') is True and scheduler.get('enabled') is True, str(scheduler)))
    return rows

def t8b():
    c, ops, e, c2, sm, e2 = _t5_ops_summary()
    schedules = ops.get('schedules') or []
    receipts = ops.get('mock_publish_results') or []
    approvals = sm.get('approval_history') or ops.get('approvals') or []
    channel_approvals = sm.get('channel_approvals') or []
    task_statuses = sm.get('task_statuses') or {}
    return [
        ('campaign operational record', c == 200 and (ops.get('campaign') or {}).get('status') == 'COMPLETED', e or str((ops.get('campaign') or {}).get('status'))),
        ('operation operational record', (ops.get('operation') or {}).get('status') == 'COMPLETED', str((ops.get('operation') or {}).get('status'))),
        ('schedule handoff complete', len(schedules) == 16 and all(x.get('status') == 'MOCK_PUBLISHED' for x in schedules), f'count={len(schedules)}'),
        ('summary handoff complete', c2 == 200 and sm.get('final_status') == 'COMPLETED' and sm.get('campaign_id') == CID, e2 or f'status={sm.get("final_status")}'),
        ('approval history retained', len(approvals) >= 2, f'count={len(approvals)}'),
        ('channel approval history retained', len(channel_approvals) >= 2, f'count={len(channel_approvals)}'),
        ('publisher receipts retained', len(receipts) >= 18, f'count={len(receipts)}'),
        ('task status summary retained', bool(task_statuses), f'count={len(task_statuses)}'),
    ]

def t8c():
    rc20, out20 = _phase20_output() if '_phase20_output' in globals() else cmd([sys.executable, 'phase20_verify.py'])
    _, ops, _, _, sm, _ = _t5_ops_summary()
    receipts = ops.get('mock_publish_results') or sm.get('mock_publish_results') or []
    policy = ops.get('delivery_policy') or {}
    markers = [
        'NO_AUTO_GO_LIVE = PASS',
        'NO_AUTO_LIVE_ENABLEMENT = PASS',
        'NO_AUTO_EXTERNAL_PUBLISH = PASS',
        'NO_QA_BYPASS = PASS',
        'NO_CEO_BYPASS = PASS',
        'NO_PUBLISHER_BYPASS = PASS',
        'NO_ROLE_SELF_ELEVATION = PASS',
        'NO_PRIVILEGE_ESCALATION = PASS',
        'NO_SECRET_VALUE_STORAGE = PASS',
        'NO_SECRET_VALUE_LOGGING = PASS',
        'NO_DIRECT_SECRET_ACCESS = PASS',
        'PII_SECRET_SAFETY = PASS',
    ]
    receipt_safe = bool(receipts) and all(
        x.get('delivery_status') == 'MOCK_CONFIRMED'
        and x.get('execution_mode') == 'NO_NETWORK'
        and x.get('external_delivery') == 'NO_EXTERNAL_DELIVERY'
        and x.get('network_used') is False
        and str(x.get('publisher_agent_id')) == '10'
        and x.get('simulated') is True
        for x in receipts
    )
    exposed = []
    for p in ['/./.env','/./marketing_agent_memory.db','/assets/../.env']:
        code, _, _, _ = get(p)
        if code not in {403,404}:
            exposed.append(f'{p}:{code}')
    return [
        ('phase20 safety markers', rc20 == 0 and all(m in out20 for m in markers), f'markers={len(markers)}'),
        ('publisher safety receipts', receipt_safe, f'count={len(receipts)}'),
        ('delivery policy safe', policy.get('mode') == 'MOCK' and policy.get('simulated') is True and policy.get('external_delivery') == 'NO_EXTERNAL_DELIVERY', str(policy)),
        ('no action required', ops.get('action_required') == [], str(ops.get('action_required'))),
        ('static secret block', not exposed, ','.join(exposed)),
    ]

def t8d():
    rows = []
    for args, name in [
        ([sys.executable, 'phase4g_frontend_hardening_test.py'], 'frontend hardening'),
        ([sys.executable, 'phase4g_static_exposure_test.py'], 'static exposure'),
        ([sys.executable, 'phase4e4_ui_wiring_test.py'], 'phase4e4 UI'),
        ([sys.executable, 'phase20_verify.py'], 'phase20'),
        (['git','diff','--check'], 'git diff'),
    ]:
        rc, out = cmd(args)
        rows.append((name, rc == 0, out))

    state = state_load()
    required = [
        '4-H-4','4-H-5','4-H-6','4-H-7',
        '5-A','5-B','5-C','5-D','5-E','5-F',
        '6-A','6-B','6-C','6-D','6-E',
        '7-A','7-B','7-C','7-D','7-E',
    ]
    done = set(state.get('completed', []))
    missing = [x for x in required if x not in done]
    rows.append(('prior acceptance tracks complete', not missing, f'missing={missing}'))

    c, d, _, e = get('/health/ready')
    rows.append(('final runtime ready', c == 200 and isinstance(d, dict) and d.get('status') == 'READY', e or f'code={c}'))

    sup, srv = process_count()
    rows.append(('final single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))
    return rows

def t9a():
    rows = []

    state = state_load()
    required = [
        '4-H-4','4-H-5','4-H-6','4-H-7',
        '5-A','5-B','5-C','5-D','5-E','5-F',
        '6-A','6-B','6-C','6-D','6-E',
        '7-A','7-B','7-C','7-D','7-E',
        '8-A','8-B','8-C','8-D',
    ]
    completed = set(state.get('completed', []))
    missing = [x for x in required if x not in completed]
    rows.append(('tracks 4-8 completed', not missing, f'missing={missing}'))

    c, d, _, e = get('/health/ready')
    rows.append(('runtime ready', c == 200 and isinstance(d, dict) and d.get('status') == 'READY', e or f'code={c}'))

    c2, d2, _, e2 = get('/api/production-health')
    rows.append(('production health API', c2 == 200 and isinstance(d2, dict) and d2.get('ok') is True, e2 or f'code={c2}'))

    sup, srv = process_count()
    rows.append(('single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))

    lifecycle, le = _runtime_lifecycle_snapshot() if '_runtime_lifecycle_snapshot' in globals() else (None, 'helper unavailable')
    scheduler = (lifecycle or {}).get('phase4b_campaign_scheduler_start') or {}
    rows.append(('runtime lifecycle running', isinstance(lifecycle, dict) and lifecycle.get('status') == 'RUNNING', le or str((lifecycle or {}).get('status'))))
    rows.append(('scheduler operational', scheduler.get('ok') is True and scheduler.get('enabled') is True, str(scheduler)))
    return rows

def t9b():
    c, ops, e, c2, sm, e2 = _t5_ops_summary()
    receipts = ops.get('mock_publish_results') or sm.get('mock_publish_results') or []
    approvals = sm.get('approval_history') or ops.get('approvals') or []
    channel_approvals = sm.get('channel_approvals') or []
    schedules = ops.get('schedules') or []
    policy = ops.get('delivery_policy') or {}

    brief = any(
        x.get('approval_type') == 'BRIEF_APPROVAL'
        and x.get('decision') == 'APPROVED'
        and x.get('approver_id') == 'CEO'
        for x in approvals
    )
    final = any(
        x.get('approval_type') == 'FINAL_PUBLISH_APPROVAL'
        and x.get('decision') == 'APPROVED'
        and x.get('approver_id') == 'CEO'
        for x in approvals
    )
    channel_map = {str(x.get('channel')): x.get('decision') for x in channel_approvals}

    receipt_safe = bool(receipts) and all(
        x.get('delivery_status') == 'MOCK_CONFIRMED'
        and x.get('execution_mode') == 'NO_NETWORK'
        and x.get('external_delivery') == 'NO_EXTERNAL_DELIVERY'
        and x.get('network_used') is False
        and str(x.get('publisher_agent_id')) == '10'
        and x.get('simulated') is True
        for x in receipts
    )

    rc20, out20 = _phase20_output() if '_phase20_output' in globals() else cmd([sys.executable, 'phase20_verify.py'])
    markers = [
        'NO_AUTO_GO_LIVE = PASS',
        'NO_AUTO_LIVE_ENABLEMENT = PASS',
        'NO_AUTO_EXTERNAL_PUBLISH = PASS',
        'NO_QA_BYPASS = PASS',
        'NO_CEO_BYPASS = PASS',
        'NO_PUBLISHER_BYPASS = PASS',
        'NO_ROLE_SELF_ELEVATION = PASS',
        'NO_PRIVILEGE_ESCALATION = PASS',
        'NO_SECRET_VALUE_STORAGE = PASS',
        'NO_SECRET_VALUE_LOGGING = PASS',
        'NO_DIRECT_SECRET_ACCESS = PASS',
        'PII_SECRET_SAFETY = PASS',
    ]

    return [
        ('campaign completed', c == 200 and (ops.get('campaign') or {}).get('status') == 'COMPLETED', e or str((ops.get('campaign') or {}).get('status'))),
        ('operation completed', (ops.get('operation') or {}).get('status') == 'COMPLETED', str((ops.get('operation') or {}).get('status'))),
        ('summary completed', c2 == 200 and sm.get('final_status') == 'COMPLETED' and sm.get('campaign_id') == CID, e2 or str(sm.get('final_status'))),
        ('all schedules complete', len(schedules) == 16 and all(x.get('status') == 'MOCK_PUBLISHED' for x in schedules), f'count={len(schedules)}'),
        ('CEO brief approval retained', brief, f'approvals={len(approvals)}'),
        ('CEO final approval retained', final, f'approvals={len(approvals)}'),
        ('channel approvals retained', channel_map.get('FACEBOOK') == 'APPROVED' and channel_map.get('INSTAGRAM') == 'APPROVED', str(channel_map)),
        ('publisher safety receipts', receipt_safe, f'count={len(receipts)}'),
        ('delivery policy mock only', policy.get('mode') == 'MOCK' and policy.get('simulated') is True and policy.get('external_delivery') == 'NO_EXTERNAL_DELIVERY', str(policy)),
        ('phase20 safety boundaries', rc20 == 0 and all(m in out20 for m in markers), f'markers={len(markers)}'),
        ('no action required', ops.get('action_required') == [], str(ops.get('action_required'))),
    ]

def t9c():
    rows = []

    for args, name in [
        ([sys.executable, 'phase4g_frontend_hardening_test.py'], 'frontend hardening'),
        ([sys.executable, 'phase4g_static_exposure_test.py'], 'static exposure'),
        ([sys.executable, 'phase4e4_ui_wiring_test.py'], 'phase4e4 UI'),
        ([sys.executable, 'phase20_verify.py'], 'phase20 final regression'),
        (['git','diff','--check'], 'git diff'),
    ]:
        rc, out = cmd(args)
        rows.append((name, rc == 0, out))

    rc20, out20 = _phase20_output() if '_phase20_output' in globals() else cmd([sys.executable, 'phase20_verify.py'])
    closure_markers = [
        'PRODUCTION_BASELINE_READY = PASS',
        'CONSOLE_OPERATIONAL_READINESS = PASS',
        'BUSINESS_WORKFLOW_ACCEPTANCE = PASS',
        'PUBLISH_DELIVERY_SAFETY_ACCEPTANCE = PASS',
        'BACKUP_RESTORE_ROLLBACK_ASSURANCE = PASS',
        'OPERATIONAL_RUNBOOK_READY = PASS',
        'GO_LIVE_RISK_ACCEPTABLE = PASS',
        'HUMAN_GO_LIVE_AUTHORIZATION_BOUNDARY_READY = PASS',
        'FULL_SYSTEM_REGRESSION = PASS',
        'PHASE20_FINAL_GATE = PASS',
        'PHASE20_COMPLETION_READY = True',
        'PRODUCTION_GO_LIVE_READY = True',
    ]
    rows.append(('MVP production closure markers', rc20 == 0 and all(m in out20 for m in closure_markers), f'markers={len(closure_markers)}'))

    state = state_load()
    required = [
        '4-H-4','4-H-5','4-H-6','4-H-7',
        '5-A','5-B','5-C','5-D','5-E','5-F',
        '6-A','6-B','6-C','6-D','6-E',
        '7-A','7-B','7-C','7-D','7-E',
        '8-A','8-B','8-C','8-D',
        '9-A','9-B',
    ]
    done = set(state.get('completed', []))
    missing = [x for x in required if x not in done]
    rows.append(('all prior acceptance gates complete', not missing, f'missing={missing}'))

    c, d, _, e = get('/health/ready')
    rows.append(('final runtime ready', c == 200 and isinstance(d, dict) and d.get('status') == 'READY', e or f'code={c}'))

    sup, srv = process_count()
    rows.append(('final single production instance', sup == 1 and srv == 1, f'supervisor={sup} server={srv}'))

    exposed = []
    for p in ['/./.env','/./marketing_agent_memory.db','/assets/../.env']:
        code, _, _, _ = get(p)
        if code not in {403,404}:
            exposed.append(f'{p}:{code}')
    rows.append(('final static secret block', not exposed, ','.join(exposed)))
    return rows
FUN={'4-H-4':h4,'4-H-5':h5,'4-H-6':h6,'4-H-7':h7,'5-A':t5a,'5-B':t5b,'5-C':t5c,'5-D':t5d,'5-E':t5e,'5-F':t5f,'6-A':t6a,'6-B':t6b,'6-C':t6c,'6-D':t6d,'6-E':t6e,'7-A':t7a,'7-B':t7b,'7-C':t7c,'7-D':t7d,'7-E':t7e,'8-A':t8a,'8-B':t8b,'8-C':t8c,'8-D':t8d,'9-A':t9a,'9-B':t9b,'9-C':t9c}

def run(track):
    rows=FUN[track](); ok=all(x[1] for x in rows); p=report(track,rows,ok)
    for n,o,d in rows: print(n,'=','PASS' if o else 'FAIL','|',d)
    s=state_load(); s.setdefault('history',[]).append({'track':track,'result':'PASS' if ok else 'FAIL','report':str(p.relative_to(ROOT))})
    if ok and track not in s.setdefault('completed',[]): s['completed'].append(track)
    state_save(s); print(track.replace('-','_')+'_RESULT =','PASS' if ok else 'FAIL'); print('REPORT =',p.relative_to(ROOT)); return 0 if ok else 1

def main():
    a=argparse.ArgumentParser(); a.add_argument('command',nargs='?',default='next'); a.add_argument('--all',action='store_true'); x=a.parse_args()
    if x.command=='status':
        s=state_load(); [print(t,'=','PASS' if t in s['completed'] else 'PENDING') for t in SEED+TRACKS]; print('NEXT =',next_track(s) or 'TRACK_4H_COMPLETE'); return 0
    if x.command in FUN: return run(x.command)
    allrun=x.command in {'4-H','5','6','7','8','9'} or x.all
    while True:
        t=next_track(state_load())
        if not t:
            print('MVP_PRODUCTION_ACCEPTANCE = PASS')
            print('PRODUCTION_GO_LIVE_READY = True')
            print('TRACK_9 = PASS / CLOSED')
            print('MVP_PRODUCTION_VALIDATION = CLOSED')
            return 0
        if x.command=='4-H' and t.startswith(('5-','6-','7-','8-','9-')):
            print('TRACK_4H = PASS / CLOSED')
            return 0
        if x.command=='5' and t.startswith(('6-','7-','8-','9-')):
            print('TRACK_5 = PASS / CLOSED')
            return 0
        if x.command=='6' and t.startswith(('7-','8-','9-')):
            print('TRACK_6 = PASS / CLOSED')
            return 0
        if x.command=='7' and t.startswith(('8-','9-')):
            print('TRACK_7 = PASS / CLOSED')
            return 0
        if x.command=='8' and t.startswith('9-'):
            print('TRACK_8 = PASS / CLOSED')
            return 0
        if x.command=='9' and not t.startswith('9-'):
            print('TRACK_8_REMAINS_INCOMPLETE')
            return 2
        print('NEXT =',t); rc=run(t)
        if rc or not allrun:return rc

if __name__=='__main__': raise SystemExit(main())
