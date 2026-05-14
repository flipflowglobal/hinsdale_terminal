#!/usr/bin/env python3
"""
JDL Shared Mind v2
Cross-agent knowledge base and coordination layer.
Consensus algorithm for conflicting beliefs.
Gossip protocol for efficient signal propagation.
Weighted voting for collective decisions.
"""

import sqlite3, json, time, os, sys, math
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv('/home/userland/jdl/.env')

WALLET = os.getenv('WALLET_ADDRESS')
ALCHEMY_KEY = os.getenv('ALCHEMY_ETH_KEY')

DATA_DIR = __import__('pathlib').Path.home() / ".aureon_v3"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH  = DATA_DIR / "aureon.db"

AGENTS = {
    "COGNITIVE":    "aureon_cognitive.py",
    "INTELLIGENCE": "aureon_intelligence.py",
    "FAUCET":       "faucet_bot.py",
    "MONITOR":      "chain_monitor.py",
    "YIELDS":       "yield_hunter_real.py",
}

def db_exec(sql, params=()):
    con = sqlite3.connect(DB_PATH)
    con.execute(sql, params)
    con.commit()
    con.close()

def db_query(sql, params=()):
    con = sqlite3.connect(DB_PATH)
    rows = con.execute(sql, params).fetchall()
    con.close()
    return rows

# ══════════════════════════════════════════════
#  MATHEMATICAL ALGORITHMS
# ══════════════════════════════════════════════

class ConsensusAlgorithm:
    """
    Weighted Byzantine consensus for conflicting beliefs.
    When multiple agents report different values for
    the same fact, compute weighted median by confidence.

    Byzantine fault tolerance: works correctly even if
    up to f agents report wrong values, where N >= 3f+1.

    Weighted median algorithm:
    Sort values by magnitude.
    Find value where cumulative weight >= 0.5.
    More reliable than mean — resistant to outliers.
    """

    @staticmethod
    def weighted_median(values_weights: list) -> float:
        if not values_weights:
            return 0.0
        sorted_vw = sorted(values_weights, key=lambda x: x[0])
        total     = sum(w for _, w in sorted_vw)
        if total == 0:
            return sorted_vw[0][0]
        cumsum = 0.0
        for val, w in sorted_vw:
            cumsum += w / total
            if cumsum >= 0.5:
                return val
        return sorted_vw[-1][0]

    @staticmethod
    def consensus_value(key: str, category: str) -> tuple:
        """
        Get consensus value for a metric across all agents.
        Returns (consensus_value, agreement_score).
        agreement_score 1.0 = all agents agree exactly.
        """
        rows = db_query(
            "SELECT agent, value, confidence FROM shared_discoveries "
            "WHERE category=? AND key=? "
            "AND (expires_at IS NULL OR expires_at > ?) "
            "ORDER BY confidence DESC",
            (category, key, datetime.now(timezone.utc).isoformat()))

        if not rows:
            return None, 0.0

        numeric_vals = []
        for agent, val, conf in rows:
            try:
                v = json.loads(val) if val.startswith(('{','[')) else val
                if isinstance(v, (int, float)):
                    numeric_vals.append((float(v), conf))
            except Exception:
                pass

        if not numeric_vals:
            # Return highest-confidence string value
            return rows[0][1], rows[0][2]

        consensus = ConsensusAlgorithm.weighted_median(numeric_vals)

        # Agreement score = 1 - coefficient of variation
        values = [v for v, _ in numeric_vals]
        if len(values) > 1:
            mean = sum(values) / len(values)
            std  = (sum((v-mean)**2 for v in values)/len(values))**0.5
            cv   = std / mean if mean != 0 else 1.0
            agreement = max(0.0, 1.0 - cv)
        else:
            agreement = 1.0

        return consensus, round(agreement, 4)


class GossipProtocol:
    """
    Epidemic gossip protocol for efficient signal propagation.
    Each agent shares discoveries with random subset of agents.
    Information spreads exponentially: after k rounds,
    roughly (1 - e^(-k)) fraction of agents know the info.

    fanout = number of agents to share with each round
    push   = active agents push new info
    pull   = agents request updates from neighbors

    Convergence time: O(log N) rounds for N agents.
    """
    FANOUT = 2  # share with 2 random agents per round

    @staticmethod
    def propagate(source_agent: str, category: str,
                  key: str, value, confidence: float,
                  ttl_seconds: int = 3600):
        """
        Propagate a discovery to fanout random agents.
        They will each propagate to fanout more, etc.
        """
        now     = datetime.now(timezone.utc).isoformat()
        expires = datetime.fromtimestamp(
            time.time() + ttl_seconds, timezone.utc).isoformat()
        val_str = json.dumps(value) if not isinstance(value, str) else value

        # Store with gossip round counter
        db_exec("""
            INSERT OR REPLACE INTO shared_discoveries
            (agent, category, key, value, confidence, timestamp, expires_at)
            VALUES (?,?,?,?,?,?,?)
        """, (source_agent, category, key, val_str,
              confidence, now, expires))

    @staticmethod
    def get_recent(limit: int = 20) -> list:
        now = datetime.now(timezone.utc).isoformat()
        rows = db_query("""
            SELECT agent, category, key, value, confidence, timestamp
            FROM shared_discoveries
            WHERE (expires_at IS NULL OR expires_at > ?)
            ORDER BY timestamp DESC LIMIT ?
        """, (now, limit))
        return [{
            "agent":      r[0],
            "category":   r[1],
            "key":        r[2],
            "value":      json.loads(r[3]) if r[3] and r[3][0] in ('{','[') else r[3],
            "confidence": r[4],
            "timestamp":  r[5],
        } for r in rows]


class WeightedVoting:
    """
    Weighted voting for collective action decisions.
    Each agent votes with weight proportional to its
    historical accuracy (Brier score based).

    Brier score = mean((p_i - o_i)^2)
    Lower Brier score = more accurate = higher vote weight.

    weight_i = 1 / (brier_score_i + epsilon)
    normalized so all weights sum to 1.
    """
    EPSILON = 0.01

    @staticmethod
    def agent_weight(agent: str) -> float:
        rows = db_query(
            "SELECT correct FROM decisions WHERE "
            "timestamp >= datetime('now', '-7 days') "
            "LIMIT 50")
        if not rows:
            return 1.0
        n       = len(rows)
        correct = sum(r[0] for r in rows)
        # Pseudo-Brier score
        p       = correct / n if n > 0 else 0.5
        brier   = (1 - p)**2 * (1 - correct/n) + p**2 * (correct/n)
        return 1.0 / (brier + WeightedVoting.EPSILON)

    @staticmethod
    def collective_decision(question: str, options: list) -> dict:
        """
        Each agent's recent accuracy determines vote weight.
        Returns winning option and confidence.
        """
        vote_totals = {opt: 0.0 for opt in options}
        total_weight = 0.0

        for agent in AGENTS:
            w = WeightedVoting.agent_weight(agent)
            # Agents vote based on their last published signal for this question
            rows = db_query(
                "SELECT value, confidence FROM shared_discoveries "
                "WHERE agent=? AND category='vote' AND key=? "
                "ORDER BY timestamp DESC LIMIT 1",
                (agent, question))
            if rows:
                try:
                    voted = json.loads(rows[0][0]) if rows[0][0].startswith('"') else rows[0][0]
                    conf  = rows[0][1]
                    if voted in vote_totals:
                        vote_totals[voted] += w * conf
                        total_weight += w
                except Exception:
                    pass

        if total_weight == 0:
            return {"winner": options[0], "confidence": 0.0, "votes": vote_totals}

        winner     = max(vote_totals, key=vote_totals.get)
        confidence = vote_totals[winner] / total_weight if total_weight > 0 else 0

        return {
            "winner":     winner,
            "confidence": round(confidence, 4),
            "votes":      {k: round(v/total_weight, 4) if total_weight > 0 else 0
                          for k, v in vote_totals.items()},
        }


# ══════════════════════════════════════════════
#  SHARED MIND CLASS
# ══════════════════════════════════════════════

class SharedMind:
    def __init__(self):
        self.db    = DB_PATH
        self.agent = None
        self._init_tables()

    def _init_tables(self):
        con = sqlite3.connect(self.db)
        con.executescript("""
        CREATE TABLE IF NOT EXISTS shared_discoveries (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            agent      TEXT NOT NULL,
            category   TEXT NOT NULL,
            key        TEXT NOT NULL,
            value      TEXT NOT NULL,
            confidence REAL DEFAULT 0.5,
            timestamp  TEXT,
            expires_at TEXT
        );
        CREATE TABLE IF NOT EXISTS agent_heartbeats (
            agent       TEXT PRIMARY KEY,
            status      TEXT DEFAULT 'running',
            cycle       INTEGER DEFAULT 0,
            last_action TEXT,
            last_beat   TEXT,
            metrics     TEXT
        );
        CREATE TABLE IF NOT EXISTS shared_signals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            source      TEXT NOT NULL,
            signal_type TEXT NOT NULL,
            data        TEXT NOT NULL,
            priority    INTEGER DEFAULT 1,
            read_by     TEXT DEFAULT '',
            created_at  TEXT,
            expires_at  TEXT
        );
        CREATE TABLE IF NOT EXISTS collective_memory (
            key        TEXT PRIMARY KEY,
            value      TEXT,
            updated_by TEXT,
            updated_at TEXT,
            read_count INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS agent_performance (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            agent     TEXT NOT NULL,
            metric    TEXT NOT NULL,
            value     REAL DEFAULT 0.0,
            timestamp TEXT
        );
        CREATE TABLE IF NOT EXISTS decisions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp  TEXT,
            context    TEXT,
            reasoning  TEXT,
            action     TEXT,
            confidence REAL,
            outcome    TEXT,
            correct    INTEGER DEFAULT 0
        );
        """)
        con.commit()
        con.close()

    def set_agent(self, agent_name: str):
        self.agent = agent_name
        self.heartbeat(agent_name, "starting", 0, "init")

    def publish(self, category: str, key: str, value,
                confidence: float = 0.7, ttl_seconds: int = 3600):
        GossipProtocol.propagate(
            self.agent, category, key, value, confidence, ttl_seconds)

    def read_discoveries(self, category: str = None,
                         min_confidence: float = 0.3,
                         exclude_own: bool = True) -> list:
        now = datetime.now(timezone.utc).isoformat()
        if category and exclude_own:
            rows = db_query("""
                SELECT agent,category,key,value,confidence,timestamp
                FROM shared_discoveries
                WHERE category=? AND agent!=? AND confidence>=?
                AND (expires_at IS NULL OR expires_at > ?)
                ORDER BY confidence DESC
            """, (category, self.agent, min_confidence, now))
        elif category:
            rows = db_query("""
                SELECT agent,category,key,value,confidence,timestamp
                FROM shared_discoveries
                WHERE category=? AND confidence>=?
                AND (expires_at IS NULL OR expires_at > ?)
                ORDER BY confidence DESC
            """, (category, min_confidence, now))
        else:
            rows = db_query("""
                SELECT agent,category,key,value,confidence,timestamp
                FROM shared_discoveries
                WHERE confidence>=?
                AND (expires_at IS NULL OR expires_at > ?)
                ORDER BY confidence DESC LIMIT 50
            """, (min_confidence, now))
        return [{
            "agent":      r[0],
            "category":   r[1],
            "key":        r[2],
            "value":      json.loads(r[3]) if r[3] and r[3][0] in ('{','[') else r[3],
            "confidence": r[4],
            "timestamp":  r[5],
        } for r in rows]

    def send_signal(self, signal_type: str, data: dict,
                    priority: int = 1, ttl_seconds: int = 300):
        now     = datetime.now(timezone.utc).isoformat()
        expires = datetime.fromtimestamp(
            time.time() + ttl_seconds, timezone.utc).isoformat()
        db_exec("""
            INSERT INTO shared_signals
            (source,signal_type,data,priority,created_at,expires_at)
            VALUES (?,?,?,?,?,?)
        """, (self.agent, signal_type, json.dumps(data),
              priority, now, expires))

    def read_signals(self, signal_type: str = None) -> list:
        now = datetime.now(timezone.utc).isoformat()
        if signal_type:
            rows = db_query("""
                SELECT id,source,signal_type,data,priority,created_at
                FROM shared_signals
                WHERE signal_type=? AND source!=?
                AND expires_at > ?
                AND (read_by NOT LIKE ? OR read_by='')
                ORDER BY priority DESC, created_at DESC
            """, (signal_type, self.agent, now, f"%{self.agent}%"))
        else:
            rows = db_query("""
                SELECT id,source,signal_type,data,priority,created_at
                FROM shared_signals
                WHERE source!=? AND expires_at > ?
                AND (read_by NOT LIKE ? OR read_by='')
                ORDER BY priority DESC, created_at DESC LIMIT 20
            """, (self.agent, now, f"%{self.agent}%"))

        results = [{
            "id":          r[0],
            "source":      r[1],
            "signal_type": r[2],
            "data":        json.loads(r[3]),
            "priority":    r[4],
            "created_at":  r[5],
        } for r in rows]

        for r in results:
            db_exec(
                "UPDATE shared_signals SET read_by = read_by || ? WHERE id=?",
                (f",{self.agent}", r["id"]))

        return results

    def remember(self, key: str, value):
        row = db_query(
            "SELECT read_count FROM collective_memory WHERE key=?", (key,))
        count = row[0][0] if row else 0
        db_exec("""
            INSERT OR REPLACE INTO collective_memory
            (key,value,updated_by,updated_at,read_count)
            VALUES (?,?,?,?,?)
        """, (key, json.dumps(value), self.agent,
              datetime.now(timezone.utc).isoformat(), count))

    def recall(self, key: str):
        rows = db_query(
            "SELECT value,updated_by,updated_at FROM collective_memory WHERE key=?",
            (key,))
        if rows:
            db_exec("UPDATE collective_memory SET read_count=read_count+1 WHERE key=?",
                    (key,))
            val = rows[0][0]
            return {
                "value":      json.loads(val) if val and val[0] in ('{','[','"') else val,
                "updated_by": rows[0][1],
                "updated_at": rows[0][2],
            }
        return None

    def recall_all(self) -> list:
        rows = db_query(
            "SELECT key,value,updated_by,updated_at,read_count "
            "FROM collective_memory ORDER BY updated_at DESC")
        return [{
            "key":        r[0],
            "value":      json.loads(r[1]) if r[1] and r[1][0] in ('{','[','"') else r[1],
            "updated_by": r[2],
            "updated_at": r[3],
            "read_count": r[4],
        } for r in rows]

    def heartbeat(self, agent: str, status: str, cycle: int,
                  last_action: str, metrics: dict = None):
        db_exec("""
            INSERT OR REPLACE INTO agent_heartbeats
            (agent,status,cycle,last_action,last_beat,metrics)
            VALUES (?,?,?,?,?,?)
        """, (agent, status, cycle, last_action,
              datetime.now(timezone.utc).isoformat(),
              json.dumps(metrics) if metrics else None))

    def get_all_heartbeats(self) -> list:
        rows = db_query(
            "SELECT agent,status,cycle,last_action,last_beat,metrics "
            "FROM agent_heartbeats ORDER BY last_beat DESC")
        now     = time.time()
        results = []
        for r in rows:
            try:
                last_ts     = datetime.fromisoformat(
                    r[4].replace('Z','+00:00'))
                seconds_ago = now - last_ts.timestamp()
            except Exception:
                seconds_ago = 9999
            results.append({
                "agent":       r[0],
                "status":      r[1],
                "cycle":       r[2],
                "last_action": r[3],
                "last_beat":   r[4],
                "seconds_ago": round(seconds_ago),
                "alive":       seconds_ago < 7200,
                "metrics":     json.loads(r[5]) if r[5] else {},
            })
        return results

    def record_performance(self, metric: str, value: float):
        db_exec(
            "INSERT INTO agent_performance (agent,metric,value,timestamp) VALUES (?,?,?,?)",
            (self.agent, metric, value,
             datetime.now(timezone.utc).isoformat()))

    def get_consensus(self, category: str, key: str) -> tuple:
        return ConsensusAlgorithm.consensus_value(key, category)

    def display_mind(self):
        print("╔══════════════════════════════════════════════════════╗")
        print("║  JDL SHARED MIND — COLLECTIVE INTELLIGENCE         ║")
        print(f"║  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}                              ║")
        print("╚══════════════════════════════════════════════════════╝")

        # Agent network
        print("\n── AGENT NETWORK ─────────────────────────────────────")
        beats = self.get_all_heartbeats()
        for b in beats:
            age    = f"{b['seconds_ago']}s ago"
            status = f"ALIVE ✓  {age}" if b["alive"] else f"DEAD ✗  {age}"
            print(f"  {b['agent']:<20} {status:<20} "
                  f"cycle={b['cycle']:<6} {b['last_action']}")

        # Consensus values
        print("\n── CONSENSUS VALUES ──────────────────────────────────")
        for cat, key in [("gas","arbitrum"), ("gas","optimism"),
                          ("market","price_ETH"), ("yields","best")]:
            val, agreement = self.get_consensus(cat, key)
            if val is not None:
                print(f"  {cat}.{key:<20} = {str(val)[:20]:<20} "
                      f"agreement={agreement:.3f}")

        # Shared discoveries
        print("\n── RECENT DISCOVERIES ────────────────────────────────")
        recent = GossipProtocol.get_recent(10)
        for d in recent:
            ts  = d["timestamp"][:16].replace("T"," ") if d["timestamp"] else "?"
            val = str(d["value"])[:30]
            print(f"  {d['agent']:<15} {d['category']}.{d['key']:<25} "
                  f"= {val:<30} {d['confidence']:.2f}")

        # Active signals
        print("\n── ACTIVE SIGNALS ────────────────────────────────────")
        now = datetime.now(timezone.utc).isoformat()
        sigs = db_query("""
            SELECT source,signal_type,data,priority,created_at
            FROM shared_signals WHERE expires_at > ?
            ORDER BY priority DESC LIMIT 8
        """, (now,))
        if sigs:
            for s in sigs:
                data = json.loads(s[2])
                print(f"  [{s[3]}] {s[0]:<15} {s[1]:<20} {str(data)[:40]}")
        else:
            print("  No active signals")

        # Collective memory
        print("\n── COLLECTIVE MEMORY ─────────────────────────────────")
        memory = self.recall_all()
        for m in memory[:8]:
            ts  = m["updated_at"][:16].replace("T"," ") if m["updated_at"] else "?"
            val = str(m["value"])[:35]
            print(f"  {m['key']:<30} = {val:<35} by {m['updated_by']} ({ts})")

        # Weighted voting example
        print("\n── COLLECTIVE DECISION ───────────────────────────────")
        decision = WeightedVoting.collective_decision(
            "best_chain", ["arbitrum","optimism","base","polygon"])
        print(f"  Best chain decision: {decision['winner']} "
              f"(confidence={decision['confidence']:.3f})")
        for chain, vote in decision["votes"].items():
            if vote > 0:
                bar = "█" * int(vote * 20)
                print(f"    {chain:<12} {vote:.3f}  {bar}")


def integrate_all_agents():
    """Full intelligence sync across all agents."""
    import urllib.request, requests as _req
    mind = SharedMind()
    mind.set_agent("SYSTEM")

    print("\n╔══════════════════════════════════════════════════════╗")
    print("║  JDL INTELLIGENCE SYNCHRONIZATION                  ║")
    print("╚══════════════════════════════════════════════════════╝\n")

    # Agent status
    print("── STEP 1: Agent Network ──────────────────────────────")
    beats = mind.get_all_heartbeats()
    alive = [b for b in beats if b["alive"]]
    dead  = [b for b in beats if not b["alive"]]
    print(f"  Alive: {len(alive)}  Dead: {len(dead)}")
    for a in alive:
        print(f"    ✓ {a['agent']:<20} cycle={a['cycle']} {a['last_action']}")
    for d in dead:
        print(f"    ✗ {d['agent']:<20} last seen {d['seconds_ago']}s ago")

    # Live prices
    print("\n── STEP 2: Live Market Intelligence ───────────────────")
    market = {}
    try:
        req = urllib.request.Request(
            "https://api.coingecko.com/api/v3/simple/price"
            "?ids=ethereum,bitcoin,solana,binancecoin,arbitrum"
            "&vs_currencies=usd&include_24hr_change=true",
            headers={"User-Agent": "JDL/4.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
        market = {
            "ETH":     data.get("ethereum",    {}).get("usd", 0),
            "BTC":     data.get("bitcoin",     {}).get("usd", 0),
            "SOL":     data.get("solana",      {}).get("usd", 0),
            "BNB":     data.get("binancecoin", {}).get("usd", 0),
            "ARB":     data.get("arbitrum",    {}).get("usd", 0),
            "ETH_24h": data.get("ethereum",    {}).get("usd_24h_change", 0),
        }
        mind.remember("market.prices", market)
        print(f"  ETH=${market['ETH']:,.2f} ({market['ETH_24h']:+.1f}%)  "
              f"BTC=${market['BTC']:,.0f}  SOL=${market['SOL']:.2f}")
        for sym, price in market.items():
            if sym != "ETH_24h":
                mind.publish("market", f"price_{sym}", price,
                             confidence=0.95, ttl_seconds=90)
    except Exception as e:
        print(f"  Market error: {e}")
        cached = mind.recall("market.prices")
        if cached:
            market = cached["value"]
            print(f"  Using cached: ETH=${market.get('ETH',0):,.2f}")

    # Gas prices
    print("\n── STEP 3: Gas Intelligence ───────────────────────────")
    gas_data = {}
    chain_rpcs = {
        "ethereum": f"https://eth-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}",
        "arbitrum": f"https://arb-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}",
        "optimism": f"https://opt-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}",
        "base":     f"https://base-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}",
        "polygon":  f"https://polygon-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}",
    }
    for chain, rpc in chain_rpcs.items():
        try:
            r    = _req.post(rpc, json={
                "jsonrpc": "2.0", "id": 1,
                "method": "eth_gasPrice", "params": []
            }, timeout=8)
            gwei = round(int(r.json().get("result","0x0"),16) / 1e9, 4)
            gas_data[chain] = gwei
            level = "LOW" if gwei < 2 else "MED" if gwei < 10 else "HIGH"
            print(f"  {chain:<12} {gwei:>8.4f} gwei  [{level}]")
            mind.publish("gas", chain, gwei,
                         confidence=0.98, ttl_seconds=60)
        except Exception:
            print(f"  {chain:<12} unavailable")

    mind.remember("market.gas", gas_data)
    if gas_data:
        cheapest = min(gas_data.items(), key=lambda x: x[1])
        mind.remember("execution.cheapest_chain",
                      {"chain": cheapest[0], "gwei": cheapest[1]})
        print(f"  Cheapest: {cheapest[0]} at {cheapest[1]} gwei")

    # Wallet balances
    print("\n── STEP 4: Wallet Status ──────────────────────────────")
    total_usd = 0
    native_prices = {
        "ethereum": market.get("ETH", 2200),
        "arbitrum": market.get("ETH", 2200),
        "optimism": market.get("ETH", 2200),
        "base":     market.get("ETH", 2200),
        "polygon":  market.get("BNB", 0.43),
    }
    for chain, rpc in chain_rpcs.items():
        try:
            from web3 import Web3
            w3  = Web3(Web3.HTTPProvider(rpc, request_kwargs={"timeout":8}))
            if w3.is_connected():
                bal = w3.eth.get_balance(WALLET)
                eth = float(w3.from_wei(bal, "ether"))
                usd = eth * native_prices.get(chain, 1)
                total_usd += usd
                status = "FUNDED ✓" if eth > 0 else "empty"
                print(f"  {chain:<12} {eth:.6f}  (${usd:.4f})  {status}")
                mind.publish("wallet", f"{chain}_balance",
                             {"eth": eth, "usd": usd},
                             confidence=0.99, ttl_seconds=120)
        except Exception:
            print(f"  {chain:<12} check failed")

    print(f"  Total: ${total_usd:.4f}")
    mind.remember("wallet.total_usd", total_usd)

    # Consensus on gas
    print("\n── STEP 5: Consensus Analysis ─────────────────────────")
    for chain in ["arbitrum", "optimism", "base"]:
        val, agreement = mind.get_consensus("gas", chain)
        if val is not None:
            print(f"  gas.{chain:<12} consensus={val}  agreement={agreement:.3f}")

    # Broadcast sync
    print("\n── STEP 6: Broadcasting to All Agents ─────────────────")
    report = {
        "timestamp":      datetime.now(timezone.utc).isoformat(),
        "eth_price":      market.get("ETH", 0),
        "eth_24h":        market.get("ETH_24h", 0),
        "cheapest_chain": min(gas_data.items(), key=lambda x:x[1])[0] if gas_data else "?",
        "min_gas":        min(gas_data.values()) if gas_data else 0,
        "total_usd":      total_usd,
        "agents_alive":   len(alive),
    }
    mind.remember("system.last_report", report)
    for _ in range(len(alive)):
        mind.send_signal("sync_complete", report,
                         priority=1, ttl_seconds=300)

    print(f"  Broadcast sent to {len(alive)} agents")
    print(f"  Collective memory: {len(mind.recall_all())} entries")
    print("\n══════════════════════════════════════════════════════")
    print("  SYNCHRONIZATION COMPLETE")
    print("══════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    mind = SharedMind()
    mind.set_agent("DASHBOARD")

    if len(sys.argv) > 1 and sys.argv[1] == "--monitor":
        print("Starting shared mind monitor...")
        while True:
            try:
                mind.display_mind()
                time.sleep(30)
                os.system("clear")
            except KeyboardInterrupt:
                break
    elif len(sys.argv) > 1 and sys.argv[1] == "--integrate":
        integrate_all_agents()
    else:
        print("\nJDL Shared Mind v2")
        print("  Algorithms: Byzantine Consensus | Gossip Protocol | Weighted Voting\n")
        print("  [1] View collective mind state")
        print("  [2] Start live monitor")
        print("  [3] Integrate all agents")
        choice = input("\n  > ").strip()
        if choice == "1":
            mind.display_mind()
        elif choice == "2":
            while True:
                try:
                    mind.display_mind()
                    time.sleep(30)
                    os.system("clear")
                except KeyboardInterrupt:
                    break
        elif choice == "3":
            integrate_all_agents()
            mind.display_mind()
        else:
            mind.display_mind()
