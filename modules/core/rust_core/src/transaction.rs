use pyo3::prelude::*;

/// Compute net profit from a trade.
#[pyfunction]
pub fn compute_profit(amount_in: f64, amount_out: f64, gas_cost: f64, fees: f64) -> f64 {
    ((amount_out - amount_in - gas_cost - fees) * 1_000_000.0).round() / 1_000_000.0
}

/// Compute flash loan profit given prices, fees, and costs.
#[pyfunction]
pub fn compute_flash_loan_profit(
    borrow_amount: f64,
    buy_price: f64,
    sell_price: f64,
    buy_fee_bps: u32,
    sell_fee_bps: u32,
    gas_cost: f64,
    aave_fee: f64,
) -> f64 {
    let gross = borrow_amount * (sell_price - buy_price) / buy_price;
    let buy_fee = borrow_amount * buy_fee_bps as f64 / 10000.0;
    let sell_fee = (borrow_amount + gross) * sell_fee_bps as f64 / 10000.0;
    ((gross - buy_fee - sell_fee - gas_cost - aave_fee) * 1_000_000.0).round() / 1_000_000.0
}

/// Compute gas cost in USD.
#[pyfunction]
pub fn compute_gas_usd(gas_used: u64, gas_price_gwei: f64, eth_price: f64) -> f64 {
    ((gas_used as f64 * gas_price_gwei * 1e-9 * eth_price) * 1_000_000.0).round() / 1_000_000.0
}
