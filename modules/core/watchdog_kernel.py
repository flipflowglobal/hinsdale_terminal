#!/usr/bin/env python3
"""
JDL.X Watchdog Kernel v1.0
Module registry, heartbeat monitor, and self-healing orchestrator.
Monitors all system modules and auto-restarts failed components.
"""

import os
import sys
import time
import json
import threading
import subprocess
import importlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from enum import Enum

# ============================================================
# MODULE STATES
# ============================================================

class ModuleState(Enum):
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    RECOVERING = "recovering"
    STOPPED = "stopped"

# ============================================================
# WATCHDOG AGENT (one per module)
# ============================================================

class WatchdogAgent:
    """Monitors a single module: heartbeat, health check, auto-restart."""

    def __init__(self, name, check_fn, restart_fn=None, heartbeat_interval=5,
                 max_restarts=5, restart_cooldown=30):
        self.name = name
        self.check_fn = check_fn       # () -> (state, detail)
        self.restart_fn = restart_fn   # () -> bool (restart attempt)
        self.heartbeat_interval = heartbeat_interval
        self.max_restarts = max_restarts
        self.restart_cooldown = restart_cooldown

        self.state = ModuleState.UNKNOWN
        self.detail = "Initializing"
        self.heartbeat_ts = 0
        self.last_check_ts = 0
        self.last_restart_ts = 0
        self.restart_count = 0
        self.total_failures = 0
        self.total_uptime = 0
        self.started_at = time.time()
        self._healthy_since = time.time()
        self._thread = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self.events = []               # Recent events log

    def _log_event(self, level, msg):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "msg": msg,
            "module": self.name,
        }
        self.events.insert(0, entry)
        self.events = self.events[:50]

    def heartbeat(self):
        """Record a heartbeat."""
        with self._lock:
            self.heartbeat_ts = time.time()
            if self.state != ModuleState.HEALTHY:
                self.state = ModuleState.HEALTHY
                self._healthy_since = time.time()
                self._log_event("INFO", "Heartbeat received — healthy")

    def check(self):
        """Run health check for this module."""
        now = time.time()
        self.last_check_ts = now
        try:
            state, detail = self.check_fn()
        except Exception as e:
            state = ModuleState.FAILED
            detail = f"Check error: {str(e)}"

        prev_state = self.state
        self.state = state
        self.detail = detail

        if state == ModuleState.HEALTHY:
            self._healthy_since = now
        elif state in (ModuleState.FAILED, ModuleState.DEGRADED):
            self.total_failures += 1
            self._log_event("ERROR", f"State changed: {prev_state.value} -> {state.value}: {detail}")

        if state != prev_state:
            self._log_event("WARN", f"State transition: {prev_state.value} -> {state.value}")

        return state, detail

    def restart(self):
        """Attempt to restart the module."""
        if self.restart_count >= self.max_restarts:
            self._log_event("ERROR", f"Max restarts ({self.max_restarts}) reached — giving up")
            self.state = ModuleState.FAILED
            self.detail = "Max restart attempts exceeded"
            return False

        now = time.time()
        if now - self.last_restart_ts < self.restart_cooldown:
            remaining = self.restart_cooldown - (now - self.last_restart_ts)
            self._log_event("WARN", f"Restart cooldown — {remaining:.0f}s remaining")
            return False

        self.state = ModuleState.RECOVERING
        self.detail = f"Restarting (attempt {self.restart_count + 1}/{self.max_restarts})"
        self._log_event("INFO", f"Attempting restart #{self.restart_count + 1}")

        try:
            if self.restart_fn:
                success = self.restart_fn()
            else:
                success = False
        except Exception as e:
            success = False
            self._log_event("ERROR", f"Restart error: {str(e)}")

        self.restart_count += 1
        self.last_restart_ts = time.time()

        if success:
            self.state = ModuleState.HEALTHY
            self.detail = "Restarted successfully"
            self._healthy_since = time.time()
            self._log_event("SUCCESS", "Restart succeeded")
        else:
            self.state = ModuleState.FAILED
            self.detail = f"Restart attempt {self.restart_count} failed"
            self._log_event("ERROR", f"Restart failed (attempt {self.restart_count})")

        return success

    def uptime(self):
        if self.state == ModuleState.HEALTHY:
            return time.time() - self._healthy_since
        return 0

    def to_dict(self):
        with self._lock:
            return {
                "name": self.name,
                "state": self.state.value,
                "detail": self.detail,
                "heartbeat_ts": self.heartbeat_ts,
                "last_check_ts": self.last_check_ts,
                "last_restart_ts": self.last_restart_ts,
                "restart_count": self.restart_count,
                "max_restarts": self.max_restarts,
                "restart_cooldown": self.restart_cooldown,
                "total_failures": self.total_failures,
                "uptime_sec": round(self.uptime(), 1),
                "started_at": datetime.fromtimestamp(self.started_at, tz=timezone.utc).isoformat(),
                "events": self.events[:10],
            }

    def monitor_loop(self):
        """Main monitoring loop — runs in its own thread."""
        self._log_event("INFO", f"Watchdog agent started for '{self.name}'")
        while not self._stop_event.is_set():
            state, detail = self.check()

            if state in (ModuleState.FAILED, ModuleState.UNKNOWN):
                self.restart()

            self._stop_event.wait(self.heartbeat_interval)

        self._log_event("INFO", f"Watchdog agent stopped for '{self.name}'")

    def start(self):
        """Start monitoring in a background thread."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self.monitor_loop, daemon=True, name=f"watchdog-{self.name}")
        self._thread.start()

    def stop(self):
        """Stop monitoring."""
        self._stop_event.set()
        self.state = ModuleState.STOPPED
        if self._thread:
            self._thread.join(timeout=10)

# ============================================================
# WATCHDOG KERNEL (orchestrator)
# ============================================================

class WatchdogKernel:
    """Central orchestrator for all watchdog agents."""

    def __init__(self, db_path=None):
        self.agents = {}
        self._lock = threading.Lock()
        self.started_at = time.time()
        self.total_restarts = 0
        self.total_recoveries = 0
        self.events = []
        self._orchestrator_thread = None
        self._orchestrator_stop = threading.Event()
        self.db_path = db_path

    def register_agent(self, agent):
        """Register a watchdog agent for a module."""
        with self._lock:
            self.agents[agent.name] = agent
            self._log_event("INFO", f"Registered watchdog agent: {agent.name}")

    def unregister_agent(self, name):
        """Remove a watchdog agent."""
        with self._lock:
            if name in self.agents:
                self.agents[name].stop()
                del self.agents[name]
                self._log_event("INFO", f"Unregistered watchdog agent: {name}")

    def _log_event(self, level, msg):
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "msg": msg,
        }
        self.events.insert(0, entry)
        self.events = self.events[:100]

    def get_all_statuses(self):
        """Get status of all registered agents."""
        with self._lock:
            return {name: agent.to_dict() for name, agent in self.agents.items()}

    def get_summary(self):
        """Get kernel summary."""
        states = {}
        with self._lock:
            for name, agent in self.agents.items():
                s = agent.state.value
                states[s] = states.get(s, 0) + 1

        healthy = states.get("healthy", 0)
        total = len(self.agents)
        overall = "healthy" if healthy == total else (
            "degraded" if healthy > total / 2 else "critical"
        )

        return {
            "overall": overall,
            "total_modules": total,
            "healthy": healthy,
            "degraded": states.get("degraded", 0),
            "failed": states.get("failed", 0),
            "recovering": states.get("recovering", 0),
            "stopped": states.get("stopped", 0),
            "unknown": states.get("unknown", 0),
            "total_restarts": self.total_restarts,
            "total_recoveries": self.total_recoveries,
            "uptime_sec": round(time.time() - self.started_at, 1),
            "started_at": datetime.fromtimestamp(self.started_at, tz=timezone.utc).isoformat(),
            "kernel_version": "1.0.0",
        }

    def get_events(self, limit=50):
        """Get recent kernel events."""
        return self.events[:limit]

    def force_restart(self, name):
        """Force restart a specific module."""
        with self._lock:
            if name not in self.agents:
                return {"success": False, "error": f"Unknown module: {name}"}
            agent = self.agents[name]
            agent.restart_count = 0
            success = agent.restart()
            if success:
                self.total_restarts += 1
                self.total_recoveries += 1
            return {"success": success, "module": name, "state": agent.state.value}

    def orchestrator_loop(self):
        """Background loop: aggregate stats, log, persist to DB."""
        while not self._orchestrator_stop.is_set():
            summary = self.get_summary()
            if summary["overall"] != "healthy":
                self._log_event("WARN", f"Kernel status: {summary['overall']} "
                              f"({summary['healthy']}/{summary['total_modules']} healthy)")
            self._orchestrator_stop.wait(10)

    def start(self):
        """Start all agents and the orchestrator."""
        self.started_at = time.time()
        for agent in self.agents.values():
            agent.start()
        self._orchestrator_thread = threading.Thread(
            target=self.orchestrator_loop, daemon=True, name="watchdog-orchestrator"
        )
        self._orchestrator_thread.start()
        self._log_event("SUCCESS", f"Watchdog kernel started — monitoring {len(self.agents)} modules")

    def stop(self):
        """Stop all agents and the orchestrator."""
        self._orchestrator_stop.set()
        for agent in self.agents.values():
            agent.stop()
        self._log_event("INFO", "Watchdog kernel stopped")

# ============================================================
# BUILTIN CHECK FUNCTIONS
# ============================================================

def check_api_server(base_url="http://127.0.0.1:5002"):
    """Check if the API server is responding."""
    try:
        import requests
        resp = requests.get(f"{base_url}/api/health", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            chains = data.get("chains_connected", 0)
            return (ModuleState.HEALTHY, f"API OK — {chains} chains connected")
        return (ModuleState.DEGRADED, f"API returned {resp.status_code}")
    except Exception as e:
        return (ModuleState.FAILED, f"API unreachable: {str(e)[:80]}")

def check_database(db_path):
    """Check if the database is accessible."""
    try:
        con = sqlite3.connect(db_path, timeout=5)
        con.execute("SELECT 1")
        tables = con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        con.close()
        return (ModuleState.HEALTHY, f"DB OK — {len(tables)} tables")
    except Exception as e:
        return (ModuleState.FAILED, f"DB error: {str(e)[:80]}")

def check_rpc_connections(rpcs):
    """Check RPC connections for all chains (parallel with per-chain timeout)."""
    try:
        from web3 import Web3
        live = 0
        total = len(rpcs)
        output = {}
        threads = []

        def _check_one(ch, url):
            try:
                w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 6}))
                if w3.is_connected():
                    bn = w3.eth.block_number
                    output[ch] = {"connected": True, "block": bn}
                else:
                    output[ch] = {"connected": False, "block": None}
            except:
                output[ch] = {"connected": False, "block": None}

        for chain, url in rpcs.items():
            t = threading.Thread(target=_check_one, args=(chain, url), daemon=True)
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=8)

        for chain in rpcs:
            if chain in output and output[chain]["connected"]:
                live += 1

        if live == total:
            return (ModuleState.HEALTHY, f"All {live}/{total} RPCs connected")
        elif live > total / 2:
            return (ModuleState.DEGRADED, f"{live}/{total} RPCs connected")
        else:
            return (ModuleState.FAILED, f"Only {live}/{total} RPCs connected")
    except Exception as e:
        return (ModuleState.FAILED, f"RPC check error: {str(e)[:80]}")

_price_feed_cache = {"price": None, "time": 0}
_PRICE_FEED_TTL = 60  # only check CoinGecko every 60s

def check_price_feed():
    """Check if price feed is working (cached to avoid CoinGecko rate limits)."""
    now = time.time()
    if now - _price_feed_cache["time"] < _PRICE_FEED_TTL and _price_feed_cache["price"] is not None:
        return (ModuleState.HEALTHY, f"Price feed OK — ETH ${_price_feed_cache['price']:,.0f}")
    try:
        import requests
        resp = requests.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={"ids": "ethereum", "vs_currencies": "usd"},
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            if "ethereum" in data and "usd" in data["ethereum"]:
                price = data["ethereum"]["usd"]
                _price_feed_cache["price"] = price
                _price_feed_cache["time"] = now
                return (ModuleState.HEALTHY, f"Price feed OK — ETH ${price:,.0f}")
        return (ModuleState.DEGRADED, "Price feed returned unexpected data")
    except Exception as e:
        return (ModuleState.FAILED, f"Price feed error: {str(e)[:80]}")

def check_agent_thread(agent_state_dict):
    """Check if the automated trading agent thread is alive."""
    try:
        running = agent_state_dict.get("running", False)
        thread = agent_state_dict.get("thread")
        stats = agent_state_dict.get("stats", {})

        if not running:
            return (ModuleState.STOPPED, "Agent not running")

        if thread and thread.is_alive():
            scans = stats.get("scans_completed", 0)
            return (ModuleState.HEALTHY, f"Agent alive — {scans} scans completed")
        elif running:
            return (ModuleState.FAILED, "Agent marked running but thread dead")
        else:
            return (ModuleState.STOPPED, "Agent stopped")
    except Exception as e:
        return (ModuleState.FAILED, f"Agent check error: {str(e)[:80]}")

# ============================================================
# FACTORY: Create standard watchdog setup for JDL.X
# ============================================================

def create_standard_watchdog(api_server=None, rpcs=None, db_path=None, agent_state=None):
    """Create a fully configured watchdog kernel for JDL.X."""

    kernel = WatchdogKernel(db_path=db_path)

    base_dir = Path(__file__).parent.parent
    db = db_path or (base_dir / "data" / "jdl_mainnet.db")

    # 1. API Server Watchdog
    api_url = "http://127.0.0.1:5002"
    api_agent = WatchdogAgent(
        name="api_server",
        check_fn=lambda: check_api_server(api_url),
        restart_fn=lambda: _restart_api_server(api_server),
        heartbeat_interval=10,
        max_restarts=10,
        restart_cooldown=15,
    )
    kernel.register_agent(api_agent)

    # 2. Database Watchdog
    db_agent = WatchdogAgent(
        name="database",
        check_fn=lambda: check_database(str(db)),
        restart_fn=None,  # Can't restart a file, just monitors
        heartbeat_interval=15,
        max_restarts=3,
        restart_cooldown=15,
    )
    kernel.register_agent(db_agent)

    # 3. RPC Connections Watchdog
    if rpcs:
        rpc_agent = WatchdogAgent(
            name="rpc_network",
            check_fn=lambda: check_rpc_connections(rpcs),
            restart_fn=None,  # RPCs are external, can't restart
            heartbeat_interval=12,
            max_restarts=3,
            restart_cooldown=15,
        )
        kernel.register_agent(rpc_agent)

    # 4. Price Feed Watchdog
    price_agent = WatchdogAgent(
        name="price_feed",
        check_fn=check_price_feed,
        restart_fn=None,
        heartbeat_interval=20,
        max_restarts=3,
        restart_cooldown=15,
    )
    kernel.register_agent(price_agent)

    # 5. Agent Thread Watchdog
    if agent_state is not None:
        agent_agent = WatchdogAgent(
            name="trading_agent",
            check_fn=lambda: check_agent_thread(agent_state),
            restart_fn=lambda: _restart_agent_thread(agent_state),
            heartbeat_interval=8,
            max_restarts=5,
            restart_cooldown=20,
        )
        kernel.register_agent(agent_agent)

    return kernel

def _restart_api_server(server_ref):
    """Restart the Flask API server."""
    if server_ref and hasattr(server_ref, "shutdown"):
        try:
            server_ref.shutdown()
            time.sleep(1)
            return True
        except:
            pass
    return False

def _restart_agent_thread(agent_state):
    """Restart the trading agent thread."""
    try:
        agent_state["stop_event"].set()
        thread = agent_state.get("thread")
        if thread:
            thread.join(timeout=5)
        agent_state["running"] = False
        agent_state["stop_event"].clear()
        return True
    except:
        return False
