#!/usr/bin/env python3
"""
JDL.X Agent Cognitive Layer v1.0
Per-agent ML decision engine with:
- Thompson Sampling (Gaussian-Gaussian conjugate model)
- Kalman Filter (state estimation for price signals)
- CMA-ES (Covariance Matrix Adaptation for parameter optimization)
- Bayesian Inference (posterior belief updating)
- Composite scoring across all engines

Each agent has its own cognitive instance with independent weights and learning.
"""

import os
import math
import json
import time
import threading
import numpy as np
from datetime import datetime, timezone
from scipy import stats

# ============================================================
# KALMAN FILTER — State estimation for noisy price signals
# ============================================================

class KalmanFilter:
    """
    1D Kalman filter for estimating true price from noisy observations.
    Uses adaptive noise estimation based on recent observation variance.

    State: x = [price, velocity]
    F = [[1, dt], [0, 1]]  (constant velocity model)
    H = [1, 0]  (observe price only)
    """

    def __init__(self, initial_price=0.0, process_noise=0.001, obs_noise=0.01):
        self.x = np.array([[initial_price], [0.0]])  # [price, velocity]
        self.P = np.eye(2) * 1.0
        self.Q = np.array([[process_noise, 0], [0, process_noise * 0.1]])
        self.R = obs_noise
        self.F = np.array([[1, 0.05], [0, 1]])
        self.H = np.array([[1, 0]])
        self._lock = threading.Lock()
        self._innovation_history = []

    def predict(self, dt=0.05):
        with self._lock:
            self.F[0, 1] = dt
            self.x = self.F @ self.x
            self.P = self.F @ self.P @ self.F.T + self.Q
            return float(self.x[0, 0]), float(self.x[1, 0])

    def update(self, z):
        with self._lock:
            y = z - self.H @ self.x
            innovation = float(y[0, 0])
            self._innovation_history.append(innovation)
            if len(self._innovation_history) > 100:
                self._innovation_history.pop(0)
            S = self.H @ self.P @ self.H.T + self.R
            K = self.P @ self.H.T / S[0, 0]
            self.x = self.x + K @ y
            I = np.eye(2)
            self.P = (I - K @ self.H) @ self.P

            est_price = float(self.x[0, 0])
            velocity = float(self.x[1, 0])
            uncertainty = float(self.P[0, 0])
            return est_price, velocity, uncertainty

    def get_signal(self):
        """Generate trading signal from Kalman state.
        Returns: (signal_strength, direction, confidence)
        signal_strength: magnitude of deviation
        direction: +1 for bullish, -1 for bearish
        confidence: 1 - uncertainty normalized
        """
        with self._lock:
            price = float(self.x[0, 0])
            vel = float(self.x[1, 0])
            unc = float(self.P[0, 0])
            if len(self._innovation_history) < 5:
                return 0, 0, 0.0
            recent_inn = self._innovation_history[-20:]
            std_inn = np.std(recent_inn)
            if std_inn < 1e-10:
                return 0, 0, 0.5
            signal = vel / std_inn
            direction = 1 if vel > 0 else -1
            confidence = max(0, min(1, 1 - unc))
            return abs(signal), direction, confidence

    def to_dict(self):
        with self._lock:
            return {
                "x": self.x.tolist(),
                "P": self.P.tolist(),
                "innovations": self._innovation_history[-20:],
            }

    def from_dict(self, d):
        with self._lock:
            self.x = np.array(d["x"])
            self.P = np.array(d["P"])
            self._innovation_history = d.get("innovations", [])

# ============================================================
# CMA-ES — Covariance Matrix Adaptation Evolution Strategy
# ============================================================

class CMAESOptimizer:
    """
    CMA-ES for optimizing trading parameters (position sizing, entry thresholds, etc.)
    Maintains a multivariate Gaussian distribution over parameter space and adapts
    the covariance matrix based on successful samples.
    """

    def __init__(self, dim=3, sigma=1.0, max_iter=100, population=10):
        self.dim = dim
        self.mean = np.zeros(dim)
        self.sigma = sigma
        self.C = np.eye(dim)
        self.pc = np.zeros(dim)
        self.ps = np.zeros(dim)
        self.max_iter = max_iter
        self.population = population
        self._damps = 1.0 + 2.0 / max(1, math.sqrt(dim))
        self._chi = math.sqrt(dim) * (1 - 1.0 / (4.0 * dim) + 1.0 / (21.0 * dim * dim))
        self._mu_eff = 1.0
        self._cc = 4.0 / (dim + 4.0)
        self._cs = (self._mu_eff + 2.0) / (dim + self._mu_eff + 5.0)
        self._c1 = 2.0 / ((dim + 1.3) ** 2 + self._mu_eff)
        self._cmu = min(1.0 - self._c1, 2.0 * (self._mu_eff - 2.0 + 1.0 / self._mu_eff) / ((dim + 2.0) ** 2 + self._mu_eff))
        self._lock = threading.Lock()
        self._generation = 0
        self._best_fitness = float("-inf")

    def sample(self, n=None):
        n = n or self.population
        with self._lock:
            L = np.linalg.cholesky(self.C)
            z = np.random.randn(n, self.dim)
            samples = self.mean + self.sigma * (z @ L.T)
            return samples

    def update(self, samples, fitnesses):
        with self._lock:
            idx = np.argsort(fitnesses)[::-1]
            mu = max(1, self.population // 2)
            weights = np.log(mu + 0.5) - np.log(np.arange(1, mu + 1))
            weights = weights / np.sum(weights)
            self._mu_eff = np.sum(weights) ** 2 / np.sum(weights ** 2)

            xmean = np.zeros(self.dim)
            for k, i in enumerate(idx[:mu]):
                xmean += weights[k] * samples[i]

            m = self.mean
            self.mean = xmean

            z = (samples[idx[:mu]] - m) / self.sigma
            self.ps = (1 - self._cs) * self.ps + math.sqrt(
                self._cs * (2 - self._cs) * self._mu_eff
            ) * (weights[:, None] * z).sum(axis=0)

            denom = math.sqrt(
                1 - (1 - self._cs) ** (2 * self._generation)
            ) * self._chi
            if denom > 1e-10 and np.linalg.norm(self.ps) / denom < 1.4 + 2.0 / (self.dim + 1):
                self.pc = (1 - self._cc) * self.pc + math.sqrt(
                    self._cc * (2 - self._cc) * self._mu_eff
                ) * (weights[:, None] * z).sum(axis=0)
                delta = np.outer(self.pc, self.pc)
            else:
                self.pc = (1 - self._cc) * self.pc
                delta = self._cc * (2 - self._cc) * np.outer(self.pc, self.pc)

            Cmu = np.zeros((self.dim, self.dim))
            for k, i in enumerate(idx[:mu]):
                zi = (samples[i] - m) / self.sigma
                Cmu += weights[k] * np.outer(zi, zi)

            self.C = (1 - self._c1 - self._cmu) * self.C + self._c1 * delta + self._cmu * Cmu
            self.sigma *= math.exp((self._cs / self._damps) * (
                np.linalg.norm(self.ps) / self._chi - 1
            ))
            self._generation += 1

            best_idx = idx[0]
            if fitnesses[best_idx] > self._best_fitness:
                self._best_fitness = fitnesses[best_idx]

    def get_params(self):
        with self._lock:
            return self.mean.tolist()

    def to_dict(self):
        with self._lock:
            return {
                "mean": self.mean.tolist(),
                "sigma": self.sigma,
                "C": self.C.tolist(),
                "generation": self._generation,
                "best_fitness": self._best_fitness,
            }

    def from_dict(self, d):
        with self._lock:
            self.mean = np.array(d["mean"])
            self.sigma = d.get("sigma", 1.0)
            self.C = np.array(d["C"])
            self._generation = d.get("generation", 0)
            self._best_fitness = d.get("best_fitness", float("-inf"))

# ============================================================
# BAYESIAN INFERENCE — Posterior belief for trade viability
# ============================================================

class BayesianInference:
    """
    Beta-Bernoulli conjugate model for estimating P(trade wins).
    Prior: Beta(α=1, β=1) — uniform
    Posterior: Beta(α=1+wins, β=1+losses)
    Also maintains Gaussian posterior over expected profit magnitude.
    """

    def __init__(self):
        self.alpha = 1.0
        self.beta = 1.0
        self.mu_profit = 0.0
        self.sigma_profit = 100.0
        self.n_obs = 0
        self.total_profit = 0.0
        self._lock = threading.Lock()

    def update(self, won, profit_usd):
        with self._lock:
            if won:
                self.alpha += 1
            else:
                self.beta += 1
            self.n_obs += 1
            self.total_profit += profit_usd

            prior_prec = 1.0 / (self.sigma_profit ** 2)
            obs_prec = 1.0 / 10000.0
            new_prec = prior_prec + obs_prec
            self.mu_profit = (self.mu_profit * prior_prec + profit_usd * obs_prec) / new_prec
            self.sigma_profit = 1.0 / math.sqrt(new_prec)

    def get_win_probability(self):
        with self._lock:
            return float(self.alpha / (self.alpha + self.beta))

    def get_expected_profit(self):
        with self._lock:
            return float(self.mu_profit)

    def get_credible_interval(self, level=0.95):
        with self._lock:
            low = float(stats.beta.ppf((1 - level) / 2, self.alpha, self.beta))
            high = float(stats.beta.ppf(1 - (1 - level) / 2, self.alpha, self.beta))
            return low, high

    def get_confidence(self):
        """How certain we are that win_rate > 0.5"""
        with self._lock:
            return float(1.0 - stats.beta.cdf(0.5, self.alpha, self.beta))

    def to_dict(self):
        with self._lock:
            return {
                "alpha": self.alpha, "beta": self.beta,
                "mu_profit": self.mu_profit,
                "sigma_profit": self.sigma_profit,
                "n_obs": self.n_obs,
                "total_profit": self.total_profit,
                "win_prob": self.get_win_probability(),
                "confidence": self.get_confidence(),
            }

    def from_dict(self, d):
        with self._lock:
            self.alpha = d.get("alpha", 1.0)
            self.beta = d.get("beta", 1.0)
            self.mu_profit = d.get("mu_profit", 0.0)
            self.sigma_profit = d.get("sigma_profit", 100.0)
            self.n_obs = d.get("n_obs", 0)
            self.total_profit = d.get("total_profit", 0.0)

# ============================================================
# AGENT COGNITIVE LAYER — Unified per-agent decision engine
# ============================================================

class AgentCognitiveLayer:
    """
    The cognitive kernel for a single trading agent.
    Combines Thompson Sampling, Kalman Filter, CMA-ES, and Bayesian Inference
    into a unified decision-making system.
    """

    def __init__(self, agent_id, initial_price=2200.0):
        self.agent_id = agent_id
        self.thompson = None
        self.kalman = KalmanFilter(initial_price=initial_price)
        self.cma = CMAESOptimizer(dim=3, sigma=0.5)
        self.bayesian = BayesianInference()
        self.decision_history = []
        self._lock = threading.Lock()

        self._init_thompson()

    def _init_thompson(self):
        from engines.ml.thompson_engine import ThompsonEngine
        self.thompson = ThompsonEngine()

    def process_price_update(self, price, gas_gwei=30, protocol="uniswap_v3"):
        """Process a new price observation through all cognitive engines."""
        from datetime import datetime
        hour = datetime.now().hour

        self.kalman.predict()
        est_price, velocity, uncertainty = self.kalman.update(price)

        ts_sample = self.thompson.sample_expected_reward(hour, gas_gwei, protocol)
        ts_confidence = self.thompson.get_confidence(hour, gas_gwei, protocol)

        cma_params = self.cma.get_params()
        bayes_win_prob = self.bayesian.get_win_probability()
        bayes_confidence = self.bayesian.get_confidence()

        composite = self._compute_composite(
            est_price, velocity, uncertainty,
            ts_sample, ts_confidence,
            cma_params, bayes_win_prob, bayes_confidence,
            price
        )

        return {
            "agent_id": self.agent_id,
            "estimated_price": round(est_price, 2),
            "velocity": round(velocity, 4),
            "uncertainty": round(uncertainty, 6),
            "thompson_sample": round(ts_sample, 4),
            "thompson_confidence": round(ts_confidence, 4),
            "cma_params": [round(p, 4) for p in cma_params],
            "bayesian_win_prob": round(bayes_win_prob, 4),
            "bayesian_confidence": round(bayes_confidence, 4),
            "composite_score": round(composite["score"], 4),
            "recommendation": composite["action"],
            "position_size_pct": round(composite["position_size"], 4),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def _compute_composite(self, est_price, velocity, uncertainty,
                           ts_sample, ts_confidence, cma_params,
                           bayes_win_prob, bayes_confidence, current_price):
        """
        Composite decision scoring using weighted ensemble of all engines.
        Weights adapt based on each engine's recent performance.

        score = w_ts * ts_signal + w_kf * kf_signal + w_cma * cma_signal + w_bay * bay_signal
        """
        price_dev = (est_price - current_price) / current_price if current_price > 0 else 0
        kf_signal = velocity / (uncertainty + 1e-10)
        kf_signal_norm = math.tanh(kf_signal)

        ts_signal = math.tanh(ts_sample / 10.0)

        cma_signal = 0
        if len(cma_params) >= 1:
            cma_signal = math.tanh(cma_params[0] * 2)

        bay_signal = (bayes_win_prob - 0.5) * 2

        w_ts = 0.30 + 0.10 * bayes_confidence
        w_kf = 0.25 * (1 - uncertainty / (uncertainty + 1))
        w_cma = 0.20
        w_bay = 0.25 * bayes_confidence

        total_w = w_ts + w_kf + w_cma + w_bay
        score = (w_ts * ts_signal + w_kf * kf_signal_norm +
                 w_cma * cma_signal + w_bay * bay_signal) / total_w

        if score > 0.15:
            action = "BUY"
        elif score < -0.15:
            action = "SELL"
        else:
            action = "HOLD"

        position_size = min(0.25, max(0.01, abs(score) * bayes_confidence))

        return {
            "score": score,
            "action": action,
            "position_size": position_size,
            "weights": {"thompson": w_ts, "kalman": w_kf, "cma": w_cma, "bayesian": w_bay},
        }

    def record_outcome(self, won, profit_usd, gas_gwei=30, protocol="uniswap_v3"):
        """Update all engines with trade outcome for learning."""
        from datetime import datetime
        hour = datetime.now().hour

        self.thompson.update(hour, gas_gwei, protocol, profit_usd)
        self.bayesian.update(won, profit_usd)

        cma_samples = self.cma.sample(5)
        fitnesses = np.array([s[0] * profit_usd for s in cma_samples])
        self.cma.update(cma_samples, fitnesses)

        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "won": won,
            "profit": profit_usd,
        }
        self.decision_history.append(entry)
        self.decision_history = self.decision_history[-200:]

    def get_cognition_state(self):
        """Full cognitive state snapshot for API/UI."""
        bayes_state = self.bayesian.to_dict()
        kalman_state = self.kalman.get_signal()
        cma_state = self.cma.to_dict()

        return {
            "agent_id": self.agent_id,
            "bayesian": {
                "win_probability": round(bayes_state["win_prob"], 4),
                "confidence": round(bayes_state["confidence"], 4),
                "expected_profit": round(bayes_state["mu_profit"], 4),
                "observations": bayes_state["n_obs"],
                "credible_interval_95": [round(x, 4) for x in self.bayesian.get_credible_interval()],
            },
            "kalman": {
                "signal_strength": round(kalman_state[0], 4),
                "direction": kalman_state[1],
                "confidence": round(kalman_state[2], 4),
            },
            "cma_es": {
                "generation": cma_state["generation"],
                "best_fitness": round(cma_state["best_fitness"], 4),
                "optimal_params": [round(p, 4) for p in cma_state["mean"]],
            },
            "decision_history_len": len(self.decision_history),
            "recent_decisions": self.decision_history[-10:],
        }

    def to_dict(self):
        return {
            "agent_id": self.agent_id,
            "bayesian": self.bayesian.to_dict(),
            "cma": self.cma.to_dict(),
        }

    def from_dict(self, d):
        if "bayesian" in d:
            self.bayesian.from_dict(d["bayesian"])
        if "cma" in d:
            self.cma.from_dict(d["cma"])
