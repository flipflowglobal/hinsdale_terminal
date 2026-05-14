pub mod bellman_ford;
pub mod price_feed;
pub mod watchdog;
pub mod wallet;
pub mod transaction;
pub mod shared_mind;

use pyo3::prelude::*;

/// JDL.X Rust Core — Python bindings
#[pymodule]
fn jdlx_rust_core(_py: Python, m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(bellman_ford::find_negative_cycles, m)?)?;
    m.add_function(wrap_pyfunction!(price_feed::compute_portfolio_value, m)?)?;
    m.add_function(wrap_pyfunction!(price_feed::compute_pnl, m)?)?;
    m.add_function(wrap_pyfunction!(price_feed::gwei_to_usd, m)?)?;
    m.add_function(wrap_pyfunction!(watchdog::compute_health_score, m)?)?;
    m.add_function(wrap_pyfunction!(watchdog::compute_kernel_health, m)?)?;
    m.add_function(wrap_pyfunction!(watchdog::should_restart, m)?)?;
    m.add_function(wrap_pyfunction!(wallet::compute_total_value, m)?)?;
    m.add_function(wrap_pyfunction!(wallet::estimate_gas_cost, m)?)?;
    m.add_function(wrap_pyfunction!(wallet::compute_slippage, m)?)?;
    m.add_function(wrap_pyfunction!(transaction::compute_profit, m)?)?;
    m.add_function(wrap_pyfunction!(transaction::compute_flash_loan_profit, m)?)?;
    m.add_function(wrap_pyfunction!(transaction::compute_gas_usd, m)?)?;
    m.add_function(wrap_pyfunction!(shared_mind::weighted_consensus, m)?)?;
    m.add_function(wrap_pyfunction!(shared_mind::confidence_weighted_average, m)?)?;
    m.add_function(wrap_pyfunction!(shared_mind::decay_weight, m)?)?;
    Ok(())
}
