use pyo3::prelude::*;
use std::collections::HashMap;

/// Compute total portfolio value from chain balances.
#[pyfunction]
pub fn compute_portfolio_value(balances: HashMap<String, HashMap<String, f64>>) -> f64 {
    let mut total = 0.0;
    for (_chain, bal) in &balances {
        if let Some(&usd) = bal.get("total_usd") {
            total += usd;
        }
    }
    (total * 100.0).round() / 100.0
}

/// Compute PnL from a list of trade dictionaries.
#[pyfunction]
pub fn compute_pnl(trades: Vec<HashMap<String, f64>>) -> f64 {
    let mut pnl = 0.0;
    for t in &trades {
        pnl += t.get("profit").copied().unwrap_or(0.0);
        pnl += t.get("net_profit").copied().unwrap_or(0.0);
    }
    (pnl * 100.0).round() / 100.0
}

/// Convert gas price in gwei to USD cost.
#[pyfunction]
pub fn gwei_to_usd(gas_gwei: f64, eth_price: f64) -> f64 {
    gas_gwei * 1e-9 * eth_price
}
