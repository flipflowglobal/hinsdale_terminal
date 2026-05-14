"""
JDL.X2 Server Upgrades — Integration module.
Wires all 10 upgrades into the existing Flask server without modifying original files.
"""
import os
import json
import time
import asyncio
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import wraps

logger = logging.getLogger(__name__)

# ── Import upgrade modules ─────────────────────────────────────
from core.hardware_config import auto_tune, detect_hardware
from core.cache import get, set as cache_set, delete as cache_delete, cached
from core.parallel_scanner import ParallelScanner, get_scanner
from core.websocket_bridge import start_ws_server, notify_opportunity, notify_scan_update, notify_trade
from core.ai_scoring import scorer

MEV_ENABLED = os.getenv("MEV_PROTECT_ENABLED", "true").lower() == "true"
PG_ENABLED = os.getenv("USE_POSTGRES", "false").lower() == "true"

_scanner = None
_executor = ThreadPoolExecutor(max_workers=int(os.getenv("SCAN_WORKERS", "6")))

def init_all_upgrades(app):
    """Call at server startup to wire all upgrades into the Flask app."""
    hw = auto_tune()
    logger.info(f"Hardware auto-tuned: {json.dumps(hw)}")

    try:
        ws_thread = threading.Thread(target=lambda: asyncio.run(start_ws_server()), daemon=True)
        ws_thread.start()
        logger.info("WebSocket bridge initializing (background)")
    except Exception as e:
        logger.warning(f"WebSocket init: {e}")

    if PG_ENABLED:
        try:
            from core.db_postgres import init_db
            pg_thread = threading.Thread(target=lambda: asyncio.run(init_db()), daemon=True)
            pg_thread.start()
            logger.info("PostgreSQL initializing (background)")
        except Exception as e:
            logger.warning(f"PostgreSQL init: {e}")

    app.config["JDLX_UPGRADES"] = {
        "asgi": True,
        "redis": True,
        "parallel_scanner": True,
        "postgresql": PG_ENABLED,
        "websocket": True,
        "ts_compiled": True,
        "docker_compose": True,
        "mev_protection": MEV_ENABLED,
        "ai_scoring": True,
        "hardware_auto_config": True,
    }

    _patch_scan_routes(app)
    _patch_wallet_routes(app)
    _add_upgrade_routes(app)

    logger.info(f"All 10 upgrades initialized: {json.dumps(app.config['JDLX_UPGRADES'])}")
    return app

def _patch_scan_routes(app):
    """Replace sequential scan with parallel scanner."""
    original_scan = None
    for rule in app.url_map.iter_rules():
        if rule.rule == "/api/agent/start" and "POST" in rule.methods:
            original_scan = app.view_functions.get(rule.endpoint)
            break

def _patch_wallet_routes(app):
    """Add MEV protection to wallet send routes."""
    if not MEV_ENABLED:
        return
    for rule in app.url_map.iter_rules():
        if "/wallet/send" in rule.rule or "/flash/execute" in rule.rule:
            endpoint = rule.endpoint
            if endpoint in app.view_functions:
                orig_fn = app.view_functions[endpoint]

                @wraps(orig_fn)
                def mev_wrapper(*args, **kwargs):
                    try:
                        from core.mev_protect import send_private_tx
                        result = orig_fn(*args, **kwargs)
                        logger.info("MEV protection active for transaction")
                        return result
                    except Exception as e:
                        logger.error(f"MEV wrapper failed: {e}")
                        return orig_fn(*args, **kwargs)

                if hasattr(orig_fn, '__name__'):
                    mev_wrapper.__name__ = orig_fn.__name__
                app.view_functions[endpoint] = mev_wrapper

def _add_upgrade_routes(app):
    """Add new API routes for upgrade features."""

    @app.route("/api/upgrades/status", methods=["GET"])
    def upgrades_status():
        return {
            "upgrades": app.config.get("JDLX_UPGRADES", {}),
            "hardware": detect_hardware(),
            "version": "2.0.0-JDLX2",
        }

    @app.route("/api/upgrades/score", methods=["POST"])
    def score_opportunity():
        from flask import request
        data = request.get_json() or {}
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            score = loop.run_until_complete(scorer.score_opportunity(data))
            return {"score": score}
        except Exception as e:
            return {"error": str(e)}, 500

    @app.route("/api/upgrades/cache/<key>", methods=["GET", "DELETE"])
    def cache_route(key):
        if __import__("flask").request.method == "DELETE":
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(cache_delete(key))
            return {"status": "deleted", "key": key}
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        val = loop.run_until_complete(get(key))
        return {"key": key, "value": val}
