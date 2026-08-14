import subprocess
import sys
import time

from memory_store import memory_store

LOCK = (
    "MULTI_SOURCE_SCHEDULER_LEADER"
)

holder_code = f"""
import time
from memory_store import memory_store

r = memory_store.acquire_runtime_lock(
    '{LOCK}',
    'WORKER_A',
    30
)

print(
    'WORKER_A_LEADER='
    + str(r.get('acquired')),
    flush=True
)

time.sleep(3)

memory_store.release_runtime_lock(
    '{LOCK}',
    'WORKER_A'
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

line = holder.stdout.readline().strip()

time.sleep(
    0.3
)

worker_b = (
    memory_store
    .acquire_runtime_lock(
        LOCK,
        "WORKER_B",
        30,
    )
)

holder.wait(
    timeout=10
)

worker_b_after = (
    memory_store
    .acquire_runtime_lock(
        LOCK,
        "WORKER_B",
        30,
    )
)

memory_store.release_runtime_lock(
    LOCK,
    "WORKER_B"
)

passed = (
    line == "WORKER_A_LEADER=True"
    and
    worker_b.get(
        "acquired"
    ) is False
    and
    worker_b_after.get(
        "acquired"
    ) is True
)

print(
    "CROSS_PROCESS_SINGLE_LEADER_PASS =",
    passed
)
