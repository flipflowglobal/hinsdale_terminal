#!/usr/bin/env python3
"""
JDL.X Paper Trading Engine v1.0
Simulated trading with real on-chain data.
Logs all trades, tracks P&L, learns from history via ML engines.
"""

import os
import math
import json
import time
import sqlite3
import hashlib
import threading
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

try:
    import numpy as np
except ImportError:
    np = None

# ============================================================
# PAPER TRADING PORTFOLIO
# ============================================================

class PaperPortfolio:
    """Simulated portfolio tracking USD value and token balances."""

    def __init__(self, initial_usd=10000.0, owner="system"):
        self.initial_usd = initial_usd
        self.owner = owner
        self.usd_balance = initial_usd
        self.token_balances = {}
        self.total_pnl = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_volume = 0.0
        self.sharpe_numerator = 0.0
        self.sharpe_count = 0
        self._lock = threading.Lock()

    def get_total_value(self, prices):
        val = self.usd_balance
        for sym, bal in self.token_balances.items():
            p = prices.get(sym, 0)
            val += bal * p
        return val

    def execute_buy(self, token, amount_usd, price, fee_pct=0.003):
        with self._lock:
            if amount_usd > self.usd_balance:
                return {"success": False, "error": "Insufficient USD"}
            fee = amount_usd * fee_pct
            net = amount_usd - fee
            tokens = net / price if price > 0 else 0
            self.usd_balance -= amount_usd
            self.token_balances[token] = self.token_balances.get(token, 0) + tokens
            return {"success": True, "tokens": tokens, "fee": fee, "price": price}

    def execute_sell(self, token, amount_usd, price, fee_pct=0.003):
        with self._lock:
            current = self.token_balances.get(token, 0)
            needed = amount_usd / price if price > 0 else 0
            if needed > current:
                return {"success": False, "error": f"Insufficient {token}"}
            self.token_balances[token] = current - needed
            gross = amount_usd
            fee = gross * fee_pct
            net = gross - fee
            self.usd_balance += net
            return {"success": True, "usd_received": net, "fee": fee, "price": price}

    def execute_paper_trade(self, chain, token_in, token_out, amount_usd,
                            price_in, price_out, strategy="arbitrage"):
        with self._lock:
            if amount_usd > self.usd_balance:
                return {"success": False, "error": "Insufficient USD"}

            fee_pct = 0.003
            buy_fee = amount_usd * fee_pct
            tokens_in = (amount_usd - buy_fee) / price_in

            sell_fee = (tokens_in * price_out) * fee_pct
            usd_out = tokens_in * price_out - sell_fee

            pnl = usd_out - amount_usd
            self.usd_balance -= amount_usd
            self.usd_balance += usd_out
            self.total_pnl += pnl
            self.total_trades += 1
            self.total_volume += amount_usd
            if pnl > 0:
                self.winning_trades += 1
            else:
                self.losing_trades += 1

            if self.sharpe_count > 0:
                mean_ret = self.sharpe_numerator / self.sharpe_count
            else:
                mean_ret = 0
            self.sharpe_numerator += (pnl - mean_ret) ** 2
            self.sharpe_count += 1

            return {
                "success": True,
                "chain": chain,
                "token_in": token_in,
                "token_out": token_out,
                "amount_usd": amount_usd,
                "price_in": price_in,
                "price_out": price_out,
                "tokens_exchanged": tokens_in,
                "usd_out": usd_out,
                "pnl": pnl,
                "pnl_pct": (pnl / amount_usd) * 100 if amount_usd > 0 else 0,
                "buy_fee": buy_fee,
                "sell_fee": sell_fee,
                "strategy": strategy,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def get_stats(self):
        with self._lock:
            win_rate = self.winning_trades / self.total_trades if self.total_trades > 0 else 0
            if self.sharpe_count > 1:
                variance = self.sharpe_numerator / (self.sharpe_count - 1)
                std = math.sqrt(variance) if variance > 0 else 0
                mean_pnl = self.total_pnl / self.sharpe_count
                sharpe = (mean_pnl / std) if std > 0 else 0
            else:
                sharpe = 0

            return {
                "initial_usd": self.initial_usd,
                "current_usd": self.usd_balance,
                "total_pnl": round(self.total_pnl, 4),
                "total_pnl_pct": round((self.total_pnl / self.initial_usd) * 100, 4),
                "total_trades": self.total_trades,
                "winning_trades": self.winning_trades,
                "losing_trades": self.losing_trades,
                "win_rate": round(win_rate, 4),
                "total_volume": round(self.total_volume, 4),
                "sharpe_ratio": round(sharpe, 4),
                "avg_pnl_per_trade": round(self.total_pnl / self.total_trades, 4) if self.total_trades > 0 else 0,
                "token_balances": dict(self.token_balances),
            }

# ============================================================
# PAPER TRADE LOGGER (persistent)
# ============================================================

class PaperTradeLogger:
    """Persistent storage for paper trade history and learning data."""

    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        con = sqlite3.connect(self.db_path)
        con.executescript("""
            CREATE TABLE IF NOT EXISTS paper_trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT, chain TEXT, token_in TEXT, token_out TEXT,
                amount_usd REAL, price_in REAL, price_out REAL,
                pnl REAL, pnl_pct REAL, strategy TEXT,
                gas_gwei REAL, block_number INTEGER,
                confidence REAL, thompson_sample REAL,
                kalman_estimate REAL, cma_score REAL,
                success INTEGER, timestamp TEXT
            );
            CREATE TABLE IF NOT EXISTS paper_agents (
                agent_id TEXT PRIMARY KEY,
                agent_name TEXT, strategy TEXT, initial_usd REAL,
                private_key TEXT, wallet_address TEXT,
                total_pnl REAL, total_trades INTEGER,
                win_rate REAL, sharpe_ratio REAL,
                status TEXT, created_at TEXT,
                last_active TEXT, cognition_version INTEGER DEFAULT 1,
                total_earned REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS agent_learning (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT, feature TEXT, value REAL,
                weight REAL, updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS shared_mind (
                key TEXT PRIMARY KEY,
                value REAL, contributor_count INTEGER DEFAULT 0,
                confidence REAL DEFAULT 0, last_updated TEXT
            );
            CREATE TABLE IF NOT EXISTS agent_wallets (
                agent_id TEXT PRIMARY KEY,
                private_key TEXT, address TEXT,
                balance_native REAL DEFAULT 0,
                balances_json TEXT DEFAULT '{}',
                created_at TEXT, revealed INTEGER DEFAULT 0
            );
        """)
        con.commit()
        con.close()

    def log_trade(self, trade, agent_id="system"):
        con = sqlite3.connect(self.db_path)
        con.execute("""
            INSERT INTO paper_trades
            (agent_id,chain,token_in,token_out,amount_usd,price_in,price_out,
             pnl,pnl_pct,strategy,gas_gwei,block_number,confidence,
             thompson_sample,kalman_estimate,cma_score,success,timestamp)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            agent_id, trade.get("chain", ""), trade.get("token_in", ""),
            trade.get("token_out", ""), trade.get("amount_usd", 0),
            trade.get("price_in", 0), trade.get("price_out", 0),
            trade.get("pnl", 0), trade.get("pnl_pct", 0),
            trade.get("strategy", ""), trade.get("gas_gwei", 0),
            trade.get("block_number", 0), trade.get("confidence", 0),
            trade.get("thompson_sample", 0), trade.get("kalman_estimate", 0),
            trade.get("cma_score", 0), 1,
            trade.get("timestamp", datetime.now(timezone.utc).isoformat()),
        ))
        con.commit()
        con.close()

    def get_trade_history(self, agent_id=None, limit=100):
        con = sqlite3.connect(self.db_path)
        if agent_id:
            rows = con.execute(
                "SELECT * FROM paper_trades WHERE agent_id=? ORDER BY id DESC LIMIT ?",
                (agent_id, limit)
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM paper_trades ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        con.close()
        trades = []
        for r in rows:
            trades.append({
                "id": r[0], "agent_id": r[1], "chain": r[2],
                "token_in": r[3], "token_out": r[4], "amount_usd": r[5],
                "price_in": r[6], "price_out": r[7], "pnl": r[8],
                "pnl_pct": r[9], "strategy": r[10], "gas_gwei": r[11],
                "block_number": r[12], "confidence": r[13],
                "thompson_sample": r[14], "kalman_estimate": r[15],
                "cma_score": r[16], "success": bool(r[17]), "timestamp": r[18],
            })
        return trades

    def get_agent_stats(self, agent_id):
        con = sqlite3.connect(self.db_path)
        rows = con.execute("""
            SELECT COUNT(*) as total,
                   COALESCE(SUM(pnl),0) as total_pnl,
                   COALESCE(SUM(CASE WHEN pnl>0 THEN 1 ELSE 0 END),0) as wins,
                   COALESCE(AVG(pnl),0) as avg_pnl,
                   COALESCE(SUM(amount_usd),0) as total_volume
            FROM paper_trades WHERE agent_id=?
        """, (agent_id,)).fetchone()
        con.close()
        if rows:
            total, pnl, wins, avg_pnl, vol = rows
            return {
                "total_trades": total,
                "total_pnl": round(pnl, 4),
                "winning_trades": wins,
                "losing_trades": total - wins,
                "win_rate": round(wins / total, 4) if total > 0 else 0,
                "avg_pnl": round(avg_pnl, 4),
                "total_volume": round(vol, 4),
            }
        return {"total_trades": 0, "total_pnl": 0, "win_rate": 0}

    def register_agent(self, agent_id, agent_name, strategy, initial_usd,
                       private_key, wallet_address):
        con = sqlite3.connect(self.db_path)
        con.execute("""
            INSERT OR REPLACE INTO paper_agents
            (agent_id,agent_name,strategy,initial_usd,private_key,wallet_address,
             total_pnl,total_trades,win_rate,sharpe_ratio,status,created_at,last_active)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            agent_id, agent_name, strategy, initial_usd,
            private_key, wallet_address, 0, 0, 0, 0,
            "active", datetime.now(timezone.utc).isoformat(),
            datetime.now(timezone.utc).isoformat(),
        ))
        con.commit()
        con.close()

    def get_agents(self):
        con = sqlite3.connect(self.db_path)
        rows = con.execute(
            "SELECT agent_id,agent_name,strategy,initial_usd,wallet_address,"
            "total_pnl,total_trades,win_rate,sharpe_ratio,status,created_at,last_active,"
            "total_earned FROM paper_agents ORDER BY created_at DESC"
        ).fetchall()
        con.close()
        agents = []
        for r in rows:
            agents.append({
                "agent_id": r[0], "agent_name": r[1], "strategy": r[2],
                "initial_usd": r[3], "wallet_address": r[4],
                "total_pnl": r[5], "total_trades": r[6],
                "win_rate": r[7], "sharpe_ratio": r[8],
                "status": r[9], "created_at": r[10],
                "last_active": r[11], "total_earned": r[12],
            })
        return agents

    def get_agent_secret(self, agent_id):
        con = sqlite3.connect(self.db_path)
        row = con.execute(
            "SELECT private_key,address FROM agent_wallets WHERE agent_id=?",
            (agent_id,)
        ).fetchone()
        con.close()
        if row:
            return {"private_key": row[0], "address": row[1]}
        return None

    def delete_agent(self, agent_id):
        con = sqlite3.connect(self.db_path)
        con.execute("DELETE FROM paper_agents WHERE agent_id=?", (agent_id,))
        con.execute("DELETE FROM agent_wallets WHERE agent_id=?", (agent_id,))
        con.execute("DELETE FROM agent_learning WHERE agent_id=?", (agent_id,))
        con.commit()
        con.close()

    def get_learning_data(self, agent_id):
        con = sqlite3.connect(self.db_path)
        rows = con.execute(
            "SELECT feature,value,weight,updated_at FROM agent_learning WHERE agent_id=? ORDER BY weight DESC",
            (agent_id,)
        ).fetchall()
        con.close()
        return [{"feature": r[0], "value": r[1], "weight": r[2], "updated_at": r[3]} for r in rows]

    def update_learning(self, agent_id, feature, value, weight):
        con = sqlite3.connect(self.db_path)
        con.execute("""
            INSERT OR REPLACE INTO agent_learning (agent_id,feature,value,weight,updated_at)
            VALUES (?,?,?,?,?)
        """, (agent_id, feature, value, weight, datetime.now(timezone.utc).isoformat()))
        con.commit()
        con.close()

    def get_shared_mind(self):
        con = sqlite3.connect(self.db_path)
        rows = con.execute(
            "SELECT key,value,contributor_count,confidence,last_updated FROM shared_mind ORDER BY confidence DESC"
        ).fetchall()
        con.close()
        return [{"key": r[0], "value": r[1], "contributor_count": r[2],
                 "confidence": r[3], "last_updated": r[4]} for r in rows]

    def update_shared_mind(self, key, value, confidence=0.5):
        con = sqlite3.connect(self.db_path)
        existing = con.execute(
            "SELECT value,contributor_count FROM shared_mind WHERE key=?",
            (key,)
        ).fetchone()
        if existing:
            old_val, count = existing
            new_val = (old_val * count + value) / (count + 1)
            new_conf = min(1.0, confidence + count * 0.1)
            con.execute(
                "UPDATE shared_mind SET value=?,contributor_count=?,confidence=?,last_updated=? WHERE key=?",
                (round(new_val, 6), count + 1, round(new_conf, 4),
                 datetime.now(timezone.utc).isoformat(), key)
            )
        else:
            con.execute(
                "INSERT INTO shared_mind (key,value,contributor_count,confidence,last_updated) VALUES (?,?,?,?,?)",
                (key, value, 1, round(confidence, 4),
                 datetime.now(timezone.utc).isoformat())
            )
        con.commit()
        con.close()
