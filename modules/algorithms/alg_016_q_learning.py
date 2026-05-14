"""alg_016 — Q-Learning (Tabular RL).

Q(s,a) ← Q(s,a) + α [r + γ max_a' Q(s', a') - Q(s,a)]

ε-greedy exploration with exponential decay.
Discrete state-action space for trading decisions.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class AlgorithmConfig:
    n_states: int = 10
    n_actions: int = 4
    lr: float = 0.1
    gamma: float = 0.95
    epsilon_init: float = 1.0
    epsilon_min: float = 0.01
    epsilon_decay: float = 0.995


class QLearning:
    """Tabular Q-Learning with ε-greedy exploration."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()
        self.Q = np.zeros((self.config.n_states, self.config.n_actions))
        self.epsilon = self.config.epsilon_init
        self.rng = np.random.default_rng()

    def validate_input(self, ctx: dict) -> bool:
        if "state" in ctx:
            s = ctx["state"]
            if not 0 <= s < self.config.n_states:
                raise ValueError(f"state {s} out of range [0, {self.config.n_states})")
        if "action" in ctx:
            a = ctx["action"]
            if not 0 <= a < self.config.n_actions:
                raise ValueError(f"action {a} out of range [0, {self.config.n_actions})")
        return True

    def act(self, ctx: dict) -> dict:
        """Select action using ε-greedy.

        ctx = {"state": int, "epsilon_override": Optional[float]}
        """
        self.validate_input(ctx)
        state = ctx["state"]
        eps = ctx.get("epsilon_override", self.epsilon)

        if self.rng.random() < eps:
            action = int(self.rng.integers(self.config.n_actions))
        else:
            action = int(np.argmax(self.Q[state]))

        return {"action": action, "epsilon": eps, "q_values": self.Q[state].tolist()}

    def update(self, ctx: dict) -> dict:
        """Q-learning update.

        ctx = {"state": int, "action": int, "reward": float, "next_state": int}
        """
        self.validate_input(ctx)
        s = ctx["state"]
        a = ctx["action"]
        r = float(ctx["reward"])
        s_next = ctx["next_state"]

        td_target = r + self.config.gamma * np.max(self.Q[s_next])
        td_error = td_target - self.Q[s, a]
        self.Q[s, a] += self.config.lr * td_error

        # Decay epsilon
        self.epsilon = max(self.config.epsilon_min, self.epsilon * self.config.epsilon_decay)

        return {
            "td_error": float(td_error),
            "q_value": float(self.Q[s, a]),
            "epsilon": self.epsilon,
        }

    def compute(self, ctx: dict) -> dict:
        if "reward" in ctx:
            return self.update(ctx)
        return self.act(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        import time
        t0 = time.perf_counter()
        s = 0
        for i in range(1000):
            a = self.act({"state": s})["action"]
            r = 1.0 if (s + a) % 3 == 0 else -0.1
            s_next = (s + a) % self.config.n_states
            self.update({"state": s, "action": a, "reward": r, "next_state": s_next})
            s = s_next
        dt = time.perf_counter() - t0
        return {"time_s_1000_steps": dt, "final_epsilon": self.epsilon}
