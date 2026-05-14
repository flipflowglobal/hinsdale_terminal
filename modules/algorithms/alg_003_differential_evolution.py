"""alg_003 — Differential Evolution Global Optimizer.

DE/rand/1/bin strategy:
  Mutation:  v = w + F * (r1 - r2)
  Crossover: u_j = v_j if rand_j < CR else w_j
  Selection: w' = u if f(u) < f(w) else w

Population-based, derivative-free, global optimization.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Callable


@dataclass
class AlgorithmConfig:
    pop_size: int = 50
    generations: int = 100
    F: float = 0.8
    CR: float = 0.9
    tol: float = 1e-8
    patience: int = 20


class DifferentialEvolution:
    """Differential Evolution global optimizer."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        if "objective" not in ctx:
            raise ValueError("ctx must contain 'objective' callable")
        if "bounds" not in ctx:
            raise ValueError("ctx must contain 'bounds' as list of (lo, hi)")
        bounds = ctx["bounds"]
        if not isinstance(bounds, (list, tuple)) or len(bounds) == 0:
            raise ValueError("bounds must be non-empty list of (lo, hi)")
        for b in bounds:
            if len(b) != 2 or b[0] >= b[1]:
                raise ValueError(f"invalid bound {b}")
        return True

    def optimize(self, ctx: dict) -> dict:
        """Run DE optimization.

        ctx = {
            "objective": callable(vector) -> float,
            "bounds": [(lo, hi), ...],
            "seed": Optional[int]
        }
        """
        self.validate_input(ctx)
        objective = ctx["objective"]
        bounds = ctx["bounds"]
        rng = np.random.default_rng(ctx.get("seed", None))

        D = len(bounds)
        lo = np.array([b[0] for b in bounds])
        hi = np.array([b[1] for b in bounds])

        # Initialize population
        pop = lo + rng.random((self.config.pop_size, D)) * (hi - lo)
        fitness = np.array([objective(ind) for ind in pop])
        best_idx = int(np.argmin(fitness))
        best_x = pop[best_idx].copy()
        best_f = fitness[best_idx]

        no_improve = 0

        for gen in range(self.config.generations):
            for i in range(self.config.pop_size):
                # Mutation: DE/rand/1
                idxs = [j for j in range(self.config.pop_size) if j != i]
                r1, r2, r3 = rng.choice(idxs, 3, replace=False)
                mutant = pop[r1] + self.config.F * (pop[r2] - pop[r3])
                mutant = np.clip(mutant, lo, hi)

                # Crossover: binomial
                cross_mask = rng.random(D) < self.config.CR
                cross_mask[int(rng.integers(D))] = True
                trial = np.where(cross_mask, mutant, pop[i])

                # Selection
                f_trial = objective(trial)
                if f_trial < fitness[i]:
                    pop[i] = trial
                    fitness[i] = f_trial
                    if f_trial < best_f:
                        best_x = trial.copy()
                        best_f = f_trial
                        no_improve = 0

            no_improve += 1
            if no_improve >= self.config.patience:
                break

        return {
            "best_x": best_x.tolist(),
            "best_fitness": best_f,
            "generations_run": gen + 1,
            "converged": no_improve < self.config.patience,
        }

    def compute(self, ctx: dict) -> dict:
        return self.optimize(ctx)

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            def sphere(x):
                return float(np.sum(x ** 2))
            ctx = {"objective": sphere, "bounds": [(-5.12, 5.12)] * 10}
        import time
        t0 = time.perf_counter()
        result = self.optimize(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "best_fitness": result["best_fitness"], "generations": result["generations_run"]}
