"""Collect all independent validation results before the release gate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from nks_jobs import budget, ordered, record

ROOT = Path('build/validation')
REPORT = ROOT/'summary.json'
DEPENDENCIES = {
    'tests/optical/offline.py': 'test-heights-csv',
    'tests/optical/suite.py': 'test-heights',
    'tests/integration/sign_checks.py': 'tests/optical/offline.py',
}


def save(state):
    with tempfile.NamedTemporaryFile('w', dir=ROOT, delete=False) as f:
        json.dump(state, f, indent=2)
        f.write('\n')
    os.replace(f.name, REPORT)


def start():
    ROOT.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(dir=ROOT, prefix='checks-'))
    save(dict(status='running', logs=str(directory), checks=[]))


def key(command):
    if command[0]=='tests/integration/height_benchmark.py':
        return 'test-heights-csv' if '--csv' in command else 'test-heights'
    return command[0]


def execute(task):
    command, log, nested, dependency = task
    if dependency:
        return dict(command=command, status='blocked', prerequisite=dependency)
    env = os.environ.copy()
    env['JOBS'] = str(budget())
    if nested:
        env['NKS_CHILD'] = '1'
    print('Checking', ' '.join(command), flush=True)
    begin = time.monotonic()
    with log.open('xb') as stream:
        result = subprocess.run([sys.executable, '-B', *command], env=env,
                                stdout=stream, stderr=subprocess.STDOUT)
    elapsed = time.monotonic()-begin
    record(command, elapsed, result.returncode)
    return dict(command=command, status='failed' if result.returncode else 'passed',
                code=result.returncode, seconds=round(elapsed,3), log=str(log))


def collect(state, commands):
    entries = state['checks']
    prior = {key(r['command']):r['status'] for r in entries}
    tasks = []
    for index,command in enumerate(commands,len(entries)+1):
        if not command:
            raise ValueError('Empty validation command')
        dependency = DEPENDENCIES.get(command[0])
        if 'build/validation/previous' in command:
            dependency = 'tests/integration/baseline.py'
        if dependency and prior.get(dependency)=='passed':
            dependency = None
        log = Path(state['logs'])/f'{index:03}-{Path(command[0]).stem}.log'
        tasks.append((command,log,len(commands)>1,dependency))
    for row in ordered(execute,tasks,threads=True):
        entries.append(row)
        save(state)
        print(row['status'].upper(), ' '.join(row['command']),
              row.get('log',row.get('prerequisite')), flush=True)
        if row['status']=='failed':
            with Path(row['log']).open('rb') as f:
                f.seek(max(0,os.fstat(f.fileno()).st_size-1600))
                print(f.read().decode(errors='replace'),flush=True)


def finish(state):
    rows=state['checks']
    failed=[r for r in rows if r['status']!='passed']
    if not rows:
        raise SystemExit('No checks ran')
    state['status']='failed' if failed else 'passed'
    save(state)
    print(f"{len(rows)-len(failed)}/{len(rows)} passed. Report: {REPORT}")
    for r in failed:
        print(r['status'].upper(), ' '.join(r['command']), r.get('log',r.get('prerequisite')))
    if failed:
        raise SystemExit(1)


def main(mode,*args):
    if mode=='start':
        return start()
    state=json.loads(REPORT.read_text())
    if state['status']!='running':
        raise SystemExit('Invalid validation session')
    if mode=='finish':
        return finish(state)
    if mode not in ('run','group'):
        raise ValueError(mode)
    commands=[[]]
    for word in args:
        if mode=='group' and word=='+':
            commands.append([])
        else:
            commands[-1].append(word)
    collect(state,commands)


if __name__=='__main__':
    main(*sys.argv[1:])
