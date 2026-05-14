"""
Cython-accelerated wallet operations and calculations.
"""
import cython
import math

@cython.cfunc
@cython.returns(cython.double)
def compute_total_value(native_balance: cython.double, native_price: cython.double, tokens: list) -> cython.double:
    cdef double total = native_balance * native_price
    cdef dict t
    for t in tokens:
        if isinstance(t, dict):
            total += t.get("value_usd", 0.0)
    return round(total, 2)

@cython.cfunc
@cython.returns(cython.double)
def compute_token_value(balance: cython.double, price: cython.double, decimals: cython.int) -> cython.double:
    cdef double adj_balance = balance / (10.0 ** decimals)
    return round(adj_balance * price, 2)

@cython.cfunc
@cython.returns(cython.double)
def estimate_gas_cost(gas_units: cython.int, gas_price_gwei: cython.double, eth_price: cython.double) -> cython.double:
    cdef double gas_eth = gas_units * gas_price_gwei * 1e-9
    return round(gas_eth * eth_price, 6)

@cython.cfunc
@cython.returns(cython.double)
def compute_slippage(amount_usd: cython.double, slippage_bps: cython.int) -> cython.double:
    return amount_usd * slippage_bps / 10000.0
