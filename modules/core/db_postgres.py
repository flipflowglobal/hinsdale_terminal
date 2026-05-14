"""
Upgrade 4: PostgreSQL async database layer with SQLite fallback.
"""
import os
import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "")
POSTGRES_ENABLED = bool(DATABASE_URL) and os.getenv("USE_POSTGRES", "false").lower() == "true"

_pool = None

async def get_pool():
    global _pool
    if not POSTGRES_ENABLED:
        return None
    if _pool is None:
        try:
            import asyncpg
            _pool = await asyncpg.create_pool(
                DATABASE_URL,
                min_size=2,
                max_size=int(os.getenv("DB_POOL_SIZE", "6")),
                command_timeout=10,
            )
            logger.info("PostgreSQL pool created")
        except Exception as e:
            logger.warning(f"PostgreSQL unavailable: {e}")
            return None
    return _pool

async def init_db():
    pool = await get_pool()
    if not pool:
        logger.info("Using SQLite (PostgreSQL not configured)")
        return False
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS opportunities (
                id BIGSERIAL PRIMARY KEY,
                chain TEXT NOT NULL,
                token_a TEXT,
                token_b TEXT,
                profit_usd DOUBLE PRECISION,
                gas_usd DOUBLE PRECISION,
                route TEXT,
                timestamp TIMESTAMPTZ DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS trades (
                id BIGSERIAL PRIMARY KEY,
                chain TEXT NOT NULL,
                tx_hash TEXT,
                profit_usd DOUBLE PRECISION,
                status TEXT,
                timestamp TIMESTAMPTZ DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS price_cache (
                pair TEXT PRIMARY KEY,
                price DOUBLE PRECISION,
                updated_at TIMESTAMPTZ DEFAULT NOW()
            );
        """)
    logger.info("PostgreSQL tables initialized")
    return True

async def insert_opportunity(chain, token_a, token_b, profit_usd, gas_usd, route):
    pool = await get_pool()
    if not pool:
        return
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO opportunities(chain,token_a,token_b,profit_usd,gas_usd,route) VALUES($1,$2,$3,$4,$5,$6)",
            chain, token_a, token_b, profit_usd, gas_usd, json.dumps(route),
        )

async def insert_trade(chain, tx_hash, profit_usd, status):
    pool = await get_pool()
    if not pool:
        return
    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO trades(chain,tx_hash,profit_usd,status) VALUES($1,$2,$3,$4)",
            chain, tx_hash, profit_usd, status,
        )

async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
