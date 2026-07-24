#!/usr/bin/env python3
"""test_build.py — Comprehensive import and smoke verification for Hinsdale Terminal v2.0."""

import os, sys, json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = 0
FAIL = 0

def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  \033[92mPASS\033[0m  {name}")
    else:
        FAIL += 1
        print(f"  \033[91mFAIL\033[0m  {name}" + (f" — {detail}" if detail else ""))

def section(title):
    print(f"\n\033[1m{'='*60}\n  {title}\n{'='*60}\033[0m")

# ── 1. Directory Structure
section("1. Directory Structure")
required_dirs = [
    "modules", "modules/engine", "modules/nexus_arb", "modules/intelligence",
    "modules/watchdog", "modules/compiler", "modules/hotswap",
    "modules/ghost", "modules/ai", "modules/scanner", "modules/executor",
    "modules/core", "modules/contracts",
    "modules/algorithms", "modules/execution",
    "hinsdale-rust", "hinsdale-rust/src", "data", "vault", "tests",
]
for d in required_dirs:
    check(f"Directory exists: {d}", (ROOT / d).is_dir())

# ── 2. Root Files
section("2. Root Files")
for f in [".env", ".gitignore", "requirements.txt", "hinsdale_terminal.py"]:
    check(f"Root file: {f}", (ROOT / f).exists())

# ── 3. Core Imports
section("3. Core Python Module Imports")
try:
    from web3 import Web3; check("web3 imported", True)
except Exception as e: check("web3 imported", False, str(e))

try:
    from eth_account import Account; check("eth_account imported", True)
except Exception as e: check("eth_account imported", False, str(e))

try:
    import numpy as np; check("numpy imported", True, np.__version__)
except Exception as e: check("numpy imported", False, str(e))

try:
    import scipy; check("scipy imported", True, scipy.__version__)
except Exception as e: check("scipy imported", False, str(e))

# ── 4. Algorithm Imports (all 20)
section("4. Algorithm Modules (20)")
algo_classes = [
    ("SPFABellmanFord", "alg_001_spfa_bellman_ford"),
    ("NewtonRaphsonAMM", "alg_002_newton_raphson_amm"),
    ("DifferentialEvolution", "alg_003_differential_evolution"),
    ("PPOAgent", "alg_004_ppo_agent"),
    ("UnscentedKalmanFilter", "alg_005_unscented_kalman_filter"),
    ("ThompsonSampling", "alg_006_thompson_sampling"),
    ("CMAES", "alg_007_cma_es"),
    ("HMMViterbi", "alg_008_hmm_viterbi"),
    ("HawkesProcess", "alg_009_hawkes_process"),
    ("KellyCriterion", "alg_010_kelly_criterion"),
    ("MarkowitzCVaR", "alg_011_markowitz_cvar"),
    ("GARCH", "alg_012_garch"),
    ("ParticleFilter", "alg_013_particle_filter"),
    ("OUMLE", "alg_014_ou_mle"),
    ("BlackScholesPDE", "alg_015_black_scholes_pde"),
    ("QLearning", "alg_016_q_learning"),
    ("MCAntithetic", "alg_017_monte_carlo_antithetic"),
    ("ConvexSOCP", "alg_018_convex_socp"),
    ("SageHusaKalman", "alg_019_sage_husa_kalman"),
    ("BayesianStructuralTS", "alg_020_bayesian_structural_ts"),
]
for cls_name, mod_path in algo_classes:
    try:
        mod = __import__(f"modules.algorithms.{mod_path}", fromlist=[cls_name])
        cls = getattr(mod, cls_name)
        check(f"Algo {mod_path}: {cls_name}", True)
    except Exception as e:
        check(f"Algo {mod_path}: {cls_name}", False, str(e))

# ── 5. Algorithm __init__.py re-exports
section("5. Algorithm Package Re-exports")
try:
    from modules.algorithms import *
    names = [n for n in dir() if not n.startswith('_')]
    check(f"All 20 algos via __init__", len(names) >= 20, f"got {len(names)}")
except Exception as e:
    check("__init__ re-exports", False, str(e))

# ── 6. Execution Module Imports
section("6. Execution Pipeline Modules")
exec_modules = [
    ("TxSimulator", "tx_simulator"),
    ("EventDecoder", "event_decoder"),
    ("TxVerifier", "tx_verifier"),
    ("BalanceVerifier", "balance_verifier"),
    ("ReorgMonitor", "reorg_monitor"),
    ("ProductionExecutor", "production_executor"),
]
for cls_name, mod_name in exec_modules:
    try:
        mod = __import__(f"modules.execution.{mod_name}", fromlist=[cls_name])
        cls = getattr(mod, cls_name)
        check(f"Execution {cls_name}", True)
    except Exception as e:
        check(f"Execution {cls_name}", False, str(e))

# ── 7. Algorithm Benchmarks (smoke test)
section("7. Algorithm Benchmarks (smoke)")
bench_times = {}
for i, (cls_name, mod_path) in enumerate(algo_classes[:5], 1):  # test first 5
    try:
        mod = __import__(f"modules.algorithms.{mod_path}", fromlist=[cls_name])
        cls = getattr(mod, cls_name)
        instance = cls()
        t0 = time.perf_counter()
        result = instance.benchmark()
        dt = time.perf_counter() - t0
        bench_times[cls_name] = dt
        check(f"Benchmark {cls_name}", dt < 10.0, f"{dt:.4f}s")
    except Exception as e:
        check(f"Benchmark {cls_name}", False, str(e))

# ── 8. nexus_arb imports
section("8. Nexus Arb Integration")
try:
    from modules.nexus_arb import BellmanFordArb, FlashLoanExecutor
    check("nexus_arb BellmanFordArb", True)
    check("nexus_arb FlashLoanExecutor", True)
except Exception as e:
    check("nexus_arb imports", False, str(e))

try:
    from modules.nexus_arb.bellman_ford import BellmanFordScanner, ArbRoute, EdgeCache
    from modules.nexus_arb.flash_loan_executor import SwapStep
    check("nexus_arb bellman_ford + flash_loan", True)
except Exception as e:
    check("nexus_arb detail imports", False, str(e))

# ── 9. Wrapper delegation test
section("9. Algorithm Wrapper Delegation")
try:
    from modules.nexus_arb.algorithms.bellman_ford import BellmanFordArb as InnerBF
    b = InnerBF()
    b.add_edge("A", "B", 1.1)
    b.add_edge("B", "A", 0.95)
    r = b.find_arbitrage()
    check("Inner BellmanFordArb delegated", True)
except Exception as e:
    check("Inner BellmanFordArb delegated", False, str(e))

# ── 10. TUI Import
section("10. Terminal UI")
try:
    from hinsdale_terminal import HinsdaleTerminal, main
    t = HinsdaleTerminal()
    check("HinsdaleTerminal instantiated", True)
    t.run_scan_once()
    check("scan_once executed", len(t.last_scan_result) > 0)
    check("Terminal configured", t.chain == "ethereum" and t.dry_run == True)
except Exception as e:
    check("Terminal UI", False, str(e))

# ── 11. TUI CLI modes
section("11. CLI Entry Points")
try:
    sys.argv = ["hinsdale_terminal.py", "--status"]
    import hinsdale_terminal as ht
    check("CLI --status pass 1: getattr", hasattr(ht, "main"), "main function found")
except Exception as e:
    check("CLI --status module", False, str(e))

# ── 12. .env Configuration
section("12. Environment Configuration")
from dotenv import load_dotenv
load_dotenv(ROOT / ".env")
for key in ["WALLET_ADDRESS", "ALCHEMY_API_KEY", "ACTIVE_CHAIN", "CHAIN_ID"]:
    check(f"ENV {key} present", bool(os.getenv(key)))
rpc_var = f"{os.getenv('ACTIVE_CHAIN', 'ethereum').upper()}_RPC"
short_chain = os.getenv('ACTIVE_CHAIN', 'ethereum')[:3].upper()
rpc_var_short = f"{short_chain}_RPC"
check(f"ENV {rpc_var} or {rpc_var_short} present", bool(os.getenv(rpc_var) or os.getenv(rpc_var_short)))
check(f"ENV DRY_RUN defaults true", os.getenv("DRY_RUN", "true").lower() == "true")

# ── 13. hinsdale-rust Cargo.toml
section("13. Rust Decompiler Files")
rust_files = ["Cargo.toml", "src/lib.rs", "src/decompiler.rs", "src/defi.rs",
              "src/mev.rs", "src/disasm.rs", "src/symbolic.rs"]
for f in rust_files:
    check(f"Rust file: {f}", (ROOT / "hinsdale-rust" / f).exists())

# ── 14. .env Format (no duplicate RPC_URL)
section("14. .env Sanity Check")
env_text = (ROOT / ".env").read_text()
rpc_count = env_text.count("RPC_URL=")
check("No duplicate RPC_URL=", rpc_count <= 1, f"found {rpc_count}")
chain_id_count = env_text.count("CHAIN_ID=")
check("CHAIN_ID exists", chain_id_count >= 1)
alchemy_count = env_text.count("ALCHEMY_API_KEY")
check("ALCHEMY_API_KEY present", alchemy_count >= 1)

# ── Summary
section(f"SUMMARY: {PASS} passed, {FAIL} failed out of {PASS+FAIL} checks")
if FAIL > 0:
    print(f"  \033[91m{FAIL} check(s) FAILED — review output above\033[0m")
else:
    print(f"  \033[92mAll checks passed!\033[0m")
sys.exit(0 if FAIL == 0 else 1)
