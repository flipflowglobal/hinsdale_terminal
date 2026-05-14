"""
Cython-accelerated watchdog kernel health checks and scoring.
"""
import cython
import time

@cython.cfunc
@cython.returns(cython.double)
def compute_health_score(uptime_sec: cython.double, total_failures: cython.int, restart_count: cython.int, max_restarts: cython.int) -> cython.double:
    cdef double score = 1.0
    if total_failures > 0:
        score -= min(0.5, total_failures * 0.01)
    if max_restarts > 0:
        score -= min(0.3, restart_count / max_restarts * 0.3)
    if uptime_sec < 60:
        score -= 0.2 * (1.0 - uptime_sec / 60.0)
    return max(0.0, score)

@cython.cfunc
@cython.returns(cython.double)
def compute_kernel_health(healthy_count: cython.int, total_count: cython.int) -> cython.double:
    if total_count == 0:
        return 0.0
    return healthy_count / total_count

@cython.cfunc
@cython.returns(cython.bint)
def should_restart(failures: cython.int, max_restarts: cython.int, last_restart: cython.double, cooldown: cython.double) -> cython.bint:
    cdef double now = time.time()
    if failures >= max_restarts:
        return False
    if now - last_restart < cooldown:
        return False
    return True
