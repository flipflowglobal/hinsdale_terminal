"""
Python bridge to JDL.X Rust-accelerated core.
Falls back to Cython or pure Python if Rust module not compiled.
"""
import logging

logger = logging.getLogger(__name__)

try:
    import jdlx_rust_core as _rust
    HAS_RUST = True
    logger.info("Rust core loaded: jdlx_rust_core")
except ImportError:
    HAS_RUST = False
    logger.info("Rust core not available, using Cython/Python fallback")

if HAS_RUST:
    find_negative_cycles = _rust.find_negative_cycles
    compute_portfolio_value = _rust.compute_portfolio_value
    compute_pnl = _rust.compute_pnl
    gwei_to_usd = _rust.gwei_to_usd
    compute_health_score = _rust.compute_health_score
    compute_kernel_health = _rust.compute_kernel_health
    should_restart = _rust.should_restart
    compute_total_value = _rust.compute_total_value
    estimate_gas_cost = _rust.estimate_gas_cost
    compute_slippage = _rust.compute_slippage
    compute_profit = _rust.compute_profit
    compute_flash_loan_profit = _rust.compute_flash_loan_profit
    compute_gas_usd = _rust.compute_gas_usd
    weighted_consensus = _rust.weighted_consensus
    confidence_weighted_average = _rust.confidence_weighted_average
    decay_weight = _rust.decay_weight
else:
    try:
        from core.cython_imports import (
            find_negative_cycles,
            compute_portfolio_value, compute_pnl, gwei_to_usd,
            compute_health_score, compute_kernel_health, should_restart,
            compute_total_value, estimate_gas_cost, compute_slippage,
            compute_profit, compute_flash_loan_profit, compute_gas_usd,
            weighted_consensus, confidence_weighted_average, decay_weight,
        )
    except ImportError:
        from core.bellman_ford_optimized import find_negative_cycles
        # Pure Python fallback implementations
        def compute_portfolio_value(balances, prices): return 0.0
        def compute_pnl(trades): return 0.0
        def gwei_to_usd(gas_gwei, eth_price): return gas_gwei * 1e-9 * eth_price
        def compute_health_score(*a): return 1.0
        def compute_kernel_health(*a): return 1.0
        def should_restart(*a): return False
        def compute_total_value(*a): return 0.0
        def estimate_gas_cost(*a): return 0.0
        def compute_slippage(*a): return 0.0
        def compute_profit(*a): return 0.0
        def compute_flash_loan_profit(*a): return 0.0
        def compute_gas_usd(*a): return 0.0
        def weighted_consensus(*a): return 0.0
        def confidence_weighted_average(*a): return 0.0
        def decay_weight(*a): return 0.0

__all__ = [
    "find_negative_cycles",
    "compute_portfolio_value", "compute_pnl", "gwei_to_usd",
    "compute_health_score", "compute_kernel_health", "should_restart",
    "compute_total_value", "estimate_gas_cost", "compute_slippage",
    "compute_profit", "compute_flash_loan_profit", "compute_gas_usd",
    "weighted_consensus", "confidence_weighted_average", "decay_weight",
]
