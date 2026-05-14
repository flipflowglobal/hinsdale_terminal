"""
Central import hub for all Cython-accelerated modules.
Falls back to pure Python implementations if Cython modules not compiled.
"""
import logging

logger = logging.getLogger(__name__)

# Bellman-Ford
try:
    from core.bellman_ford_cy import find_negative_cycles
    logger.info("Cython bellman_ford_cy loaded")
except ImportError:
    try:
        from nexus_arb.algorithms.bellman_ford import find_negative_cycles
        logger.info("Pure Python bellman_ford loaded (nexus_arb)")
    except ImportError:
        from core.bellman_ford_optimized import find_negative_cycles
        logger.info("Pure Python bellman_ford loaded (optimized bridge)")

# Price feed
try:
    from core.price_feed_cy import compute_portfolio_value, compute_pnl, gwei_to_usd
    logger.info("Cython price_feed_cy loaded")
except ImportError:
    def compute_portfolio_value(balances, prices):
        total = 0.0
        for chain, bal in balances.items():
            if isinstance(bal, dict) and "total_usd" in bal:
                total += bal["total_usd"]
        return total
    def compute_pnl(trades):
        pnl = 0.0
        for t in trades:
            if isinstance(t, dict):
                pnl += t.get("profit", 0) or t.get("net_profit", 0)
        return pnl
    def gwei_to_usd(gas_gwei, eth_price):
        return gas_gwei * 1e-9 * eth_price
    logger.info("Pure Python price_feed fallback loaded")

# Watchdog kernel
try:
    from core.watchdog_kernel_cy import compute_health_score, compute_kernel_health, should_restart
    logger.info("Cython watchdog_kernel_cy loaded")
except ImportError:
    def compute_health_score(uptime_sec, total_failures, restart_count, max_restarts):
        score = 1.0
        if total_failures > 0:
            score -= min(0.5, total_failures * 0.01)
        if max_restarts > 0:
            score -= min(0.3, restart_count / max_restarts * 0.3)
        if uptime_sec < 60:
            score -= 0.2 * (1.0 - uptime_sec / 60.0)
        return max(0.0, score)
    def compute_kernel_health(healthy_count, total_count):
        return healthy_count / total_count if total_count else 0.0
    import time
    def should_restart(failures, max_restarts, last_restart, cooldown):
        if failures >= max_restarts:
            return False
        if time.time() - last_restart < cooldown:
            return False
        return True
    logger.info("Pure Python watchdog_kernel fallback loaded")

# Wallet ops
try:
    from core.wallet_ops_cy import compute_total_value, compute_token_value, estimate_gas_cost, compute_slippage
    logger.info("Cython wallet_ops_cy loaded")
except ImportError:
    def compute_total_value(native_balance, native_price, tokens):
        total = native_balance * native_price
        for t in tokens:
            if isinstance(t, dict):
                total += t.get("value_usd", 0.0)
        return round(total, 2)
    def compute_token_value(balance, price, decimals):
        return round(balance / (10 ** decimals) * price, 2)
    def estimate_gas_cost(gas_units, gas_price_gwei, eth_price):
        return round(gas_units * gas_price_gwei * 1e-9 * eth_price, 6)
    def compute_slippage(amount_usd, slippage_bps):
        return amount_usd * slippage_bps / 10000.0
    logger.info("Pure Python wallet_ops fallback loaded")

# Market data
try:
    from core.market_data_cy import calc_sma, calc_ema, calc_volatility, calc_spread
    logger.info("Cython market_data_cy loaded")
except ImportError:
    def calc_sma(prices, period):
        n = len(prices)
        if n < period or period <= 0: return 0.0
        return sum(prices[n-period:]) / period
    def calc_ema(prices, period):
        n = len(prices)
        if n < period or period <= 0: return 0.0
        multiplier = 2.0 / (period + 1)
        ema = prices[0]
        for p in prices[1:]:
            ema = (p - ema) * multiplier + ema
        return ema
    import math
    def calc_volatility(prices, period):
        n = len(prices)
        if n < period or period <= 0: return 0.0
        mean = sum(prices[n-period:]) / period
        if mean == 0.0: return 0.0
        variance = sum((p - mean) ** 2 for p in prices[n-period:]) / period
        return math.sqrt(variance) / mean
    def calc_spread(bid_price, ask_price):
        if ask_price <= 0: return 0.0
        return (ask_price - bid_price) / ask_price * 100.0
    logger.info("Pure Python market_data fallback loaded")

# Transaction math
try:
    from core.transaction_cy import compute_profit, compute_roi, compute_flash_loan_profit, compute_gas_usd, compute_min_profit_threshold
    logger.info("Cython transaction_cy loaded")
except ImportError:
    def compute_profit(amount_in, amount_out, gas_cost, fees):
        return round(amount_out - amount_in - gas_cost - fees, 6)
    def compute_roi(profit, capital):
        if capital <= 0: return 0.0
        return round(profit / capital * 100.0, 4)
    def compute_flash_loan_profit(borrow_amount, buy_price, sell_price, buy_fee_bps, sell_fee_bps, gas_cost, aave_fee):
        gross = borrow_amount * (sell_price - buy_price) / buy_price
        buy_fee = borrow_amount * buy_fee_bps / 10000.0
        sell_fee = (borrow_amount + gross) * sell_fee_bps / 10000.0
        return round(gross - buy_fee - sell_fee - gas_cost - aave_fee, 6)
    def compute_gas_usd(gas_used, gas_price_gwei, eth_price):
        return round(gas_used * gas_price_gwei * 1e-9 * eth_price, 6)
    def compute_min_profit_threshold(capital, risk_pct, gas_cost):
        return max(capital * risk_pct / 100.0, gas_cost * 1.5)
    logger.info("Pure Python transaction fallback loaded")

# Shared mind
try:
    from core.shared_mind_cy import weighted_consensus, confidence_weighted_average, decay_weight, compute_pair_confidence, normalize_score
    logger.info("Cython shared_mind_cy loaded")
except ImportError:
    def weighted_consensus(values, weights):
        if not values or len(weights) != len(values): return 0.0
        total_w = sum(abs(w) for w in weights)
        if total_w <= 0: return 0.0
        return sum(v * w for v, w in zip(values, weights)) / total_w
    def confidence_weighted_average(old_val, new_val, old_conf, confidence):
        total_conf = old_conf + confidence
        if total_conf <= 0: return new_val
        alpha = confidence / total_conf
        return old_val * (1.0 - alpha) + new_val * alpha
    import math
    def decay_weight(initial_weight, age_seconds, half_life):
        if half_life <= 0: return initial_weight
        return initial_weight * math.exp(-math.log(2) * age_seconds / half_life)
    def compute_pair_confidence(trades, success_rate, recency_hours):
        base = min(1.0, trades / 100.0)
        recency = max(0.0, 1.0 - recency_hours / 72.0)
        return round(base * 0.3 + success_rate * 0.5 + recency * 0.2, 4)
    def normalize_score(score, min_val, max_val):
        if max_val <= min_val: return 0.5
        return (score - min_val) / (max_val - min_val)
    logger.info("Pure Python shared_mind fallback loaded")

__all__ = [
    "find_negative_cycles",
    "compute_portfolio_value", "compute_pnl", "gwei_to_usd",
    "compute_health_score", "compute_kernel_health", "should_restart",
    "compute_total_value", "compute_token_value", "estimate_gas_cost", "compute_slippage",
    "calc_sma", "calc_ema", "calc_volatility", "calc_spread",
    "compute_profit", "compute_roi", "compute_flash_loan_profit", "compute_gas_usd", "compute_min_profit_threshold",
    "weighted_consensus", "confidence_weighted_average", "decay_weight", "compute_pair_confidence", "normalize_score",
]
