"""
Cython-accelerated shared mind aggregation and consensus.
"""
import cython
import math

@cython.cfunc
@cython.returns(cython.double)
def weighted_consensus(values: list, weights: list) -> cython.double:
    cdef int n = len(values)
    if n == 0 or len(weights) != n:
        return 0.0
    cdef double total_w = 0.0
    cdef double weighted_sum = 0.0
    cdef int i
    cdef double v, w
    for i in range(n):
        v = values[i] if isinstance(values[i], (int, float)) else 0.0
        w = weights[i] if isinstance(weights[i], (int, float)) else 0.0
        weighted_sum += v * w
        total_w += w
    if total_w <= 0:
        return 0.0
    return weighted_sum / total_w

@cython.cfunc
@cython.returns(cython.double)
def confidence_weighted_average(old_val: cython.double, new_val: cython.double, old_conf: cython.double, confidence: cython.double) -> cython.double:
    cdef double total_conf = old_conf + confidence
    if total_conf <= 0:
        return new_val
    cdef double alpha = confidence / total_conf
    return old_val * (1.0 - alpha) + new_val * alpha

@cython.cfunc
@cython.returns(cython.double)
def decay_weight(initial_weight: cython.double, age_seconds: cython.double, half_life: cython.double) -> cython.double:
    if half_life <= 0:
        return initial_weight
    return initial_weight * math.exp(-math.log(2) * age_seconds / half_life)

@cython.cfunc
@cython.returns(cython.double)
def compute_pair_confidence(trades: cython.int, success_rate: cython.double, recency_hours: cython.double) -> cython.double:
    cdef double base = min(1.0, trades / 100.0)
    cdef double quality = success_rate
    cdef double recency = max(0.0, 1.0 - recency_hours / 72.0)
    return round(base * 0.3 + quality * 0.5 + recency * 0.2, 4)

@cython.cfunc
@cython.returns(cython.double)
def normalize_score(score: cython.double, min_val: cython.double, max_val: cython.double) -> cython.double:
    if max_val <= min_val:
        return 0.5
    return (score - min_val) / (max_val - min_val)
