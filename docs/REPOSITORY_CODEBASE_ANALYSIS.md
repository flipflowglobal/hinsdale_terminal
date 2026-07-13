# hinsdale_terminal Repository Codebase Analysis

Generated repository inventory.

## File Tree

.
├── .env.example
├── .gitignore
├── docs
│   └── REPOSITORY_CODEBASE_ANALYSIS.md
├── flashloan_terminal_reference.py
├── hinsdale-rust
│   ├── Cargo.lock
│   ├── Cargo.toml
│   ├── src
│   │   ├── cfg.rs
│   │   ├── decompiler.rs
│   │   ├── defi.rs
│   │   ├── disasm.rs
│   │   ├── ffi.rs
│   │   ├── lib.rs
│   │   ├── main.rs
│   │   ├── mev.rs
│   │   ├── opcodes.rs
│   │   ├── security.rs
│   │   ├── signatures.rs
│   │   ├── symbolic.rs
│   │   └── types.rs
│   └── target
│       ├── .rustc_info.json
│       ├── CACHEDIR.TAG
│       └── release
│           ├── .cargo-lock
│           ├── .fingerprint
│           │   ├── crossbeam-utils-45f29218c69d7c20
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── crossbeam-utils-c13674ff2823c202
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── proc-macro2-c48c6048dfa33246
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── proc-macro2-d9df09f831014057
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── quote-043d932396c92697
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── quote-1959e5630d62c248
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── serde_core-1d66a51c9382cbce
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── serde_core-fa5211e5f031de8f
│           │   │   ├── invoked.timestamp
│           │   │   └── output-build-script-build-script-build
│           │   ├── unicode-ident-a67981a2fdd6143b
│           │   │   ├── dep-lib-unicode_ident
│           │   │   ├── invoked.timestamp
│           │   │   ├── lib-unicode_ident
│           │   │   └── lib-unicode_ident.json
│           │   └── unicode-ident-d9d517d89119e92d
│           │       ├── dep-lib-unicode_ident
│           │       ├── invoked.timestamp
│           │       ├── lib-unicode_ident
│           │       └── lib-unicode_ident.json
│           ├── build
│           │   ├── crossbeam-utils-45f29218c69d7c20
│           │   │   ├── build_script_build-45f29218c69d7c20.8faxcllbcwohsuf7od8yf73fr.rcgu.o
│           │   │   ├── build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.0.rcgu.o
│           │   │   ├── build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.1.rcgu.o
│           │   │   ├── build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.2.rcgu.o
│           │   │   └── build_script_build-45f29218c69d7c20.d
│           │   ├── crossbeam-utils-c13674ff2823c202
│           │   │   ├── build_script_build-c13674ff2823c202.9tbifjeedhals1vqvn19l06sp.rcgu.o
│           │   │   ├── build_script_build-c13674ff2823c202.build_script_build.821b4f46fec3f73e-cgu.0.rcgu.o
│           │   │   ├── build_script_build-c13674ff2823c202.build_script_build.821b4f46fec3f73e-cgu.1.rcgu.o
│           │   │   └── build_script_build-c13674ff2823c202.d
│           │   ├── proc-macro2-c48c6048dfa33246
│           │   │   ├── build_script_build-c48c6048dfa33246.build_script_build.e2981aab9548ee41-cgu.0.rcgu.o
│           │   │   ├── build_script_build-c48c6048dfa33246.d
│           │   │   └── build_script_build-c48c6048dfa33246.d7glbohkmmomo4i5tm9qt9ngd.rcgu.o
│           │   ├── proc-macro2-d9df09f831014057
│           │   │   ├── build_script_build-d9df09f831014057.8fkunb36uffpa2tbj4l4set3c.rcgu.o
│           │   │   ├── build_script_build-d9df09f831014057.build_script_build.91070c1f187313cb-cgu.0.rcgu.o
│           │   │   └── build_script_build-d9df09f831014057.d
│           │   ├── quote-043d932396c92697
│           │   │   ├── build_script_build-043d932396c92697.aue97mcj8isorrsatzpkqjtd4.rcgu.o
│           │   │   ├── build_script_build-043d932396c92697.build_script_build.802afd38297365fa-cgu.0.rcgu.o
│           │   │   └── build_script_build-043d932396c92697.d
│           │   ├── quote-1959e5630d62c248
│           │   │   ├── build_script_build-1959e5630d62c248.0upenhz6afc3axqosb6cmim0u.rcgu.o
│           │   │   ├── build_script_build-1959e5630d62c248.build_script_build.9610ffc2a6b41426-cgu.0.rcgu.o
│           │   │   └── build_script_build-1959e5630d62c248.d
│           │   ├── serde_core-1d66a51c9382cbce
│           │   │   ├── build_script_build-1d66a51c9382cbce.58j7hrc9xorh10sgjjuk76z89.rcgu.o
│           │   │   ├── build_script_build-1d66a51c9382cbce.build_script_build.f53f86e0f7d83184-cgu.0.rcgu.o
│           │   │   ├── build_script_build-1d66a51c9382cbce.build_script_build.f53f86e0f7d83184-cgu.1.rcgu.o
│           │   │   └── build_script_build-1d66a51c9382cbce.d
│           │   └── serde_core-fa5211e5f031de8f
│           │       ├── build_script_build-fa5211e5f031de8f.8xtxyus4rgwj76j7ywimwcbta.rcgu.o
│           │       ├── build_script_build-fa5211e5f031de8f.build_script_build.3cde03cf24fc2e76-cgu.0.rcgu.o
│           │       ├── build_script_build-fa5211e5f031de8f.build_script_build.3cde03cf24fc2e76-cgu.1.rcgu.o
│           │       └── build_script_build-fa5211e5f031de8f.d
│           └── deps
│               ├── libunicode_ident-a67981a2fdd6143b.rlib
│               ├── libunicode_ident-a67981a2fdd6143b.rmeta
│               ├── libunicode_ident-d9d517d89119e92d.rlib
│               ├── libunicode_ident-d9d517d89119e92d.rmeta
│               ├── unicode_ident-a67981a2fdd6143b.d
│               └── unicode_ident-d9d517d89119e92d.d
├── hinsdale_terminal.py
├── modules
│   ├── __init__.py
│   ├── ai
│   │   ├── __init__.py
│   │   ├── cma_es_engine.py
│   │   ├── composite_brain.py
│   │   ├── memory_store.py
│   │   ├── ppo_engine.py
│   │   ├── thompson_engine.py
│   │   └── ukf_engine.py
│   ├── algorithms
│   │   ├── __init__.py
│   │   ├── alg_001_spfa_bellman_ford.py
│   │   ├── alg_002_newton_raphson_amm.py
│   │   ├── alg_003_differential_evolution.py
│   │   ├── alg_004_ppo_agent.py
│   │   ├── alg_005_unscented_kalman_filter.py
│   │   ├── alg_006_thompson_sampling.py
│   │   ├── alg_007_cma_es.py
│   │   ├── alg_008_hmm_viterbi.py
│   │   ├── alg_009_hawkes_process.py
│   │   ├── alg_010_kelly_criterion.py
│   │   ├── alg_011_markowitz_cvar.py
│   │   ├── alg_012_garch.py
│   │   ├── alg_013_particle_filter.py
│   │   ├── alg_014_ou_mle.py
│   │   ├── alg_015_black_scholes_pde.py
│   │   ├── alg_016_q_learning.py
│   │   ├── alg_017_monte_carlo_antithetic.py
│   │   ├── alg_018_convex_socp.py
│   │   ├── alg_019_sage_husa_kalman.py
│   │   └── alg_020_bayesian_structural_ts.py
│   ├── compiler
│   │   ├── __init__.py
│   │   ├── calldata_builder.py
│   │   ├── compiler.py
│   │   ├── contract_registry.py
│   │   └── solidity_engine.py
│   ├── contracts
│   │   ├── ArbitrageLib.sol
│   │   ├── AureonFlashLoanFactory.sol
│   │   └── AureonFlashLoanReceiver.sol
│   ├── core
│   │   ├── agent_cognitive_layer.py
│   │   ├── agent_lifecycle.py
│   │   ├── ai_scoring.py
│   │   ├── aureon_shared_mind.py
│   │   ├── bellman_ford_cy.c
│   │   ├── bellman_ford_cy.pyx
│   │   ├── bellman_ford_optimized.py
│   │   ├── build
│   │   │   └── temp.win-amd64-cpython-314
│   │   │       └── Release
│   │   │           ├── bellman_ford_cy.cp314-win_amd64.def
│   │   │           ├── bellman_ford_cy.o
│   │   │           ├── market_data_cy.cp314-win_amd64.def
│   │   │           ├── market_data_cy.o
│   │   │           ├── price_feed_cy.cp314-win_amd64.def
│   │   │           ├── price_feed_cy.o
│   │   │           ├── shared_mind_cy.cp314-win_amd64.def
│   │   │           ├── shared_mind_cy.o
│   │   │           ├── transaction_cy.cp314-win_amd64.def
│   │   │           ├── transaction_cy.o
│   │   │           ├── wallet_ops_cy.cp314-win_amd64.def
│   │   │           ├── wallet_ops_cy.o
│   │   │           ├── watchdog_kernel_cy.cp314-win_amd64.def
│   │   │           └── watchdog_kernel_cy.o
│   │   ├── cache.py
│   │   ├── config.py
│   │   ├── cython_imports.py
│   │   ├── data
│   │   │   ├── aureon_backup_20260426.db
│   │   │   ├── aureon_backup_20260427.db
│   │   │   ├── aureon_backup_20260428.db
│   │   │   ├── count_routes.py
│   │   │   ├── debug_test.db
│   │   │   ├── jdl_api_v2.db
│   │   │   ├── jdl_api_v2.db-shm
│   │   │   ├── jdl_api_v2.db-wal
│   │   │   ├── jdl_mainnet.db
│   │   │   ├── jdl_mainnet.db-shm
│   │   │   ├── jdl_mainnet.db-wal
│   │   │   ├── logs
│   │   │   │   ├── api_v2.jsonl
│   │   │   │   ├── omnicore.err
│   │   │   │   ├── server.jsonl
│   │   │   │   └── server_5001.err
│   │   │   ├── schema.sql
│   │   │   ├── server_err.txt
│   │   │   ├── server_out.txt
│   │   │   ├── test_paper_trading.db
│   │   │   ├── test_pt_lifecycle.db
│   │   │   ├── test_report.json
│   │   │   ├── trades.csv
│   │   │   └── verify_upgrades.json
│   │   ├── db_manager.py
│   │   ├── db_postgres.py
│   │   ├── deploy_flash.py
│   │   ├── hardware_config.py
│   │   ├── intelligence_autonomy.py
│   │   ├── main.py
│   │   ├── main_v2.py
│   │   ├── main_v3.py
│   │   ├── main_v4.py
│   │   ├── market_data_cy.c
│   │   ├── market_data_cy.pyx
│   │   ├── mev_protect.py
│   │   ├── paper_agent_loop.py
│   │   ├── paper_trading_engine.py
│   │   ├── parallel_scanner.py
│   │   ├── price_feed_cy.c
│   │   ├── price_feed_cy.pyx
│   │   ├── rust_bridge.py
│   │   ├── rust_core
│   │   │   ├── Cargo.lock
│   │   │   ├── Cargo.toml
│   │   │   └── src
│   │   │       ├── bellman_ford.rs
│   │   │       ├── lib.rs
│   │   │       ├── price_feed.rs
│   │   │       ├── shared_mind.rs
│   │   │       ├── transaction.rs
│   │   │       ├── wallet.rs
│   │   │       └── watchdog.rs
│   │   ├── server_upgrades.py
│   │   ├── setup.py
│   │   ├── shared_mind.py
│   │   ├── shared_mind_cy.c
│   │   ├── shared_mind_cy.pyx
│   │   ├── status.py
│   │   ├── tools.py
│   │   ├── trade.py
│   │   ├── trade_v2.py
│   │   ├── trade_v3.py
│   │   ├── transaction_cy.c
│   │   ├── transaction_cy.pyx
│   │   ├── wallet_ops_cy.c
│   │   ├── wallet_ops_cy.pyx
│   │   ├── watchdog_kernel.py
│   │   ├── watchdog_kernel_cy.c
│   │   ├── watchdog_kernel_cy.pyx
│   │   └── websocket_bridge.py
│   ├── engine
│   │   ├── __init__.py
│   │   ├── arbitrage
│   │   │   ├── __init__.py
│   │   │   └── arbitrage_scanner.py
│   │   ├── compiler
│   │   │   ├── __init__.py
│   │   │   ├── calldata_builder.py
│   │   │   ├── contract_registry.py
│   │   │   └── solidity_engine.py
│   │   ├── dex
│   │   │   ├── __init__.py
│   │   │   ├── liquidity_monitor.py
│   │   │   ├── sushiswap.py
│   │   │   └── uniswap_v3.py
│   │   ├── execution
│   │   │   ├── __init__.py
│   │   │   ├── executor.py
│   │   │   ├── swap_executor.py
│   │   │   └── web3_executor.py
│   │   ├── mainnet
│   │   │   ├── __init__.py
│   │   │   ├── alchemy_client.py
│   │   │   └── transaction_manager.py
│   │   ├── market_data.py
│   │   ├── portfolio.py
│   │   ├── portfolio.pyx
│   │   ├── price_cache.py
│   │   ├── resilient_price_engine.py
│   │   ├── risk_manager.py
│   │   ├── risk_manager.pyx
│   │   └── strategies
│   │       ├── __init__.py
│   │       ├── mean_reversion.py
│   │       └── mean_reversion.pyx
│   ├── execution
│   │   ├── __init__.py
│   │   ├── balance_verifier.py
│   │   ├── event_decoder.py
│   │   ├── production_executor.py
│   │   ├── reorg_monitor.py
│   │   ├── tx_simulator.py
│   │   └── tx_verifier.py
│   ├── executor
│   │   ├── __init__.py
│   │   ├── circuit_breaker.py
│   │   ├── execution_router.py
│   │   ├── flash_loan.py
│   │   └── tx_monitor.py
│   ├── ghost
│   │   ├── __init__.py
│   │   ├── db.py
│   │   ├── headers.py
│   │   ├── jitter.py
│   │   ├── keystore.py
│   │   ├── migrate_keystore.py
│   │   ├── proxy.py
│   │   └── rpc_builder.py
│   ├── hinsdale
│   │   └── hinsdale.py
│   ├── hotswap
│   │   ├── __init__.py
│   │   ├── controller.py
│   │   └── loader.py
│   ├── intelligence
│   │   ├── __init__.py
│   │   ├── autonomy.py
│   │   ├── memory.py
│   │   ├── swarm_orchestrator.py
│   │   └── trading_agent.py
│   ├── nexus_arb
│   │   ├── __init__.py
│   │   ├── algorithms
│   │   │   ├── __init__.py
│   │   │   ├── bellman_ford.py
│   │   │   ├── cma_es.py
│   │   │   ├── ppo.py
│   │   │   ├── thompson_sampling.py
│   │   │   └── ukf.py
│   │   ├── bellman_ford.py
│   │   ├── cma_es.py
│   │   ├── flash_loan_executor.py
│   │   ├── kalman_filter.py
│   │   ├── math
│   │   │   └── __init__.py
│   │   ├── per_replay.py
│   │   ├── ppo_agent.py
│   │   ├── regime_classifier.py
│   │   ├── shapley_scorer.py
│   │   └── thompson_sampling.py
│   ├── scanner
│   │   ├── __init__.py
│   │   ├── mempool_watcher.py
│   │   ├── opportunity_scorer.py
│   │   ├── pool_registry.py
│   │   ├── price_fetcher.py
│   │   └── route_finder.py
│   └── watchdog
│       ├── __init__.py
│       ├── agents
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── db_agent.py
│       │   ├── file_agent.py
│       │   ├── process_agent.py
│       │   ├── resource_agent.py
│       │   ├── service_agent.py
│       │   └── trade_agent.py
│       ├── config.py
│       ├── dashboard.py
│       ├── event_bus.py
│       ├── healing
│       │   ├── __init__.py
│       │   └── actions.py
│       ├── kernel.py
│       ├── mind
│       │   ├── __init__.py
│       │   ├── consensus.py
│       │   ├── core.py
│       │   ├── shard.py
│       │   └── sync.py
│       └── registry.py
├── requirements.txt
├── tests
│   └── test_build.py
└── vault
    └── .env.backup

63 directories, 315 files

## File List
./hinsdale-rust/src/decompiler.rs
./hinsdale-rust/src/types.rs
./hinsdale-rust/src/disasm.rs
./hinsdale-rust/src/defi.rs
./hinsdale-rust/src/lib.rs
./hinsdale-rust/src/ffi.rs
./hinsdale-rust/src/cfg.rs
./hinsdale-rust/src/symbolic.rs
./hinsdale-rust/src/main.rs
./hinsdale-rust/src/mev.rs
./hinsdale-rust/src/opcodes.rs
./hinsdale-rust/src/security.rs
./hinsdale-rust/src/signatures.rs
./hinsdale-rust/target/release/deps/unicode_ident-a67981a2fdd6143b.d
./hinsdale-rust/target/release/deps/libunicode_ident-d9d517d89119e92d.rmeta
./hinsdale-rust/target/release/deps/unicode_ident-d9d517d89119e92d.d
./hinsdale-rust/target/release/deps/libunicode_ident-d9d517d89119e92d.rlib
./hinsdale-rust/target/release/deps/libunicode_ident-a67981a2fdd6143b.rlib
./hinsdale-rust/target/release/deps/libunicode_ident-a67981a2fdd6143b.rmeta
./hinsdale-rust/target/release/.fingerprint/unicode-ident-a67981a2fdd6143b/lib-unicode_ident.json
./hinsdale-rust/target/release/.fingerprint/unicode-ident-a67981a2fdd6143b/dep-lib-unicode_ident
./hinsdale-rust/target/release/.fingerprint/unicode-ident-a67981a2fdd6143b/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/unicode-ident-a67981a2fdd6143b/lib-unicode_ident
./hinsdale-rust/target/release/.fingerprint/quote-1959e5630d62c248/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/quote-1959e5630d62c248/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/proc-macro2-c48c6048dfa33246/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/proc-macro2-c48c6048dfa33246/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/unicode-ident-d9d517d89119e92d/dep-lib-unicode_ident
./hinsdale-rust/target/release/.fingerprint/unicode-ident-d9d517d89119e92d/lib-unicode_ident.json
./hinsdale-rust/target/release/.fingerprint/unicode-ident-d9d517d89119e92d/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/unicode-ident-d9d517d89119e92d/lib-unicode_ident
./hinsdale-rust/target/release/.fingerprint/crossbeam-utils-c13674ff2823c202/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/crossbeam-utils-c13674ff2823c202/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/quote-043d932396c92697/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/quote-043d932396c92697/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/serde_core-1d66a51c9382cbce/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/serde_core-1d66a51c9382cbce/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/serde_core-fa5211e5f031de8f/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/serde_core-fa5211e5f031de8f/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/crossbeam-utils-45f29218c69d7c20/invoked.timestamp
./hinsdale-rust/target/release/.fingerprint/crossbeam-utils-45f29218c69d7c20/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/proc-macro2-d9df09f831014057/output-build-script-build-script-build
./hinsdale-rust/target/release/.fingerprint/proc-macro2-d9df09f831014057/invoked.timestamp
./hinsdale-rust/target/release/.cargo-lock
./hinsdale-rust/target/release/build/crossbeam-utils-45f29218c69d7c20/build_script_build-45f29218c69d7c20.8faxcllbcwohsuf7od8yf73fr.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-45f29218c69d7c20/build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.1.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-45f29218c69d7c20/build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.2.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-45f29218c69d7c20/build_script_build-45f29218c69d7c20.build_script_build.8e8d9f49919393ba-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-45f29218c69d7c20/build_script_build-45f29218c69d7c20.d
./hinsdale-rust/target/release/build/proc-macro2-c48c6048dfa33246/build_script_build-c48c6048dfa33246.d7glbohkmmomo4i5tm9qt9ngd.rcgu.o
./hinsdale-rust/target/release/build/proc-macro2-c48c6048dfa33246/build_script_build-c48c6048dfa33246.d
./hinsdale-rust/target/release/build/proc-macro2-c48c6048dfa33246/build_script_build-c48c6048dfa33246.build_script_build.e2981aab9548ee41-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-c13674ff2823c202/build_script_build-c13674ff2823c202.build_script_build.821b4f46fec3f73e-cgu.1.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-c13674ff2823c202/build_script_build-c13674ff2823c202.build_script_build.821b4f46fec3f73e-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-c13674ff2823c202/build_script_build-c13674ff2823c202.9tbifjeedhals1vqvn19l06sp.rcgu.o
./hinsdale-rust/target/release/build/crossbeam-utils-c13674ff2823c202/build_script_build-c13674ff2823c202.d
./hinsdale-rust/target/release/build/serde_core-fa5211e5f031de8f/build_script_build-fa5211e5f031de8f.build_script_build.3cde03cf24fc2e76-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/serde_core-fa5211e5f031de8f/build_script_build-fa5211e5f031de8f.8xtxyus4rgwj76j7ywimwcbta.rcgu.o
./hinsdale-rust/target/release/build/serde_core-fa5211e5f031de8f/build_script_build-fa5211e5f031de8f.d
./hinsdale-rust/target/release/build/serde_core-fa5211e5f031de8f/build_script_build-fa5211e5f031de8f.build_script_build.3cde03cf24fc2e76-cgu.1.rcgu.o
./hinsdale-rust/target/release/build/proc-macro2-d9df09f831014057/build_script_build-d9df09f831014057.build_script_build.91070c1f187313cb-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/proc-macro2-d9df09f831014057/build_script_build-d9df09f831014057.8fkunb36uffpa2tbj4l4set3c.rcgu.o
./hinsdale-rust/target/release/build/proc-macro2-d9df09f831014057/build_script_build-d9df09f831014057.d
./hinsdale-rust/target/release/build/serde_core-1d66a51c9382cbce/build_script_build-1d66a51c9382cbce.build_script_build.f53f86e0f7d83184-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/serde_core-1d66a51c9382cbce/build_script_build-1d66a51c9382cbce.58j7hrc9xorh10sgjjuk76z89.rcgu.o
./hinsdale-rust/target/release/build/serde_core-1d66a51c9382cbce/build_script_build-1d66a51c9382cbce.build_script_build.f53f86e0f7d83184-cgu.1.rcgu.o
./hinsdale-rust/target/release/build/serde_core-1d66a51c9382cbce/build_script_build-1d66a51c9382cbce.d
./hinsdale-rust/target/release/build/quote-1959e5630d62c248/build_script_build-1959e5630d62c248.0upenhz6afc3axqosb6cmim0u.rcgu.o
./hinsdale-rust/target/release/build/quote-1959e5630d62c248/build_script_build-1959e5630d62c248.build_script_build.9610ffc2a6b41426-cgu.0.rcgu.o
./hinsdale-rust/target/release/build/quote-1959e5630d62c248/build_script_build-1959e5630d62c248.d
./hinsdale-rust/target/release/build/quote-043d932396c92697/build_script_build-043d932396c92697.d
./hinsdale-rust/target/release/build/quote-043d932396c92697/build_script_build-043d932396c92697.aue97mcj8isorrsatzpkqjtd4.rcgu.o
./hinsdale-rust/target/release/build/quote-043d932396c92697/build_script_build-043d932396c92697.build_script_build.802afd38297365fa-cgu.0.rcgu.o
./hinsdale-rust/target/CACHEDIR.TAG
./hinsdale-rust/target/.rustc_info.json
./hinsdale-rust/Cargo.toml
./hinsdale-rust/Cargo.lock
./tests/test_build.py
./vault/.env.backup
./docs/REPOSITORY_CODEBASE_ANALYSIS.md
./.env.example
./.gitignore
./flashloan_terminal_reference.py
./modules/__init__.py
./modules/hinsdale/hinsdale.py
./modules/intelligence/trading_agent.py
./modules/intelligence/autonomy.py
./modules/intelligence/memory.py
./modules/intelligence/swarm_orchestrator.py
./modules/intelligence/__init__.py
./modules/ai/ppo_engine.py
./modules/ai/composite_brain.py
./modules/ai/thompson_engine.py
./modules/ai/ukf_engine.py
./modules/ai/__init__.py
./modules/ai/cma_es_engine.py
./modules/ai/memory_store.py
./modules/scanner/price_fetcher.py
./modules/scanner/route_finder.py
./modules/scanner/opportunity_scorer.py
./modules/scanner/__init__.py
./modules/scanner/mempool_watcher.py
./modules/scanner/pool_registry.py
./modules/hotswap/controller.py
./modules/hotswap/loader.py
./modules/hotswap/__init__.py
./modules/ghost/db.py
./modules/ghost/rpc_builder.py
./modules/ghost/headers.py
./modules/ghost/proxy.py
./modules/ghost/__init__.py
./modules/ghost/migrate_keystore.py
./modules/ghost/keystore.py
./modules/ghost/jitter.py
./modules/engine/risk_manager.py
./modules/engine/price_cache.py
./modules/engine/risk_manager.pyx
./modules/engine/compiler/__init__.py
./modules/engine/compiler/solidity_engine.py
./modules/engine/compiler/contract_registry.py
./modules/engine/compiler/calldata_builder.py
./modules/engine/portfolio.py
./modules/engine/market_data.py
./modules/engine/dex/__init__.py
./modules/engine/dex/uniswap_v3.py
./modules/engine/dex/sushiswap.py
./modules/engine/dex/liquidity_monitor.py
./modules/engine/resilient_price_engine.py
./modules/engine/__init__.py
./modules/engine/strategies/__init__.py
./modules/engine/strategies/mean_reversion.py
./modules/engine/strategies/mean_reversion.pyx
./modules/engine/execution/swap_executor.py
./modules/engine/execution/__init__.py
./modules/engine/execution/executor.py
./modules/engine/execution/web3_executor.py
./modules/engine/arbitrage/arbitrage_scanner.py
./modules/engine/arbitrage/__init__.py
./modules/engine/portfolio.pyx
./modules/engine/mainnet/transaction_manager.py
./modules/engine/mainnet/alchemy_client.py
./modules/engine/mainnet/__init__.py
./modules/execution/balance_verifier.py
./modules/execution/event_decoder.py
./modules/execution/tx_verifier.py
./modules/execution/reorg_monitor.py
./modules/execution/__init__.py
./modules/execution/production_executor.py
./modules/execution/tx_simulator.py
./modules/compiler/compiler.py
./modules/compiler/solidity_engine.py
./modules/compiler/__init__.py
./modules/compiler/contract_registry.py
./modules/compiler/calldata_builder.py
./modules/executor/__init__.py
./modules/executor/circuit_breaker.py
./modules/executor/flash_loan.py
./modules/executor/execution_router.py
./modules/executor/tx_monitor.py
./modules/nexus_arb/ppo_agent.py
./modules/nexus_arb/per_replay.py
./modules/nexus_arb/kalman_filter.py
./modules/nexus_arb/shapley_scorer.py
./modules/nexus_arb/cma_es.py
./modules/nexus_arb/math/__init__.py
./modules/nexus_arb/bellman_ford.py
./modules/nexus_arb/flash_loan_executor.py
./modules/nexus_arb/__init__.py
./modules/nexus_arb/thompson_sampling.py
./modules/nexus_arb/algorithms/ukf.py
./modules/nexus_arb/algorithms/thompson_sampling.py
./modules/nexus_arb/algorithms/__init__.py
./modules/nexus_arb/algorithms/cma_es.py
./modules/nexus_arb/algorithms/ppo.py
./modules/nexus_arb/algorithms/bellman_ford.py
./modules/nexus_arb/regime_classifier.py
./modules/core/trade_v2.py
./modules/core/intelligence_autonomy.py
./modules/core/bellman_ford_optimized.py
./modules/core/server_upgrades.py
./modules/core/agent_cognitive_layer.py
./modules/core/wallet_ops_cy.pyx
./modules/core/market_data_cy.pyx
./modules/core/agent_lifecycle.py
./modules/core/shared_mind_cy.pyx
./modules/core/watchdog_kernel_cy.c
./modules/core/ai_scoring.py
./modules/core/tools.py
./modules/core/rust_bridge.py
./modules/core/trade_v3.py
./modules/core/transaction_cy.c
./modules/core/watchdog_kernel_cy.pyx
./modules/core/trade.py
./modules/core/bellman_ford_cy.c
./modules/core/paper_trading_engine.py
./modules/core/market_data_cy.c
./modules/core/hardware_config.py
./modules/core/cython_imports.py
./modules/core/deploy_flash.py
./modules/core/aureon_shared_mind.py
./modules/core/cache.py
./modules/core/mev_protect.py
./modules/core/transaction_cy.pyx
./modules/core/config.py
./modules/core/wallet_ops_cy.c
./modules/core/shared_mind_cy.c
./modules/core/db_postgres.py
./modules/core/price_feed_cy.c
./modules/core/setup.py
./modules/core/data/aureon_backup_20260427.db
./modules/core/data/jdl_api_v2.db
./modules/core/data/jdl_api_v2.db-shm
./modules/core/data/aureon_backup_20260428.db
./modules/core/data/trades.csv
./modules/core/data/test_pt_lifecycle.db
./modules/core/data/jdl_mainnet.db-wal
./modules/core/data/server_err.txt
./modules/core/data/logs/api_v2.jsonl
./modules/core/data/logs/omnicore.err
./modules/core/data/logs/server_5001.err
./modules/core/data/logs/server.jsonl
./modules/core/data/aureon_backup_20260426.db
./modules/core/data/test_report.json
./modules/core/data/jdl_api_v2.db-wal
./modules/core/data/verify_upgrades.json
./modules/core/data/schema.sql
./modules/core/data/count_routes.py
./modules/core/data/server_out.txt
./modules/core/data/jdl_mainnet.db-shm
./modules/core/data/jdl_mainnet.db
./modules/core/data/debug_test.db
./modules/core/data/test_paper_trading.db
./modules/core/price_feed_cy.pyx
./modules/core/main.py
./modules/core/bellman_ford_cy.pyx
./modules/core/build/temp.win-amd64-cpython-314/Release/transaction_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/shared_mind_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/wallet_ops_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/price_feed_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/wallet_ops_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/bellman_ford_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/watchdog_kernel_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/bellman_ford_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/market_data_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/shared_mind_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/price_feed_cy.cp314-win_amd64.def
./modules/core/build/temp.win-amd64-cpython-314/Release/transaction_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/watchdog_kernel_cy.o
./modules/core/build/temp.win-amd64-cpython-314/Release/market_data_cy.o
./modules/core/db_manager.py
./modules/core/shared_mind.py
./modules/core/watchdog_kernel.py
./modules/core/parallel_scanner.py
./modules/core/main_v3.py
./modules/core/status.py
./modules/core/websocket_bridge.py
./modules/core/main_v2.py
./modules/core/rust_core/Cargo.lock
./modules/core/rust_core/Cargo.toml
./modules/core/rust_core/src/lib.rs
./modules/core/rust_core/src/transaction.rs
./modules/core/rust_core/src/wallet.rs
./modules/core/rust_core/src/shared_mind.rs
./modules/core/rust_core/src/bellman_ford.rs
./modules/core/rust_core/src/price_feed.rs
./modules/core/rust_core/src/watchdog.rs
./modules/core/main_v4.py
./modules/core/paper_agent_loop.py
./modules/contracts/AureonFlashLoanReceiver.sol
./modules/contracts/ArbitrageLib.sol
./modules/contracts/AureonFlashLoanFactory.sol
./modules/algorithms/alg_005_unscented_kalman_filter.py
./modules/algorithms/__init__.py
./modules/algorithms/alg_016_q_learning.py
./modules/algorithms/alg_019_sage_husa_kalman.py
./modules/algorithms/alg_011_markowitz_cvar.py
./modules/algorithms/alg_002_newton_raphson_amm.py
./modules/algorithms/alg_004_ppo_agent.py
./modules/algorithms/alg_008_hmm_viterbi.py
./modules/algorithms/alg_009_hawkes_process.py
./modules/algorithms/alg_020_bayesian_structural_ts.py
./modules/algorithms/alg_015_black_scholes_pde.py
./modules/algorithms/alg_018_convex_socp.py
./modules/algorithms/alg_017_monte_carlo_antithetic.py
./modules/algorithms/alg_001_spfa_bellman_ford.py
./modules/algorithms/alg_012_garch.py
./modules/algorithms/alg_003_differential_evolution.py
./modules/algorithms/alg_013_particle_filter.py
./modules/algorithms/alg_007_cma_es.py
./modules/algorithms/alg_010_kelly_criterion.py
./modules/algorithms/alg_006_thompson_sampling.py
./modules/algorithms/alg_014_ou_mle.py
./modules/watchdog/config.py
./modules/watchdog/event_bus.py
./modules/watchdog/__init__.py
./modules/watchdog/mind/shard.py
./modules/watchdog/mind/consensus.py
./modules/watchdog/mind/__init__.py
./modules/watchdog/mind/sync.py
./modules/watchdog/mind/core.py
./modules/watchdog/healing/actions.py
./modules/watchdog/healing/__init__.py
./modules/watchdog/agents/db_agent.py
./modules/watchdog/agents/__init__.py
./modules/watchdog/agents/service_agent.py
./modules/watchdog/agents/file_agent.py
./modules/watchdog/agents/resource_agent.py
./modules/watchdog/agents/process_agent.py
./modules/watchdog/agents/trade_agent.py
./modules/watchdog/agents/base.py
./modules/watchdog/registry.py
./modules/watchdog/dashboard.py
./modules/watchdog/kernel.py
./requirements.txt
./hinsdale_terminal.py
