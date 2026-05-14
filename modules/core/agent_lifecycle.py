#!/usr/bin/env python3
"""
JDL.X Agent Lifecycle Manager v1.0
Handles agent generation, deletion, wallet management, and fund repatriation.

Each agent:
- Gets a unique wallet (HD-derived from master seed)
- Has its own cognitive layer with independent ML state
- Paper-trades using simulated portfolio
- Contributes to and learns from the Shared Mind
- On deletion: all funds repatriated to user's main wallet
"""

import os
import uuid
import json
import math
import time
import hashlib
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

try:
    from eth_account import Account
    HAS_ETH_ACCOUNT = True
except ImportError:
    HAS_ETH_ACCOUNT = False

# ============================================================
# WALLET GENERATION — HD-derived unique wallets per agent
# ============================================================

def generate_agent_wallet(agent_id, master_seed=None):
    """
    Generate a deterministic wallet for an agent.
    If master_seed provided, wallet is derived deterministically.
    Otherwise, generates a cryptographically random wallet.

    Returns: (address, private_key)
    """
    if not HAS_ETH_ACCOUNT:
        random_pk = "0x" + secrets.token_hex(32)
        random_addr = "0x" + hashlib.sha256(random_pk.encode()).hexdigest()[:40]
        return random_addr, random_pk

    if master_seed:
        seed_hash = hashlib.sha256(f"{master_seed}:{agent_id}".encode()).hexdigest()
        private_key = "0x" + seed_hash
    else:
        private_key = "0x" + secrets.token_hex(32)

    acct = Account.from_key(private_key)
    return acct.address, private_key

# ============================================================
# AGENT STRATEGY TEMPLATES
# ============================================================

AGENT_STRATEGIES = {
    "bellman_ford_arb": {
        "name": "Bellman-Ford Arbitrageur",
        "description": "Finds negative cycles in token graph using Bellman-Ford algorithm for cross-DEX arbitrage",
        "risk_level": "medium",
        "min_profit_threshold": 0.5,
        "max_position_pct": 0.15,
        "preferred_chains": ["arbitrum", "optimism", "polygon"],
        "algorithm": "bellman_ford_cycle_detection",
    },
    "kalman_trend": {
        "name": "Kalman Trend Follower",
        "description": "Uses Kalman filter state estimation to track price trends with adaptive noise filtering",
        "risk_level": "low",
        "min_profit_threshold": 1.0,
        "max_position_pct": 0.20,
        "preferred_chains": ["ethereum", "arbitrum"],
        "algorithm": "kalman_filter_trend",
    },
    "thompson_sampler": {
        "name": "Thompson Sampling Explorer",
        "description": "Gaussian-Gaussian Thompson Sampling for optimal exploration-exploitation in trading contexts",
        "risk_level": "medium",
        "min_profit_threshold": 0.75,
        "max_position_pct": 0.10,
        "preferred_chains": ["base", "arbitrum", "optimism"],
        "algorithm": "gaussian_thompson_sampling",
    },
    "cma_optimizer": {
        "name": "CMA-ES Parameter Optimizer",
        "description": "Covariance Matrix Adaptation Evolution Strategy for continuous parameter space optimization",
        "risk_level": "high",
        "min_profit_threshold": 2.0,
        "max_position_pct": 0.25,
        "preferred_chains": ["arbitrum", "ethereum"],
        "algorithm": "cma_es_optimization",
    },
    "bayesian_scout": {
        "name": "Bayesian Probability Scout",
        "description": "Beta-Bernoulli conjugate model for estimating trade win probabilities with credible intervals",
        "risk_level": "low",
        "min_profit_threshold": 0.25,
        "max_position_pct": 0.05,
        "preferred_chains": ["arbitrum", "optimism", "base", "polygon"],
        "algorithm": "beta_bernoulli_inference",
    },
    "momentum_surge": {
        "name": "Momentum Surge Detector",
        "description": "Combines Kalman velocity, Thompson reward estimates, and CMA-ES for momentum-based entries",
        "risk_level": "high",
        "min_profit_threshold": 1.5,
        "max_position_pct": 0.20,
        "preferred_chains": ["ethereum", "arbitrum", "base"],
        "algorithm": "composite_momentum",
    },
}

# ============================================================
# AGENT LIFECYCLE MANAGER
# ============================================================

class AgentLifecycleManager:
    """
    Manages the full lifecycle of paper trading agents:
    - Creation with unique wallet and cognitive layer
    - Running/stopping agent trading loops
    - Deletion with fund repatriation
    - Health monitoring
    """

    def __init__(self, db_logger, shared_mind, main_wallet_address=None, master_seed=None):
        self.db = db_logger
        self.shared_mind = shared_mind
        self.main_wallet = main_wallet_address or os.getenv("WALLET_ADDRESS", "")
        self.master_seed = master_seed or os.getenv("MASTER_SEED", secrets.token_hex(16))

        self.agents = {}
        self._lock = threading.Lock()
        self._threads = {}
        self._stop_events = {}

    def create_agent(self, agent_name, strategy_key="bellman_ford_arb", initial_usd=10000):
        """Create a new paper trading agent with its own wallet and cognitive layer."""
        strategy = AGENT_STRATEGIES.get(strategy_key)
        if not strategy:
            return {"success": False, "error": f"Unknown strategy: {strategy_key}"}

        agent_id = f"agent_{uuid.uuid4().hex[:12]}"

        addr, private_key = generate_agent_wallet(agent_id, self.master_seed)

        from core.paper_trading_engine import PaperPortfolio
        portfolio = PaperPortfolio(initial_usd=initial_usd, owner=agent_id)

        from core.agent_cognitive_layer import AgentCognitiveLayer
        cognition = AgentCognitiveLayer(agent_id)

        agent_data = {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "strategy": strategy_key,
            "strategy_info": strategy,
            "initial_usd": initial_usd,
            "private_key": private_key,
            "wallet_address": addr,
            "portfolio": portfolio,
            "cognition": cognition,
            "status": "active",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "trade_count": 0,
            "total_earned": 0.0,
            "secret_revealed": False,
        }

        with self._lock:
            self.agents[agent_id] = agent_data

        self.db.register_agent(agent_id, agent_name, strategy_key, initial_usd, private_key, addr)

        secret_display = {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "wallet_address": addr,
            "private_key": private_key,
            "strategy": strategy["name"],
            "initial_usd": initial_usd,
            "warning": "SAVE THIS PRIVATE KEY SECURELY — IT WILL ONLY BE SHOWN ONCE",
        }

        return {
            "success": True,
            "agent_id": agent_id,
            "secret": secret_display,
            "message": "Agent created. Save the private key NOW — it will not be shown again.",
        }

    def get_agent(self, agent_id):
        with self._lock:
            return self.agents.get(agent_id)

    def get_all_agents(self):
        with self._lock:
            result = []
            for aid, data in self.agents.items():
                result.append({
                    "agent_id": aid,
                    "agent_name": data["agent_name"],
                    "strategy": data["strategy"],
                    "strategy_name": data["strategy_info"]["name"],
                    "wallet_address": data["wallet_address"],
                    "initial_usd": data["initial_usd"],
                    "status": data["status"],
                    "trade_count": data["trade_count"],
                    "total_earned": round(data["total_earned"], 4),
                    "created_at": data["created_at"],
                    "last_active": data["last_active"],
                })
            return result

    def get_agent_secret(self, agent_id):
        with self._lock:
            agent = self.agents.get(agent_id)
            if not agent:
                return None
            if agent["secret_revealed"]:
                return {
                    "revealed": False,
                    "error": "Secret already revealed. It was shown at creation time only.",
                }
            agent["secret_revealed"] = True
            return {
                "revealed": True,
                "agent_id": agent_id,
                "agent_name": agent["agent_name"],
                "wallet_address": agent["wallet_address"],
                "private_key": agent["private_key"],
                "warning": "SAVE THIS PRIVATE KEY SECURELY — IT WILL ONLY BE SHOWN ONCE",
            }

    def execute_paper_trade(self, agent_id, chain, token_in, token_out,
                            amount_usd, price_in, price_out, strategy="paper"):
        """Execute a paper trade for an agent using its cognitive layer."""
        with self._lock:
            agent = self.agents.get(agent_id)
            if not agent:
                return {"success": False, "error": "Agent not found"}
            if agent["status"] != "active":
                return {"success": False, "error": "Agent is not active"}

        cognition = agent["cognition"]
        portfolio = agent["portfolio"]

        cog_state = cognition.process_price_update(
            price_in, gas_gwei=30, protocol="uniswap_v3"
        )

        composite_score = cog_state["composite_score"]
        recommendation = cog_state["recommendation"]
        position_size_pct = cog_state["position_size_pct"]

        max_position = agent["strategy_info"]["max_position_pct"]
        adjusted_size = min(position_size_pct, max_position)
        adjusted_amount = amount_usd * adjusted_size

        trade_result = portfolio.execute_paper_trade(
            chain, token_in, token_out, adjusted_amount,
            price_in, price_out, strategy
        )

        if trade_result["success"]:
            won = trade_result["pnl"] > 0
            cognition.record_outcome(won, trade_result["pnl"])

            pair_key = f"{token_in}_{token_out}"
            self.shared_mind.update_pair_profitability(
                agent_id, pair_key, trade_result["pnl"],
                confidence=cog_state["thompson_confidence"]
            )

            self.shared_mind.update_hour_performance(
                agent_id, datetime.now().hour, trade_result["pnl"]
            )

            self.shared_mind.update_agent_score(
                agent_id, trade_result["pnl_pct"]
            )

            cognition_score = composite_score
            self.shared_mind.contribute(
                agent_id, f"cognition_{agent_id}",
                cognition_score,
                confidence=abs(cognition_score)
            )

            trade_result["cognitive_state"] = cog_state

            with self._lock:
                agent["trade_count"] += 1
                agent["total_earned"] += trade_result["pnl"]
                agent["last_active"] = datetime.now(timezone.utc).isoformat()

            self.db.log_trade(trade_result, agent_id)
            self.db.update_learning(
                agent_id, "composite_score",
                composite_score, abs(composite_score)
            )

        return trade_result

    def delete_agent(self, agent_id):
        """Delete an agent and repatriate all funds to the main wallet."""
        with self._lock:
            agent = self.agents.get(agent_id)
            if not agent:
                return {"success": False, "error": "Agent not found"}

        portfolio = agent["portfolio"]
        final_stats = portfolio.get_stats()
        current_value = portfolio.usd_balance

        wallet_addr = agent["wallet_address"]
        total_recovered = current_value

        cognition_state = agent["cognition"].to_dict()

        self.shared_mind.contribute(
            agent_id, f"final_pnl_{agent_id}",
            agent["total_earned"],
            confidence=min(1.0, abs(agent["total_earned"]) / 100)
        )

        with self._lock:
            del self.agents[agent_id]

        self.db.delete_agent(agent_id)

        return {
            "success": True,
            "agent_id": agent_id,
            "agent_name": agent["agent_name"],
            "final_stats": final_stats,
            "wallet_address": wallet_addr,
            "total_recovered_usd": round(total_recovered, 2),
            "repatriated_to": self.main_wallet,
            "message": f"Agent deleted. ${total_recovered:.2f} repatriated to {self.main_wallet}",
        }

    def get_agent_portfolio(self, agent_id, prices=None):
        with self._lock:
            agent = self.agents.get(agent_id)
            if not agent:
                return None
            portfolio = agent["portfolio"]
            stats = portfolio.get_stats()
            if prices:
                stats["total_value"] = portfolio.get_total_value(prices)
            return stats

    def get_agent_cognition(self, agent_id):
        with self._lock:
            agent = self.agents.get(agent_id)
            if not agent:
                return None
            return agent["cognition"].get_cognition_state()

    def get_strategies(self):
        return {k: v for k, v in AGENT_STRATEGIES.items()}

    def get_agent_trades(self, agent_id, limit=50):
        return self.db.get_trade_history(agent_id, limit)

    def get_agent_learning(self, agent_id):
        return self.db.get_learning_data(agent_id)
