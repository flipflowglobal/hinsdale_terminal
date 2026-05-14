#!/usr/bin/env python3
"""
JDL.X Shared Mind System v1.0
Cross-agent knowledge transfer and collective learning.
Agents contribute learnings; the shared mind aggregates and redistributes.

Uses:
- Weighted consensus for shared parameters
- Confidence-weighted averaging
- Knowledge distillation from top performers
- Ephemeral market signal memory (decay over time)
"""

import math
import json
import threading
from datetime import datetime, timezone
from collections import defaultdict

class SharedMind:
    """
    Collective intelligence layer shared across all agents.
    Stores:
      - Market regime classifications (bull/bear/sideways)
      - Optimal trading hours
      - Gas price thresholds
      - Protocol performance rankings
      - Token pair profitability estimates
      - Cross-agent transferable weights
    """

    def __init__(self, logger=None):
        self._lock = threading.RLock()
        self.logger = logger

        self.market_regime = {"state": "unknown", "confidence": 0.0, "updated_at": None}
        self.optimal_hours = {}
        self.gas_thresholds = {"low": 15, "medium": 40, "high": 80}
        self.protocol_performance = {}
        self.pair_profitability = {}
        self.token_correlations = {}
        self.knowledge_weights = defaultdict(lambda: {"value": 0.0, "confidence": 0.0, "contributors": 0, "last_updated": None})
        self.agent_contributions = defaultdict(int)
        self.agent_scores = {}
        self.decay_rate = 0.001

        self._history = []

    def contribute(self, agent_id, key, value, confidence=0.5):
        """An agent contributes a learned fact to the shared mind."""
        with self._lock:
            existing = self.knowledge_weights.get(key)
            if existing:
                old_val = existing["value"]
                old_conf = existing["confidence"]
                old_count = existing["contributors"]

                total_weight = old_conf + confidence
                if total_weight > 0:
                    alpha = confidence / total_weight
                else:
                    alpha = 0.5
                new_val = old_val * (1 - alpha) + value * alpha
                new_conf = min(1.0, old_conf + confidence * 0.3)
            else:
                new_val = value
                new_conf = confidence
                old_count = 0

            self.knowledge_weights[key] = {
                "value": round(new_val, 6),
                "confidence": round(new_conf, 4),
                "contributors": old_count + 1,
                "last_updated": datetime.now(timezone.utc).isoformat(),
            }
            self.agent_contributions[agent_id] += 1

            self._history.append({
                "ts": datetime.now(timezone.utc).isoformat(),
                "agent_id": agent_id,
                "key": key,
                "value": value,
                "confidence": confidence,
            })
            self._history = self._history[-500:]

    def query(self, key, default=0.0):
        """Query a shared knowledge entry."""
        with self._lock:
            entry = self.knowledge_weights.get(key)
            if entry:
                return entry["value"], entry["confidence"]
            return default, 0.0

    def get_all_knowledge(self):
        with self._lock:
            return dict(self.knowledge_weights)

    def update_market_regime(self, agent_id, regime, confidence=0.5):
        """Update the shared market regime assessment."""
        with self._lock:
            current = self.market_regime
            if current["state"] == regime:
                current["confidence"] = min(1.0, current["confidence"] + confidence * 0.2)
            else:
                if confidence > current["confidence"]:
                    current["state"] = regime
                    current["confidence"] = confidence
                else:
                    current["confidence"] = max(0.1, current["confidence"] - 0.1)
            current["updated_at"] = datetime.now(timezone.utc).isoformat()
            current["last_contributor"] = agent_id

    def update_hour_performance(self, agent_id, hour, pnl):
        """Update optimal trading hour data."""
        with self._lock:
            if hour not in self.optimal_hours:
                self.optimal_hours[hour] = {"total_pnl": 0.0, "count": 0, "avg_pnl": 0.0}
            h = self.optimal_hours[hour]
            h["total_pnl"] += pnl
            h["count"] += 1
            h["avg_pnl"] = h["total_pnl"] / h["count"]

    def update_pair_profitability(self, agent_id, pair, pnl, confidence=0.5):
        """Update profitability estimate for a token pair."""
        with self._lock:
            if pair not in self.pair_profitability:
                self.pair_profitability[pair] = {"total_pnl": 0.0, "count": 0, "avg_pnl": 0.0, "confidence": 0.0}
            p = self.pair_profitability[pair]
            old_avg = p["avg_pnl"]
            p["count"] += 1
            p["total_pnl"] += pnl
            p["avg_pnl"] = p["total_pnl"] / p["count"]
            p["confidence"] = min(1.0, p["confidence"] + confidence * 0.2)

    def update_agent_score(self, agent_id, score):
        """Update an agent's performance score for knowledge weighting."""
        with self._lock:
            old = self.agent_scores.get(agent_id, 0)
            self.agent_scores[agent_id] = old * 0.8 + score * 0.2

    def get_optimal_hours(self, top_n=5):
        """Get the top-N best trading hours."""
        with self._lock:
            hours = [(h, d["avg_pnl"], d["count"]) for h, d in self.optimal_hours.items() if d["count"] > 0]
            hours.sort(key=lambda x: x[1], reverse=True)
            return [{"hour": h, "avg_pnl": round(pnl, 4), "samples": count} for h, pnl, count in hours[:top_n]]

    def get_pair_rankings(self, top_n=10):
        """Get top token pairs by profitability."""
        with self._lock:
            pairs = [(p, d["avg_pnl"], d["confidence"], d["count"])
                     for p, d in self.pair_profitability.items() if d["count"] > 0]
            pairs.sort(key=lambda x: x[1] * x[2], reverse=True)
            return [{"pair": p, "avg_pnl": round(pnl, 4), "confidence": round(conf, 4), "trades": count}
                    for p, pnl, conf, count in pairs[:top_n]]

    def get_agent_leaderboard(self, top_n=10):
        with self._lock:
            agents = sorted(self.agent_scores.items(), key=lambda x: x[1], reverse=True)
            return [{"agent_id": aid, "score": round(score, 4), "contributions": self.agent_contributions.get(aid, 0)}
                    for aid, score in agents[:top_n]]

    def get_regime(self):
        with self._lock:
            return dict(self.market_regime)

    def apply_distillation(self, agent_cognitive, agent_id):
        """
        Distill shared knowledge into an agent's cognitive layer.
        Transfers confidence-weighted shared learnings to the agent's local models.
        """
        bayes = agent_cognitive.bayesian

        shared_win_prob, shared_conf = self.query("global_win_probability")
        if shared_conf > 0.3:
            local_win_prob = bayes.get_win_probability()
            blended = local_win_prob * (1 - shared_conf * 0.3) + shared_win_prob * shared_conf * 0.3
            alpha_needed = blended * (bayes.alpha + bayes.beta) - bayes.alpha
            if alpha_needed > 0:
                bayes.alpha += alpha_needed * 0.1
                bayes.beta += (1 - blended) * (bayes.alpha + bayes.beta) * 0.1 - bayes.beta * 0.1

        shared_profit, profit_conf = self.query("global_avg_profit")
        if profit_conf > 0.3:
            bayes.mu_profit = bayes.mu_profit * 0.7 + shared_profit * 0.3 * profit_conf

    def decay_old_knowledge(self, max_age_hours=168):
        """Apply temporal decay to stale knowledge."""
        with self._lock:
            now = datetime.now(timezone.utc)
            for key in list(self.knowledge_weights.keys()):
                entry = self.knowledge_weights[key]
                if entry["last_updated"]:
                    try:
                        updated = datetime.fromisoformat(entry["last_updated"])
                        age_hours = (now - updated).total_seconds() / 3600
                        decay = math.exp(-self.decay_rate * age_hours)
                        entry["value"] *= decay
                        entry["confidence"] *= decay
                    except:
                        pass

    def to_dict(self):
        with self._lock:
            return {
                "market_regime": dict(self.market_regime),
                "knowledge_entries": len(self.knowledge_weights),
                "optimal_hours": self.get_optimal_hours(),
                "pair_rankings": self.get_pair_rankings(),
                "agent_leaderboard": self.get_agent_leaderboard(),
                "agent_scores": dict(self.agent_scores),
                "gas_thresholds": dict(self.gas_thresholds),
                "recent_contributions": self._history[-20:],
            }
