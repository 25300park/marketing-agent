import subprocess
import sys
import time

from memory_store import memory_store


LOCK = "PHASE1P3_PROCESS_TEST"

memory_store.release_runtime_lock(
    LOCK,
    "PROCESS_A",
)

memory_store.release_runtime_lock(
    LOCK,
    "PROCESS_B",
)


holder_code = f"""
import time
from memory_store import memory_store

r = memory_store.acquire_runtime_lock(
    '{LOCK}',
    'PROCESS_A',
    30
)

print(
    'PROCESS_A_ACQUIRED='
    + str(r.get('acquired')),
    flush=True
)

time.sleep(3)

memory_store.release_runtime_lock(
    '{LOCK}',
    'PROCESS_A'
)
"""


holder = subprocess.Popen(
    [
        sys.executable,
        "-c",
        holder_code,
    ],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
)

first_line = (
    holder.stdout.readline().strip()
)

time.sleep(
    0.3
)

blocked = (
    memory_store
    .acquire_runtime_lock(
        LOCK,
        "PROCESS_B",
        30,
    )
)

holder.wait(
    timeout=10
)

after = (
    memory_store
    .acquire_runtime_lock(
        LOCK,
        "PROCESS_B",
        30,
    )
)

memory_store.release_runtime_lock(
    LOCK,
    "PROCESS_B",
)

passed = (
    first_line
    == "PROCESS_A_ACQUIRED=True"
    and
    blocked.get("acquired") is False
    and
    after.get("acquired") is True
)

print("PROCESS_A =", first_line)
print("PROCESS_B_WHILE_HELD =", blocked)
print("PROCESS_B_AFTER_RELEASE =", after)

print(
    "CROSS_PROCESS_RUNTIME_LOCK_PASS =",
    passed
)
