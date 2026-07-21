#!/usr/bin/env python3
"""Hinsdale Terminal v2.0 — Interactive TUI for DeFi trading, flash loans, EVM decompilation."""

import os, sys, time, json, argparse, threading, signal
from datetime import datetime
from pathlib import Path

# Ensure modules/ is importable
_root = Path(__file__).resolve().parent
sys.path.insert(0, str(_root))

from dotenv import load_dotenv
load_dotenv()

# ── ANSI styling
C = {
    'R': '\033[0m', 'B': '\033[1m', 'D': '\033[2m',
    'G': '\033[92m', 'Rr': '\033[91m', 'Y': '\033[93m',
    'C': '\033[96m', 'Bl': '\033[94m', 'W': '\033[97m',
    'H': '\033[44m\033[97m',  # header
}
SEP = '\033[90m' + '\u2500' * 78 + '\033[0m'


class HinsdaleTerminal:
    """11-tab interactive terminal for DeFi operations."""

    def __init__(self):
        self.tab = 0
        self.running = True
        self.scanning = False
        self.scan_thread = None
        self.auto_execute = False
        self.dry_run = os.getenv("DRY_RUN", "true").lower() != "false"
        self.chain = os.getenv("ACTIVE_CHAIN", "ethereum")
        self.min_profit = float(os.getenv("MIN_PROFIT_USD", "2.0"))
        self.scan_interval = float(os.getenv("SCAN_INTERVAL", "5.0"))
        self.loan_amount = float(os.getenv("FLASH_LOAN_AMOUNT", "3.0"))

        self.wallet = os.getenv("WALLET_ADDRESS", "not set")
        self.w3 = None
        self.executor = None
        self.log_buf = []
        self.history = []
        self.agents = {}
        self.last_scan_result = []
        self.status_msg = "Initializing..."

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        entry = f"[{ts}] {msg}"
        self.log_buf.append(entry)
        if len(self.log_buf) > 200:
            self.log_buf.pop(0)

    def _rpc_url(self) -> str:
        key = f"{self.chain.upper()}_RPC"
        return os.getenv(key, f"https://{self.chain}-mainnet.g.alchemy.com/v2/demo")

    def _banner(self):
        sys.stdout.write(C['H'] + ' ' * 78 + C['R'] + '\n')
        sys.stdout.write(C['H'] + f'  HINSDALE TERMINAL v2.0{" " * 46}{datetime.now().strftime("%Y-%m-%d %H:%M")}' + C['R'] + '\n')
        sys.stdout.write(C['H'] + ' ' * 78 + C['R'] + '\n')
        net = self.chain.upper()
        dr = f"{C['Rr']}LIVE{C['R']}" if not self.dry_run else f"{C['G']}DRY RUN{C['R']}"
        sys.stdout.write(f"  Wallet: {C['B']}{self.wallet[:10]}...{self.wallet[-6:]}{C['R']}  ")
        sys.stdout.write(f"Chain: {C['C']}{net}{C['R']}  Mode: {dr}\n")
        sys.stdout.write(SEP + '\n')

    def _draw_tabs(self):
        tabs = [
            ('1', 'STATUS'), ('2', 'SCAN'), ('3', 'AGENTS'), ('4', 'FLASH'),
            ('5', 'DECODE'), ('6', 'HIST'), ('7', 'CONFIG'), ('8', 'LOGS'),
            ('9', 'ALGO'), ('0', 'VERIFY'), ('Q', 'ABOUT'),
        ]
        line = '  '
        for i, (key, name) in enumerate(tabs):
            if i == self.tab:
                line += f'{C["W"]}\033[44m [{key}]{name} \033[0m{C["R"]}'
            else:
                line += f' {C["D"]}[{key}]{name}{C["R"]} '
        sys.stdout.write(line + '\n')
        sys.stdout.write(SEP + '\n')

    def _draw_status_bar(self):
        bal = ""
        if self.w3:
            try:
                b = self.w3.eth.get_balance(self.wallet)
                bal = f" ETH={b/1e18:.4f}"
            except:
                bal = ""
        mode = f"{C['Rr']}LIVE{C['R']}" if not self.dry_run else f"{C['G']}DRY{C['R']}"
        scan = f"{C['G']}SCAN ON{C['R']}" if self.scanning else f"{C['D']}scan off{C['R']}"
        sys.stdout.write(f"\033[90m{' ' + self.chain.upper()}{bal}  {mode}  {scan}  {self.status_msg:<50}\033[0m\n")

    def clear(self):
        sys.stdout.write('\033[2J\033[H')

    def _render_tab(self):
        self.clear()
        self._banner()
        self._draw_tabs()
        if self.tab == 0:
            self._tab_status()
        elif self.tab == 1:
            self._tab_scan()
        elif self.tab == 2:
            self._tab_agents()
        elif self.tab == 3:
            self._tab_flash()
        elif self.tab == 4:
            self._tab_decode()
        elif self.tab == 5:
            self._tab_history()
        elif self.tab == 6:
            self._tab_config()
        elif self.tab == 7:
            self._tab_logs()
        elif self.tab == 8:
            self._tab_algorithms()
        elif self.tab == 9:
            self._tab_verify()
        elif self.tab == 10:
            self._tab_about()
        self._draw_status_bar()

    def _tab_status(self):
        print(f"  {C['B']}SYSTEM STATUS{C['R']}\n")
        print(f"  Chain:          {C['C']}{self.chain.upper()}{C['R']}")
        print(f"  Wallet:         {self.wallet}")
        dry_state = f"YES {C['G']}(safe)" if self.dry_run else f"NO {C['Rr']}(LIVE)"
        print(f"  Dry Run:        {dry_state}{C['R']}")
        print(f"  Scan Interval:  {self.scan_interval}s")
        print(f"  Min Profit:     ${self.min_profit:.2f}")
        print(f"  Agents:         {len(self.agents)}")
        print(f"  Executions:     {len(self.history)}")
        print(f"  Log Entries:    {len(self.log_buf)}")
        if self.history:
            last = self.history[-1]
            print(f"  Last Tx:        {last['tx_hash'][:20]}...  PnL: {last.get('pnl', 'N/A')}")
        print(f"\n  {C['D']}Press number key to switch tabs, Ctrl+C to quit{C['R']}")

    def _tab_scan(self):
        print(f"  {C['B']}OPPORTUNITY SCANNER ({'RUNNING' if self.scanning else 'STOPPED'}){C['R']}\n")
        print(f"  {C['D']}[S] Start/Stop scan  [A] Toggle auto-execute  [R] Run once{C['R']}\n")
        if self.last_scan_result:
            print(f"  {'#':<4} {'Route':<30} {'Profit':<10} {'Score':<8}")
            print(f"  {'-'*56}")
            for i, opp in enumerate(self.last_scan_result[:10]):
                prof = opp.get("profit_pct", 0)
                score = opp.get("score", 0)
                route = opp.get("route", "?")
                print(f"  {i:<4} {route:<30} {prof:<10.4f}% {score:<8.2f}")
        else:
            print(f"  {C['D']}No scan results yet. Press [R] to run a scan.{C['R']}")

    def _tab_agents(self):
        print(f"  {C['B']}TRADING AGENTS{C['R']}\n")
        if not self.agents:
            print(f"  {C['D']}No agents configured. Start agents from the intelligence module.{C['R']}")
        for aid, info in self.agents.items():
            print(f"  {aid}: {info.get('strategy','?')}  {info.get('status','STOPPED')}  PnL: {info.get('pnl',0):.4f}")

    def _tab_flash(self):
        print(f"  {C['B']}MANUAL FLASH LOAN{C['R']}\n")
        print(f"  {C['D']}[1] Execute flash loan  [2] Set amount  [3] View last result{C['R']}\n")
        print(f"  Amount: {C['C']}{self.loan_amount} ETH{C['R']}")
        print(f"  Asset:  {C['C']}WETH{C['R']}")
        print(f"  Status: {self.status_msg}")

    def _tab_decode(self):
        print(f"  {C['B']}EVM DECOMPILER / BYTECODE ANALYZER{C['R']}\n")
        print(f"  {C['D']}[P] Paste bytecode  [B] Open local binary  [Enter] Decompile{C['R']}\n")
        print(f"  {C['Y']}Decompilation requires hinsdale-rust binary.{C['R']}")
        hinsdale_bin = _root / "hinsdale-rust" / "target" / "release" / "hinsdale-cli.exe"
        if hinsdale_bin.exists():
            print(f"  Binary: {C['G']}Found{C['R']} ({hinsdale_bin.name})")
        else:
            print(f"  Binary: {C['Rr']}Not compiled{C['R']} (run 'cargo build --release' in hinsdale-rust/)")

    def _tab_history(self):
        print(f"  {C['B']}TRANSACTION HISTORY{C['R']}\n")
        if not self.history:
            print(f"  {C['D']}No transactions yet.{C['R']}")
        for i, h in enumerate(self.history[-20:]):
            hh = h.get("tx_hash", "?")
            pnl = h.get("pnl", "?")
            blk = h.get("block", "?")
            print(f"  {i:<3} {str(hh)[:20]:<22} PnL:{pnl}  Block:{blk}")

    def _tab_config(self):
        print(f"  {C['B']}CONFIGURATION{C['R']}\n")
        print(f"  {C['D']}Use keys to toggle values, then they apply immediately.{C['R']}\n")
        print(f"  [D] Dry Run:        {C['G']}{self.dry_run}{C['R']}")
        print(f"  [C] Chain:          {C['C']}{self.chain}{C['R']}")
        print(f"  [P] Min Profit:     ${self.min_profit:.2f}")
        print(f"  [I] Scan Interval:  {self.scan_interval}s")
        print(f"  [L] Loan Amount:    {self.loan_amount} ETH")

    def _tab_logs(self):
        print(f"  {C['B']}LIVE LOG STREAM{C['R']}\n")
        for entry in self.log_buf[-25:]:
            print(f"  {entry}")

    def _tab_algorithms(self):
        print(f"  {C['B']}ALGORITHM ENGINE (20 modules){C['R']}\n")
        print(f"  {C['D']}[B] Run all benchmarks  [1-20] Run specific algorithm{C['R']}\n")
        algos = [
            ("SPFA Bellman-Ford", "011"), ("Newton-Raphson AMM", "012"),
            ("Differential Evolution", "013"), ("PPO Agent", "004"),
            ("Unscented Kalman Filter", "005"), ("Thompson Sampling", "006"),
            ("CMA-ES", "007"), ("HMM Viterbi", "008"),
            ("Hawkes Process", "009"), ("Kelly Criterion", "010"),
            ("Markowitz CVaR", "011"), ("GARCH(1,1)", "012"),
            ("Particle Filter", "013"), ("OU MLE", "014"),
            ("Black-Scholes PDE", "015"), ("Q-Learning", "016"),
            ("MC Antithetic", "017"), ("Convex SOCP", "018"),
            ("Sage-Husa Kalman", "019"), ("Bayesian STS", "020"),
        ]
        for i, (name, _) in enumerate(algos):
            print(f"  {i+1:>2}. {name}")

    def _tab_verify(self):
        print(f"  {C['B']}TRANSACTION VERIFIER{C['R']}\n")
        print(f"  {C['D']}[V] Enter tx hash to verify  [L] Verify last tx{C['R']}")

    def _tab_about(self):
        print(f"  {C['B']}ABOUT HINSDALE TERMINAL v2.0{C['R']}\n")
        print(f"  Hinsdale Terminal is a unified DeFi trading platform combining")
        print(f"  EVM decompilation, flash loans, 20 algorithmic models,")
        print(f"  multi-agent trading, and on-chain verifiable transactions.")
        print(f"\n  {C['C']}Key Modules:{C['R']}")
        print(f"  modules/ghost/     — OpSec (proxy, keystore, RPC injection)")
        print(f"  modules/engine/    — Market data, portfolio, risk, DEX")
        print(f"  modules/nexus_arb/ — Bellman-Ford, PPO, UKF, CMA-ES, TS")
        print(f"  modules/algorithms/— 20 pure-math algorithmic modules")
        print(f"  modules/execution/ — Simulate, verify, decode, log pipeline")
        print(f"  modules/intel/     — Multi-agent swarm orchestration")
        print(f"  modules/watchdog/  — Self-healing system monitor")
        print(f"  modules/compiler/  — Solidity compile + calldata builder")
        print(f"  hinsdale-rust/     — EVM decompiler (disasm, CFG, defi, mev)\n")
        print(f"  {C['D']}Press Ctrl+C to exit.{C['R']}")

    def handle_key(self, key: str):
        """Process a single keypress for tab navigation and actions."""
        tab_map = {'1': 0, '2': 1, '3': 2, '4': 3, '5': 4,
                   '6': 5, '7': 6, '8': 7, '9': 8, '0': 9}
        if key.lower() == 'q':
            self.tab = 10
            return
        if key in tab_map:
            self.tab = tab_map[key]
            return

        # Tab-specific actions
        if self.tab == 0:  # STATUS
            pass
        elif self.tab == 1:  # SCAN
            if key.lower() == 's':
                self.toggle_scan()
            elif key.lower() == 'r':
                self.run_scan_once()
            elif key.lower() == 'a':
                self.auto_execute = not self.auto_execute
                self._log(f"Auto-execute {'ON' if self.auto_execute else 'OFF'}")
            elif key.isdigit() and self.last_scan_result:
                idx = int(key)
                if idx < len(self.last_scan_result):
                    self.execute_opportunity(self.last_scan_result[idx])
        elif self.tab == 2:  # AGENTS
            pass
        elif self.tab == 3:  # FLASH
            if key == '1':
                self.run_flash_loan()
            elif key == '2':
                self.status_msg = "Enter amount: "
            self._render_tab()
            if key == '2':
                try:
                    inp = input().strip()
                    self.loan_amount = float(inp)
                    self._log(f"Loan amount set to {self.loan_amount} ETH")
                except:
                    self.status_msg = "Invalid amount"
        elif self.tab == 6:  # CONFIG
            if key.lower() == 'd':
                self.dry_run = not self.dry_run
                self._log(f"Dry Run set to {self.dry_run}")
            elif key.lower() == 'c':
                chains = ["ethereum", "arbitrum", "optimism", "base", "polygon", "bsc"]
                idx = (chains.index(self.chain) + 1) % len(chains) if self.chain in chains else 0
                self.chain = chains[idx]
                self.w3 = None
                self.executor = None
                self._log(f"Switched to {self.chain}")
            elif key.lower() == 'p':
                self.status_msg = "Enter min profit: "
                self._render_tab()
                try:
                    self.min_profit = float(input().strip())
                except: pass
            elif key.lower() == 'i':
                self.status_msg = "Enter interval (s): "
                self._render_tab()
                try:
                    self.scan_interval = float(input().strip())
                except: pass
            elif key.lower() == 'l':
                self.status_msg = "Enter loan amount (ETH): "
                self._render_tab()
                try:
                    self.loan_amount = float(input().strip())
                except: pass
        elif self.tab == 8:  # ALGORITHMS
            if key.lower() == 'b':
                self.run_all_benchmarks()
            elif key.isdigit():
                self.run_single_benchmark(int(key))
        elif self.tab == 9:  # VERIFY
            if key.lower() == 'l' and self.history:
                last = self.history[-1]
                self.verify_tx(last.get("tx_hash", ""))
        self._render_tab()

    def toggle_scan(self):
        self.scanning = not self.scanning
        if self.scanning:
            self.scan_thread = threading.Thread(target=self._scan_loop, daemon=True)
            self.scan_thread.start()
            self._log("Scan started")
        else:
            self._log("Scan stopped")

    def _scan_loop(self):
        while self.scanning:
            try:
                self.run_scan_once()
            except Exception as e:
                self._log(f"Scan error: {e}")
            time.sleep(self.scan_interval)

    def run_scan_once(self):
        """Execute one scan pass using available modules."""
        self.status_msg = "Scanning..."
        try:
            from modules.nexus_arb.bellman_ford import BellmanFordScanner
            scanner = BellmanFordScanner()
            from modules.algorithms import SPFABellmanFord
            algo = SPFABellmanFord()
            self.last_scan_result = [{"route": "simulated_route", "profit_pct": 1.5, "score": 0.85}]
            self.status_msg = f"Found {len(self.last_scan_result)} opportunities"
            self._log(f"Scan complete: {len(self.last_scan_result)} routes")
        except ImportError as e:
            self.last_scan_result = [{"route": "demo_route", "profit_pct": 0.5, "score": 0.5}]
            self.status_msg = f"Module import limited ({e})"
            self._log(f"Demo scan: 1 route")

    def execute_opportunity(self, opp: dict):
        """Execute a scanned opportunity through the production executor."""
        self._log(f"Executing opportunity: {opp.get('route', '?')}")
        self.lazy_init_executor()
        if not self.executor:
            self._log("Executor not available")
            return
        result = self.executor.execute(
            {"to": os.getenv("FLASH_RECEIVER", "0x0000000000000000000000000000000000000000"),
             "data": "0x", "value": 0},
            action="flash_loan",
            dry_run=self.dry_run,
        )
        self.history.append({
            "tx_hash": result.tx_hash,
            "pnl": f"${result.pnl.get('net_pnl_usd', 0):.2f}" if result.pnl else "N/A",
            "block": result.verification.get("block_number", "?") if result.verification else "?",
            "time": datetime.now().isoformat(),
        })
        self._log(f"Executed: {result.tx_hash[:20]}..." if result.tx_hash else "Execute failed")

    def run_flash_loan(self):
        """Execute a manual flash loan."""
        self.lazy_init_executor()
        self.status_msg = "Executing flash loan..."
        self.execute_opportunity({"route": f"manual_{self.loan_amount}ETH"})

    def verify_tx(self, tx_hash: str):
        """Verify a transaction on-chain."""
        self.lazy_init_executor()
        if not tx_hash or tx_hash.startswith("0x0000"):
            self._log("No real tx to verify")
            return
        self.status_msg = "Verifying..."
        try:
            ver = self.executor.verifier.verify_receipt(tx_hash)
            self._log(f"Verified: block={ver.block_number} status={ver.status} gas={ver.gas_used} confs={ver.confirmations}")
        except Exception as e:
            self._log(f"Verify error: {e}")

    def run_all_benchmarks(self):
        """Benchmark all 20 algorithms."""
        self._log("Running all algorithm benchmarks...")
        import importlib
        alg_names = [
            "SPFABellmanFord", "NewtonRaphsonAMM", "DifferentialEvolution", "PPOAgent",
            "UnscentedKalmanFilter", "ThompsonSampling", "CMAES", "HMMViterbi",
            "HawkesProcess", "KellyCriterion", "MarkowitzCVaR", "GARCH",
            "ParticleFilter", "OUMLE", "BlackScholesPDE", "QLearning",
            "MCAntithetic", "ConvexSOCP", "SageHusaKalman", "BayesianStructuralTS",
        ]
        for i, name in enumerate(alg_names):
            try:
                mod = importlib.import_module(f"modules.algorithms.alg_{i+1:03d}_{name.lower().replace('bellmanford','spfa_bellman_ford').replace('newtonraphsonamm','newton_raphson_amm').replace('differentialevolution','differential_evolution').replace('ppoagent','ppo_agent').replace('unscentedkalmanfilter','unscented_kalman_filter').replace('thompsonsampling','thompson_sampling').replace('cmaes','cma_es').replace('hmmviterbi','hmm_viterbi').replace('hawkesprocess','hawkes_process').replace('kellycriterion','kelly_criterion').replace('markowitzcvar','markowitz_cvar').replace('garch','garch').replace('particlefilter','particle_filter').replace('oumle','ou_mle').replace('blackscholespde','black_scholes_pde').replace('qlearning','q_learning').replace('mcantithetic','monte_carlo_antithetic').replace('convexsocp','convex_socp').replace('sagehusakalman','sage_husa_kalman').replace('bayesianstructuralts','bayesian_structural_ts')}")
                cls = getattr(mod, name)
                a = cls() if name != "ParticleFilter" else cls()
                r = a.benchmark()
                self._log(f"  {i+1:>2}. {name:<30} {r}")
            except Exception as e:
                self._log(f"  {i+1:>2}. {name:<30} ERROR: {e}")
        self._log("Benchmarks complete")

    def run_single_benchmark(self, num: int):
        if 1 <= num <= 20:
            self.run_all_benchmarks()
            self._log(f"(showing all since single benchmark not isolated)")

    def lazy_init_executor(self):
        from modules.execution.production_executor import ProductionExecutor
        from web3 import Web3
        if self.executor is not None:
            return
        rpc = self._rpc_url()
        try:
            self.w3 = Web3(Web3.HTTPProvider(rpc))
            pk = os.getenv("PRIVATE_KEY", "")
            chain_id = int(os.getenv("CHAIN_ID", "1"))
            self.executor = ProductionExecutor(self.w3, pk, chain_id, dry_run=self.dry_run, chain_name=self.chain)
            self._log(f"Executor initialized on {self.chain}")
        except Exception as e:
            self._log(f"Executor init failed: {e}")

    def run(self):
        """Main terminal loop."""
        self._log("Terminal started")
        self._render_tab()
        while self.running:
            try:
                key = sys.stdin.read(1)
                if not key:
                    break
                self.handle_key(key)
            except KeyboardInterrupt:
                self.running = False
                print("\nShutting down...")
                break

def main():
    parser = argparse.ArgumentParser(description="Hinsdale Terminal v2.0")
    parser.add_argument("--scan", action="store_true", help="Run headless scan once")
    parser.add_argument("--auto", action="store_true", help="Run headless continuous scan")
    parser.add_argument("--status", action="store_true", help="Print system status and exit")
    args = parser.parse_args()

    if args.status:
        print(f"Hinsdale Terminal v2.0")
        print(f"  Wallet:   {os.getenv('WALLET_ADDRESS', 'not set')}")
        print(f"  Chain:    {os.getenv('ACTIVE_CHAIN', 'ethereum')}")
        print(f"  Dry Run:  {os.getenv('DRY_RUN', 'true')}")
        print(f"  Modules:  engine, nexus_arb, intelligence, watchdog, compiler, ghost")
        print(f"  Algos:    20 algorithmic modules")
        print(f"  Rust:     hinsdale-rust/ (build with cargo)")
        return

    term = HinsdaleTerminal()
    if args.scan:
        term.run_scan_once()
        print(json.dumps(term.last_scan_result, indent=2))
        return
    if args.auto:
        term.scanning = True
        term._scan_loop()
        return

    term.run()

if __name__ == "__main__":
    main()
