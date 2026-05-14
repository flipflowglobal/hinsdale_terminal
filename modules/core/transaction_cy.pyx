"""
Cython-accelerated transaction math and calculations.
"""
import cython

@cython.cfunc
@cython.returns(cython.double)
def compute_profit(amount_in: cython.double, amount_out: cython.double, gas_cost: cython.double, fees: cython.double) -> cython.double:
    return round(amount_out - amount_in - gas_cost - fees, 6)

@cython.cfunc
@cython.returns(cython.double)
def compute_roi(profit: cython.double, capital: cython.double) -> cython.double:
    if capital <= 0:
        return 0.0
    return round(profit / capital * 100.0, 4)

@cython.cfunc
@cython.returns(cython.double)
def compute_flash_loan_profit(borrow_amount: cython.double, buy_price: cython.double, sell_price: cython.double, buy_fee_bps: cython.int, sell_fee_bps: cython.int, gas_cost: cython.double, aave_fee: cython.double) -> cython.double:
    cdef double gross = borrow_amount * (sell_price - buy_price) / buy_price
    cdef double buy_fee = borrow_amount * buy_fee_bps / 10000.0
    cdef double sell_fee = (borrow_amount + gross) * sell_fee_bps / 10000.0
    return round(gross - buy_fee - sell_fee - gas_cost - aave_fee, 6)

@cython.cfunc
@cython.returns(cython.double)
def compute_gas_usd(gas_used: cython.int, gas_price_gwei: cython.double, eth_price: cython.double) -> cython.double:
    return round(gas_used * gas_price_gwei * 1e-9 * eth_price, 6)

@cython.cfunc
@cython.returns(cython.double)
def compute_min_profit_threshold(capital: cython.double, risk_pct: cython.double, gas_cost: cython.double) -> cython.double:
    return max(capital * risk_pct / 100.0, gas_cost * 1.5)
