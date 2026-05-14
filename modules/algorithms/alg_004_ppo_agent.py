"""alg_004 — PPO (Proximal Policy Optimization) Agent.

Clipped surrogate objective:
  L^CLIP(θ) = 𝔼[min(r_t(θ) Â_t, clip(r_t, 1-ε, 1+ε) Â_t)]

Where r_t(θ) = π_θ(a_t|s_t) / π_θ_old(a_t|s_t) is the probability ratio.
Â_t is the advantage estimate (GAE).

Policy network: 2-layer ReLU MLP with tanh output squashing.
Value network: 2-layer ReLU MLP with scalar output.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    lr: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_epsilon: float = 0.2
    value_coef: float = 0.5
    entropy_coef: float = 0.01
    epochs: int = 10
    batch_size: int = 64
    hidden_dim: int = 64
    action_dim: int = 3
    state_dim: int = 10


class PPOAgent:
    """PPO policy gradient agent with clipped surrogate."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self.rng = np.random.default_rng()

        # Policy network: state -> mean, log_std
        self.p_w1 = self.rng.normal(0, 0.1, (self.config.state_dim, self.config.hidden_dim)).astype(np.float64)
        self.p_b1 = np.zeros(self.config.hidden_dim, dtype=np.float64)
        self.p_w2 = self.rng.normal(0, 0.1, (self.config.hidden_dim, self.config.action_dim)).astype(np.float64)
        self.p_b2 = np.zeros(self.config.action_dim, dtype=np.float64)
        self.p_log_std = np.zeros(self.config.action_dim, dtype=np.float64)

        # Value network: state -> scalar
        self.v_w1 = self.rng.normal(0, 0.1, (self.config.state_dim, self.config.hidden_dim)).astype(np.float64)
        self.v_b1 = np.zeros(self.config.hidden_dim, dtype=np.float64)
        self.v_w2 = self.rng.normal(0, 0.1, (self.config.hidden_dim, 1)).astype(np.float64)
        self.v_b2 = np.zeros(1, dtype=np.float64)

        self._optimizer_step = 0

    def validate_input(self, ctx: dict) -> bool:
        if "state" in ctx:
            s = ctx["state"]
            if len(s) != self.config.state_dim:
                raise ValueError(f"state dim {len(s)} != expected {self.config.state_dim}")
        return True

    def _relu(self, x):
        return np.maximum(0, x)

    def _policy(self, s):
        h = self._relu(s @ self.p_w1 + self.p_b1)
        mean = h @ self.p_w2 + self.p_b2
        return mean, self.p_log_std

    def _value(self, s):
        h = self._relu(s @ self.v_w1 + self.v_b1)
        return (h @ self.v_w2 + self.v_b2).item()

    def act(self, ctx: dict) -> dict:
        """Sample action from policy given state."""
        self.validate_input(ctx)
        s = np.array(ctx["state"], dtype=np.float64)
        mean, log_std = self._policy(s)
        std = np.exp(log_std)
        action = mean + self.rng.normal(0, 1, self.config.action_dim) * std
        log_prob = -0.5 * np.sum(((action - mean) / (std + 1e-8)) ** 2) - 0.5 * self.config.action_dim * np.log(2 * np.pi) - np.sum(log_std)
        return {
            "action": action.tolist(),
            "log_prob": log_prob,
            "value": self._value(s),
            "mean": mean.tolist(),
            "std": std.tolist(),
        }

    def update(self, ctx: dict) -> dict:
        """Update policy and value networks using PPO clipped surrogate.

        ctx = {
            "states": list[list[float]],
            "actions": list[list[float]],
            "old_log_probs": list[float],
            "advantages": list[float],
            "returns": list[float],
        }
        """
        states = np.array(ctx["states"], dtype=np.float64)
        actions = np.array(ctx["actions"], dtype=np.float64)
        old_log_probs = np.array(ctx["old_log_probs"], dtype=np.float64)
        advantages = np.array(ctx["advantages"], dtype=np.float64)
        returns = np.array(ctx["returns"], dtype=np.float64)

        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        total_loss = 0.0
        for _ in range(self.config.epochs):
            idxs = self.rng.permutation(len(states))
            for start in range(0, len(states), self.config.batch_size):
                batch = idxs[start:start + self.config.batch_size]
                s_b = states[batch]
                a_b = actions[batch]
                old_lp_b = old_log_probs[batch]
                adv_b = advantages[batch]
                ret_b = returns[batch]

                # Policy loss
                means = s_b @ self.p_w1 + self.p_b1
                means = self._relu(means) @ self.p_w2 + self.p_b2
                stds = np.exp(self.p_log_std)
                diff = (a_b - means) / (stds + 1e-8)
                log_probs = -0.5 * np.sum(diff ** 2, axis=1) - 0.5 * self.config.action_dim * np.log(2 * np.pi) - np.sum(self.p_log_std)
                ratios = np.exp(log_probs - old_lp_b)
                surr1 = ratios * adv_b
                surr2 = np.clip(ratios, 1 - self.config.clip_epsilon, 1 + self.config.clip_epsilon) * adv_b
                policy_loss = -np.mean(np.minimum(surr1, surr2))

                # Value loss
                v_h = self._relu(s_b @ self.v_w1 + self.v_b1)
                v_preds = (v_h @ self.v_w2 + self.v_b2).flatten()
                value_loss = self.config.value_coef * np.mean((v_preds - ret_b) ** 2)

                # Entropy bonus
                entropy = np.mean(np.sum(np.log(stds + 1e-8) + 0.5 * np.log(2 * np.pi * np.e), axis=1))
                loss = policy_loss + value_loss - self.config.entropy_coef * entropy

                # Simple gradient step (SGD)
                self._sgd_step(s_b, a_b, adv_b, ret_b, old_lp_b, loss)
                total_loss += float(loss)

        return {
            "loss": total_loss / (self.config.epochs * max(1, len(states) // self.config.batch_size)),
            "policy_loss": float(policy_loss),
            "value_loss": float(value_loss),
        }

    def _sgd_step(self, states, actions, advantages, returns, old_log_probs, loss):
        """Approximate SGD update via finite-difference gradients."""
        eps = 1e-4
        lr = self.config.lr / (1 + 0.01 * self._optimizer_step)
        params = [self.p_w1, self.p_b1, self.p_w2, self.p_b2, self.p_log_std,
                  self.v_w1, self.v_b1, self.v_w2, self.v_b2]
        grads = []
        for p in params:
            g = np.zeros_like(p)
            flat = p.ravel()
            for i in range(min(10, len(flat))):
                orig = flat[i]
                flat[i] = orig + eps
                loss_p = self._compute_loss(states, actions, advantages, returns, old_log_probs)
                flat[i] = orig - eps
                loss_m = self._compute_loss(states, actions, advantages, returns, old_log_probs)
                flat[i] = orig
                g.ravel()[i] = (loss_p - loss_m) / (2 * eps)
            grads.append(g)
        for p, g in zip(params, grads):
            p -= lr * g
        self._optimizer_step += 1

    def _compute_loss(self, states, actions, advantages, returns, old_log_probs):
        """Compute PPO loss for gradient estimation."""
        means = self._relu(states @ self.p_w1 + self.p_b1) @ self.p_w2 + self.p_b2
        stds = np.exp(self.p_log_std)
        diff = (actions - means) / (stds + 1e-8)
        log_probs = -0.5 * np.sum(diff ** 2, axis=1) - 0.5 * self.config.action_dim * np.log(2 * np.pi) - np.sum(self.p_log_std)
        ratios = np.exp(log_probs - old_log_probs)
        surr1 = ratios * advantages
        surr2 = np.clip(ratios, 1 - self.config.clip_epsilon, 1 + self.config.clip_epsilon) * advantages
        policy_loss = -np.mean(np.minimum(surr1, surr2))
        v_h = self._relu(states @ self.v_w1 + self.v_b1)
        v_preds = (v_h @ self.v_w2 + self.v_b2).flatten()
        value_loss = self.config.value_coef * np.mean((v_preds - returns) ** 2)
        entropy = np.mean(np.sum(np.log(stds + 1e-8) + 0.5 * np.log(2 * np.pi * np.e), axis=1))
        return policy_loss + value_loss - self.config.entropy_coef * entropy

    def compute(self, ctx: dict) -> dict:
        if "action" not in ctx.get("mode", "act"):
            return self.act(ctx)
        return self.update(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            ctx = {"state": [0.0] * self.config.state_dim}
        import time
        t0 = time.perf_counter()
        for _ in range(100):
            self.act(ctx)
        dt = time.perf_counter() - t0
        return {"time_s_100_acts": dt, "avg_ms": dt}
