"""
Cython-accelerated market data processing.
"""
import cython
import math

@cython.cfunc
@cython.returns(cython.double)
def calc_sma(prices: list, period: cython.int) -> cython.double:
    cdef int n = len(prices)
    if n < period or period <= 0:
        return 0.0
    cdef double total = 0.0
    cdef int i
    cdef double p
    for i in range(n - period, n):
        p = prices[i]
        if isinstance(p, (int, float)):
            total += p
    return total / period

@cython.cfunc
@cython.returns(cython.double)
def calc_ema(prices: list, period: cython.int) -> cython.double:
    cdef int n = len(prices)
    if n < period or period <= 0:
        return 0.0
    cdef double multiplier = 2.0 / (period + 1)
    cdef double ema = prices[0] if isinstance(prices[0], (int, float)) else 0.0
    cdef int i
    cdef double p
    for i in range(1, n):
        p = prices[i]
        if isinstance(p, (int, float)):
            ema = (p - ema) * multiplier + ema
    return ema

@cython.cfunc
@cython.returns(cython.double)
def calc_volatility(prices: list, period: cython.int) -> cython.double:
    cdef int n = len(prices)
    if n < period or period <= 0:
        return 0.0
    cdef double mean = calc_sma(prices, period)
    if mean == 0.0:
        return 0.0
    cdef double variance = 0.0
    cdef int i
    cdef double diff
    cdef double p
    cdef int start = n - period
    for i in range(start, n):
        p = prices[i]
        if isinstance(p, (int, float)):
            diff = p - mean
            variance += diff * diff
    variance /= period
    return math.sqrt(variance) / mean

@cython.cfunc
@cython.returns(cython.double)
def calc_spread(bid_price: cython.double, ask_price: cython.double) -> cython.double:
    if ask_price <= 0:
        return 0.0
    return (ask_price - bid_price) / ask_price * 100.0
