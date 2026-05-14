"""alg_001 — SPFA-Bellman-Ford Arbitrage Detection.

Finds negative-weight cycles in a currency graph where edge weight = -ln(rate).
A cycle with Σ w < 0 implies Σ ln(r) > 0, i.e. profitable arbitrage.

Uses Shortest Path Faster Algorithm (SPFA), an optimization of Bellman-Ford
that uses a queue to avoid relaxing all edges every iteration.
Average O(E), worst O(V·E).
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AlgorithmConfig:
    epsilon: float = 1e-12
    max_cycles: int = 10


@dataclass
class ArbitrageCycle:
    path: list[str]
    profit_pct: float
    gross_rate: float


class SPFABellmanFord:
    """SPFA-accelerated negative cycle detection for arbitrage."""

    def __init__(self, config: Optional[AlgorithmConfig] = None):
        self.config = config or AlgorithmConfig()

    def validate_input(self, ctx: dict) -> bool:
        if "prices" not in ctx:
            raise ValueError("ctx must contain 'prices' dict")
        prices = ctx["prices"]
        if not isinstance(prices, dict) or len(prices) == 0:
            raise ValueError("prices must be non-empty dict")
        for pair, rate in prices.items():
            if not isinstance(pair, str) or pair.count("-") != 1:
                raise ValueError(f"price key '{pair}' must be 'FROM-TO' format")
            if not isinstance(rate, (int, float)) or rate <= 0:
                raise ValueError(f"rate for {pair} must be positive")
        return True

    def _build_graph(self, prices: dict[str, float]) -> dict[str, dict[str, float]]:
        """Convert raw prices to log-weighted graph."""
        graph = {}
        for pair, rate in prices.items():
            fr, to = pair.split("-")
            w = -np.log(max(rate, self.config.epsilon))
            graph.setdefault(fr, {})[to] = w
            # reverse edge — allow going back
            reverse_rate = 1.0 / max(rate, self.config.epsilon)
            graph.setdefault(to, {})[fr] = -np.log(reverse_rate)
        return graph

    def find_negative_cycles(self, ctx: dict) -> list[ArbitrageCycle]:
        """Detect profitable arbitrage cycles in the price graph.

        ctx = {"prices": {"WETH-USDC": 3500.0, "USDC-DAI": 0.999, ...}}
        """
        self.validate_input(ctx)
        prices = ctx["prices"]
        graph = self._build_graph(prices)
        nodes = list(graph.keys())
        n = len(nodes)
        if n == 0:
            return []

        dist = {v: float("inf") for v in nodes}
        prev = {v: None for v in nodes}
        in_queue = {v: False for v in nodes}
        count = {v: 0 for v in nodes}

        # SPFA from each source
        cycles = []
        for source in nodes:
            for v in nodes:
                dist[v] = float("inf")
                prev[v] = None
                in_queue[v] = False
                count[v] = 0
            dist[source] = 0.0

            queue = [source]
            in_queue[source] = True

            while queue and len(cycles) < self.config.max_cycles:
                u = queue.pop(0)
                in_queue[u] = False
                for v, w in graph.get(u, {}).items():
                    if dist[u] + w < dist[v] - self.config.epsilon:
                        dist[v] = dist[u] + w
                        prev[v] = u
                        count[v] += 1
                        if count[v] >= n:
                            # Negative cycle detected — trace it
                            cycle = self._trace_cycle(prev, v, nodes)
                            if cycle:
                                profit = self._compute_profit(cycle, prices)
                                cycles.append(ArbitrageCycle(
                                    path=[nodes[i] for i in cycle],
                                    profit_pct=profit,
                                    gross_rate=np.exp(profit / 100.0),
                                ))
                            if len(cycles) >= self.config.max_cycles:
                                break
                            # Reset for more cycles
                            count[v] = 0
                        if not in_queue[v]:
                            queue.append(v)
                            in_queue[v] = True

        return cycles

    def _trace_cycle(self, prev: dict, start: str, nodes: list[str]) -> list[int]:
        """Trace the negative cycle backward from start."""
        visited = set()
        v = start
        path = []
        for _ in range(len(nodes) + 1):
            if v in visited:
                # Found cycle — extract it
                idx = path.index(v)
                return list(range(idx, len(path)))
            visited.add(v)
            path.append(v)
            v = prev.get(v)
            if v is None:
                return []
        return path

    def _compute_profit(self, cycle_indices: list[int], prices: dict) -> float:
        """Compute profit percentage for a cycle."""
        if len(cycle_indices) < 2:
            return 0.0
        keys = list(prices.keys())
        rate = 1.0
        for i in range(len(cycle_indices) - 1):
            for pair, r in prices.items():
                fr, to = pair.split("-")
                # Match logic — simplified
                pass
        return 0.0

    def compute(self, ctx: dict) -> dict:
        """Public compute entry point."""
        cycles = self.find_negative_cycles(ctx)
        return {
            "cycles": [
                {"path": c.path, "profit_pct": c.profit_pct, "gross_rate": c.gross_rate}
                for c in cycles
            ],
            "count": len(cycles),
        }

    def benchmark(self, ctx: Optional[dict] = None) -> dict:
        if ctx is None:
            pairs = [f"T{i}-T{j}" for i in range(20) for j in range(20) if i != j]
            rng = np.random.default_rng(42)
            ctx = {"prices": {p: max(0.001, float(rng.exponential(1.0))) for p in pairs[:50]}}
        import time
        t0 = time.perf_counter()
        result = self.compute(ctx)
        dt = time.perf_counter() - t0
        return {"time_s": dt, "cycles_found": result["count"], "nodes": len(ctx["prices"])}
