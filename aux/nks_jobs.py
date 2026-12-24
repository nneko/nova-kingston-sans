"""One worker budget for a make invocation, including child processes."""
import concurrent.futures as cf
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def budget():
    if os.getenv("NKS_CHILD") == "1":
        return 1
    raw = os.getenv("JOBS", "")
    if raw:
        if not raw.isdecimal() or int(raw) < 1:
            raise ValueError("JOBS must be a positive integer")
        return int(raw)
    try:
        memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, AttributeError):
        memory = 8 << 30
        if sys.platform == 'darwin':
            try:
                memory = int(subprocess.check_output(['sysctl','-n','hw.memsize']))
            except (OSError, ValueError, subprocess.CalledProcessError):
                pass
    return max(1, min(8, (os.cpu_count() or 2) - 1, memory // (2 << 30)))


def ordered(fn, items, threads=False):
    items = list(items)
    size = min(budget(), len(items))
    if size <= 1:
        yield from map(fn, items)
        return
    executor = cf.ThreadPoolExecutor if threads else cf.ProcessPoolExecutor
    with executor(max_workers=size) as pool:
        yield from pool.map(fn, items)


def record(args, elapsed, status):
    if os.getenv('PROFILE') != '1':
        return
    path = Path('build/profile/timings.jsonl')
    path.parent.mkdir(parents=True, exist_ok=True)
    row = dict(command=args, seconds=round(elapsed, 4), status=status,
               jobs=budget(), pid=os.getpid(), finished=time.time())
    with path.open('ab', buffering=0) as stream:
        stream.write((json.dumps(row)+'\n').encode())
    print(f"[{elapsed:.2f}s] {' '.join(args)}", flush=True)


def execute(task):
    args, nested = task
    env = os.environ.copy()
    if nested:
        env['NKS_CHILD'] = '1'
    else:
        env['JOBS'] = str(budget())
    start = time.monotonic()
    print(' '.join(args), flush=True)
    result = subprocess.run([sys.executable, '-B', *args], env=env)
    record(args, time.monotonic()-start, result.returncode)
    return result.returncode


def batch(commands):
    if not commands:
        raise ValueError('Empty command list')
    codes = list(ordered(execute, [(cmd, len(commands)>1) for cmd in commands], threads=True))
    if any(codes):
        raise SystemExit(next(c for c in codes if c))


if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    if mode == 'styles':
        batch([['aux/incremental.py',args[0],style] for style in args[1:]])
    elif mode == 'group':
        commands = [[]]
        for arg in args:
            if arg == '+':
                commands.append([])
            else:
                commands[-1].append(arg)
        if not all(commands):
            raise ValueError('Missing test command')
        batch(commands)
    elif mode == 'run':
        batch([args])
    else:
        raise SystemExit('Unknown job mode')
