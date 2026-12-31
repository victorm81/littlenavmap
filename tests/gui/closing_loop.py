#!/usr/bin/env python3
"""Temporary: starts and closes the program many times and keeps the backtrace of each crash.

closing_loop.py <path to littlenavmap_guitest> <path to atools sources> <output folder> <minutes> <gdb>
"""
import itertools
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import run_guitest

SCENARIOS = ("scenery", "language_fr", "scenery", "language_de", "olddatabase")
MAX_CRASHES = 4
WINDOWS = os.name == "nt"
real_run = subprocess.run


def run_debug(command, **options):
    """Windows only: run in the debugger with the normal heap"""
    options["env"]["_NO_DEBUG_HEAP"] = "1"
    return real_run([GDB, "-q", "-batch", "-ex", "set pagination off", "-ex", "run", "-ex", "info registers", "-ex", "x/8i $pc",
                     "-ex", "bt 60", "-ex", "thread apply all bt 25", "--args", *command], **options)


def core_backtrace(core: Path, program: Path, out: Path):
    commands = ["set pagination off", "info registers", "x/12i $pc-24", "bt 60", "info sharedlibrary", "thread apply all bt 30"]
    with open(out, "wb") as stream:
        real_run([GDB, "-q", "-batch", *itertools.chain(*(("-ex", c) for c in commands)), str(program), str(core)],
                 stdout=stream, stderr=subprocess.STDOUT, timeout=300)


def worker(number: int):
    global runs
    while time.time() < end and len(crashes) < MAX_CRASHES:
        with lock:
            runs += 1
            run = runs
        scenario = SCENARIOS[run % len(SCENARIOS)]
        folder = out / f"run{run}"
        started = time.time()
        ok, report = run_guitest.run(scenario, program, atools, folder)
        console = folder / scenario / "console.txt"
        text = console.read_text(encoding="utf-8", errors="replace")
        crashed = "GUITEST finished" not in text or "received signal SIG" in text or "Received signal" in text
        with lock:
            print(f"{run} {scenario} {time.time() - started:.0f} s {'CRASH' if crashed else 'ok' if ok or WINDOWS else 'test failed'}", flush=True)
            if crashed:
                crashes.append(run)
                print(report, flush=True)
                shutil.copy(console, out / f"crash{run}_{scenario}.txt")
                if not WINDOWS:
                    for i, core in enumerate(sorted(CORES.glob("core.littlenavmap*"))):
                        trace = out / f"crash{run}_{scenario}_core{i}.txt"
                        core_backtrace(core, program, trace)
                        core.unlink()
                        print(trace.read_text(errors="replace")[:15000], flush=True)
                else:
                    i = text.rfind("received signal SIG")
                    print(text[max(i - 300, 0):i + 12000] if i >= 0 else text[-2000:], flush=True)
        shutil.rmtree(folder, ignore_errors=True)


program, atools, out = (Path(arg).resolve() for arg in sys.argv[1:4])
end = time.time() + float(sys.argv[4]) * 60
GDB = sys.argv[5]
CORES = Path("/tmp/cores")
os.environ["QTEST_DISABLE_STACK_DUMP"] = "1"
if WINDOWS:
    run_guitest.subprocess.run = run_debug
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for file in (program.parent / "translations").glob("littlenavmap_*.qm"):
    if "guitest" not in file.name:
        shutil.copy(file, file.with_name(f"{program.stem}_{file.stem.partition('_')[2]}.qm"))
out.mkdir(parents=True, exist_ok=True)
lock, crashes, runs = threading.Lock(), [], 0
threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
print(f"RUNS {runs} CRASHES {len(crashes)}")
