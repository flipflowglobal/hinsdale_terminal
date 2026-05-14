use pyo3::prelude::*;
use std::time::{SystemTime, UNIX_EPOCH};

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_secs_f64()
}

/// Compute a health score for a watchdog agent (0.0 to 1.0).
#[pyfunction]
pub fn compute_health_score(
    uptime_sec: f64,
    total_failures: u32,
    restart_count: u32,
    max_restarts: u32,
) -> f64 {
    let mut score = 1.0;
    if total_failures > 0 {
        score -= (total_failures as f64 * 0.01).min(0.5);
    }
    if max_restarts > 0 {
        score -= (restart_count as f64 / max_restarts as f64 * 0.3).min(0.3);
    }
    if uptime_sec < 60.0 {
        score -= 0.2 * (1.0 - uptime_sec / 60.0);
    }
    score.max(0.0)
}

/// Compute overall kernel health ratio.
#[pyfunction]
pub fn compute_kernel_health(healthy_count: u32, total_count: u32) -> f64 {
    if total_count == 0 {
        return 0.0;
    }
    healthy_count as f64 / total_count as f64
}

/// Determine if a module should be restarted based on failure/cooldown state.
#[pyfunction]
pub fn should_restart(
    failures: u32,
    max_restarts: u32,
    last_restart: f64,
    cooldown: f64,
) -> bool {
    if failures >= max_restarts {
        return false;
    }
    if now_secs() - last_restart < cooldown {
        return false;
    }
    true
}
