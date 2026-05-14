"""
Cython-accelerated Bellman-Ford arbitrage cycle detection.
Pure Python mode — works as normal Python AND compiles with Cython.
"""
import math
import cython
from collections import defaultdict

@cython.cfunc
def _find_cycles(prices: dict, tokens: list, max_cycles: cython.int = 5, min_profit_pct: cython.double = 0.001) -> list:
    n = len(tokens)
    if n < 2:
        return []

    token_index = {t: i for i, t in enumerate(tokens)}
    dist = [[0.0] * n for _ in range(n)]
    nxt = [[-1] * n for _ in range(n)]

    cdef int i, j, k, u, v
    cdef double w, dist_uv

    for i in range(n):
        for j in range(n):
            if i == j:
                dist[i][j] = 0.0
                nxt[i][j] = j
            else:
                key = (tokens[i], tokens[j])
                p = prices.get(key)
                if p and p > 0:
                    dist[i][j] = -math.log(p)
                    nxt[i][j] = j
                else:
                    dist[i][j] = float('inf')
                    nxt[i][j] = -1

    for k in range(n):
        for i in range(n):
            dik = dist[i][k]
            if dik == float('inf'):
                continue
            for j in range(n):
                dkj = dist[k][j]
                if dkj == float('inf'):
                    continue
                dist_uv = dik + dkj
                if dist_uv < dist[i][j] - 1e-12:
                    dist[i][j] = dist_uv
                    nxt[i][j] = nxt[i][k]

    cycles = []
    for i in range(n):
        if dist[i][i] < -1e-12:
            cycle = []
            visited = set()
            u = i
            while u not in visited and u != -1:
                visited.add(u)
                cycle.append(tokens[u])
                u = nxt[u][i]
                if u == i:
                    cycle.append(tokens[i])
                    break
            if len(cycle) >= 3 and (math.exp(-dist[i][i]) - 1.0) >= min_profit_pct:
                cycles.append({
                    "route": cycle,
                    "profit_pct": round((math.exp(-dist[i][i]) - 1.0) * 100, 4),
                    "length": len(cycle) - 1,
                })
                if len(cycles) >= max_cycles:
                    break

    cycles.sort(key=lambda c: c["profit_pct"], reverse=True)
    return cycles


def find_negative_cycles(prices: dict, tokens: list, max_cycles: int = 5, min_profit_pct: float = 0.001) -> list:
    return _find_cycles(prices, tokens, max_cycles, min_profit_pct)
