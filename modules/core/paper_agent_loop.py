#!/usr/bin/env python3
"""
JDL.X Paper Trading Agent Loop v1.0
Background thread that autonomously:
1. Scans all chains for arbitrage opportunities
2. Executes paper trades using cognitive layer decisions
3. Learns from outcomes (updates Thompson, Kalman, Bayesian, CMA-ES)
4. Contributes insights to Shared Mind
5. Self-improves over time via reinforcement learning
"""

import time
import threading
import math
from datetime import datetime, timezone

class PaperTradingAgentLoop:
    """
    Autonomous paper trading loop for a single agent.
    Runs as a background thread, makes cognitive decisions,
    executes paper trades, and learns from outcomes.
    """

    def __init__(self, agent_id, agent_manager, shared_mind, trade_logger,
                 scan_interval=30, max_trades_per_cycle=5):
        self.agent_id = agent_id
        self.manager = agent_manager
        self.shared_mind = shared_mind
        self.logger = trade_logger
        self.scan_interval = scan_interval
        self.max_trades = max_trades_per_cycle

        self.running = False
        self.thread = None
        self.stop_event = threading.Event()
        self.cycle_count = 0
        self.learning_rate = 0.05
        self._lock = threading.Lock()

        self.performance_history = []
        self.confidence_history = []

    def _get_agent_data(self):
        """Get agent from manager."""
        agents = self.manager.get_all_agents()
        for a in agents:
            if a["agent_id"] == self.agent_id:
                return a
        return None

    def _get_cognition(self):
        """Get cognitive state."""
        return self.manager.get_agent_cognition(self.agent_id)

    def _execute_trade(self, chain, token_in, token_out, amount_usd, price_in, price_out):
        """Execute a paper trade via the agent manager."""
        return self.manager.execute_paper_trade(
            self.agent_id, chain, token_in, token_out,
            amount_usd, price_in, price_out, "autonomous"
        )

    def _scan_and_trade(self):
        """One cycle: scan opportunities, make decisions, execute trades."""
        from ui.mainnet_api_server import (
            scan_flash_opportunities, get_real_price,
            MAINNET_RPCS
        )

        cognition = self._get_cognition()
        if not cognition:
            return {"trades": 0, "error": "No cognition state"}

        confidence = cognition.get("composite_score", 0)
        recommendation = cognition.get("recommendation", "HOLD")

        total_trades = 0
        total_pnl = 0.0

        chains_to_scan = ["arbitrum", "optimism", "base"]
        for chain in chains_to_scan:
            if self.stop_event.is_set():
                break

            try:
                result = scan_flash_opportunities(chain)
                if not result or not result.get("opportunities"):
                    continue

                opps = result["opportunities"][:self.max_trades]
                for opp in opps:
                    if self.stop_event.is_set():
                        break
                    if not opp.get("viable"):
                        continue

                    route = opp.get("route", "")
                    parts = route.split("→")
                    if len(parts) < 2:
                        continue

                    token_in = parts[0].strip()
                    token_out = parts[1].strip() if len(parts) > 1 else parts[0].strip()

                    price_in = get_real_price(token_in, chain) or 1.0
                    price_out = get_real_price(token_out, chain) or (
                        get_real_price("WETH", chain) or 2200.0
                    )

                    amount_usd = 1000 * (confidence + 0.5)

                    trade_result = self._execute_trade(
                        chain, token_in, token_out,
                        amount_usd, price_in, price_out
                    )

                    if trade_result.get("success"):
                        total_trades += 1
                        pnl = trade_result.get("pnl", 0)
                        total_pnl += pnl

                        self.shared_mind.contribute(
                            self.agent_id,
                            f"trade_pnl_{chain}",
                            pnl,
                            confidence=abs(confidence)
                        )

            except Exception as e:
                from ui.mainnet_api_server import log
                log("ERROR", f"Scan error on {chain}: {str(e)[:80]}")

        return {
            "trades": total_trades,
            "total_pnl": round(total_pnl, 4),
            "cycle": self.cycle_count,
        }

    def _learning_update(self, cycle_result):
        """Update learning based on cycle results."""
        trades = cycle_result.get("trades", 0)
        pnl = cycle_result.get("total_pnl", 0)

        self.performance_history.append({
            "cycle": self.cycle_count,
            "pnl": pnl,
            "trades": trades,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        self.performance_history = self.performance_history[-100:]

        if len(self.performance_history) >= 5:
            recent = self.performance_history[-5:]
            avg_pnl = sum(p["pnl"] for p in recent) / len(recent)
            win_rate = sum(1 for p in recent if p["pnl"] > 0) / len(recent)

            self.confidence_history.append(win_rate)
            self.confidence_history = self.confidence_history[-20:]

            if win_rate > 0.6:
                self.learning_rate = min(0.15, self.learning_rate * 1.05)
            elif win_rate < 0.4:
                self.learning_rate = max(0.01, self.learning_rate * 0.95)

            self.shared_mind.contribute(
                self.agent_id,
                f"win_rate",
                win_rate,
                confidence=min(1.0, win_rate + 0.3)
            )

            self.shared_mind.update_hour_performance(
                self.agent_id,
                datetime.now().hour,
                avg_pnl
            )

    def run(self):
        """Main loop — runs in background thread."""
        from ui.mainnet_api_server import log

        log("INFO", f"Paper agent {self.agent_id}: started autonomous loop")

        while not self.stop_event.is_set():
            self.cycle_count += 1
            cycle_start = time.time()

            try:
                result = self._scan_and_trade()
                self._learning_update(result)

                log("INFO", f"Cycle {self.cycle_count}: "
                    f"{result.get('trades', 0)} trades, "
                    f"P&L: ${result.get('total_pnl', 0):.2f}")

            except Exception as e:
                log("ERROR", f"Cycle {self.cycle_count} error: {str(e)[:80]}")

            elapsed = time.time() - cycle_start
            sleep_time = max(0, self.scan_interval - elapsed)

            if sleep_time > 0:
                self.stop_event.wait(sleep_time)

        log("INFO", f"Paper agent {self.agent_id}: stopped")

    def start(self):
        """Start the autonomous loop."""
        if self.running:
            return False
        self.stop_event.clear()
        self.thread = threading.Thread(
            target=self.run,
            daemon=True,
            name=f"paper-agent-{self.agent_id[:8]}"
        )
        self.running = True
        self.thread.start()
        return True

    def stop(self):
        """Stop the autonomous loop."""
        self.stop_event.set()
        self.running = False
        if self.thread:
            self.thread.join(timeout=10)
        return True

    def get_stats(self):
        """Get loop statistics."""
        with self._lock:
            recent_pnl = sum(p["pnl"] for p in self.performance_history[-10:]) if self.performance_history else 0
            return {
                "agent_id": self.agent_id,
                "running": self.running,
                "cycle_count": self.cycle_count,
                "learning_rate": round(self.learning_rate, 4),
                "recent_pnl": round(recent_pnl, 4),
                "avg_confidence": round(
                    sum(self.confidence_history) / len(self.confidence_history), 4
                ) if self.confidence_history else 0,
                "recent_trades": sum(p["trades"] for p in self.performance_history[-10:]) if self.performance_history else 0,
            }
