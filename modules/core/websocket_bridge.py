"""
Upgrade 5: WebSocket real-time dashboard bridge.
Broadcasts scan results, opportunities, and system status to connected dashboard clients.
"""
import os
import json
import asyncio
import logging
import threading
from typing import Set

logger = logging.getLogger(__name__)

WS_PORT = int(os.getenv("WS_PORT", "5003"))
_clients: Set = set()
_ws_loop: asyncio.AbstractEventLoop = None
_ws_loop_lock = threading.Lock()

async def handler(websocket):
    _clients.add(websocket)
    try:
        async for _ in websocket:
            pass
    finally:
        _clients.discard(websocket)

async def broadcast(event: str, data: dict):
    message = json.dumps({"event": event, "data": data, "ts": __import__("time").time()})
    dead = set()
    for ws in _clients:
        try:
            await ws.send(message)
        except Exception:
            dead.add(ws)
    _clients -= dead

async def start_ws_server():
    global _ws_loop
    with _ws_loop_lock:
        _ws_loop = asyncio.get_running_loop()
    try:
        import websockets
        async def serve():
            async with websockets.serve(handler, "0.0.0.0", WS_PORT, ping_interval=20):
                logger.info(f"WebSocket bridge on :{WS_PORT}")
                await asyncio.Future()
        await serve()
    except Exception as e:
        logger.warning(f"WebSocket server not started: {e}")

def _schedule_coro(coro):
    with _ws_loop_lock:
        loop = _ws_loop
    if loop is not None and loop.is_running():
        asyncio.run_coroutine_threadsafe(coro, loop)
    else:
        logger.warning("WebSocket loop not available, dropping message")

def notify_opportunity(chain, opportunity):
    _schedule_coro(broadcast("opportunity", {
        "chain": chain,
        "profit_usd": opportunity.get("profit_usd", 0),
        "pair": opportunity.get("pair", ""),
    }))

def notify_scan_update(chains_status: dict):
    _schedule_coro(broadcast("scan_update", chains_status))

def notify_trade(trade_data: dict):
    _schedule_coro(broadcast("trade", trade_data))
