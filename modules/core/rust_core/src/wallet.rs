use pyo3::prelude::*;

/// Compute total wallet value from native balance + tokens.
#[pyfunction]
pub fn compute_total_value(native_balance: f64, native_price: f64, token_values: Vec<f64>) -> f64 {
    let mut total = native_balance * native_price;
    for v in &token_values {
        total += v;
    }
    (total * 100.0).round() / 100.0
}

/// Estimate gas cost in USD.
#[pyfunction]
pub fn estimate_gas_cost(gas_units: u64, gas_price_gwei: f64, eth_price: f64) -> f64 {
    let gas_eth = gas_units as f64 * gas_price_gwei * 1e-9;
    ((gas_eth * eth_price) * 1_000_000.0).round() / 1_000_000.0
}

/// Compute slippage in USD.
#[pyfunction]
pub fn compute_slippage(amount_usd: f64, slippage_bps: u32) -> f64 {
    amount_usd * slippage_bps as f64 / 10000.0
}
