"""
Cython-accelerated price feed calculations.
"""
import cython
import math
import time

_price_cache = {}
_price_cache_time = {}

@cython.cfunc
def compute_portfolio_value(balances: dict, prices: dict) -> cython.double:
    cdef double total = 0.0
    for chain, bal in balances.items():
        if isinstance(bal, dict) and "total_usd" in bal:
            total += bal["total_usd"]
    return total

@cython.cfunc
def compute_pnl(trades: list) -> cython.double:
    cdef double pnl = 0.0
    cdef double profit
    for t in trades:
        if isinstance(t, dict):
            profit = t.get("profit", 0) or t.get("net_profit", 0)
            pnl += profit
    return pnl

@cython.cfunc
def gwei_to_usd(gas_gwei: cython.double, eth_price: cython.double) -> cython.double:
    return gas_gwei * 1e-9 * eth_price
