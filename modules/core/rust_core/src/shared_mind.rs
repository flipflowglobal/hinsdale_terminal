use pyo3::prelude::*;

/// Weighted consensus calculation.
#[pyfunction]
pub fn weighted_consensus(values: Vec<f64>, weights: Vec<f64>) -> f64 {
    if values.is_empty() || weights.len() != values.len() {
        return 0.0;
    }
    let total_w: f64 = weights.iter().map(|w| w.abs()).sum();
    if total_w <= 0.0 {
        return 0.0;
    }
    let weighted_sum: f64 = values.iter().zip(weights.iter()).map(|(v, w)| v * w).sum();
    weighted_sum / total_w
}

/// Confidence-weighted moving average.
#[pyfunction]
pub fn confidence_weighted_average(
    old_val: f64,
    new_val: f64,
    old_conf: f64,
    confidence: f64,
) -> f64 {
    let total_conf = old_conf + confidence;
    if total_conf <= 0.0 {
        return new_val;
    }
    let alpha = confidence / total_conf;
    old_val * (1.0 - alpha) + new_val * alpha
}

/// Exponential decay weight based on age and half-life.
#[pyfunction]
pub fn decay_weight(initial_weight: f64, age_seconds: f64, half_life: f64) -> f64 {
    if half_life <= 0.0 {
        return initial_weight;
    }
    initial_weight * (-std::f64::consts::LN_2 * age_seconds / half_life).exp()
}
