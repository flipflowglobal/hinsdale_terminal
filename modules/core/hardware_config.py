"""
Upgrade 10: Hardware-aware auto-configuration.
Detects CPU cores, RAM, and tunes scanning/memory parameters.
"""
import os
import multiprocessing
import json
import logging

logger = logging.getLogger(__name__)

_HW_CACHE = None

def detect_hardware():
    global _HW_CACHE
    if _HW_CACHE:
        return _HW_CACHE

    import psutil
    cpu_count = multiprocessing.cpu_count()
    cpu_freq = psutil.cpu_freq()
    ram_gb = psutil.virtual_memory().total / (1024 ** 3)
    has_gpu = False
    try:
        import GPUtil
        gpus = GPUtil.getGPUs()
        has_gpu = len(gpus) > 0
    except Exception:
        pass

    config = {
        "cpu_cores": cpu_count,
        "cpu_freq_mhz": cpu_freq.max if cpu_freq else 0,
        "ram_gb": round(ram_gb, 1),
        "has_gpu": has_gpu,
        "scan_workers": max(1, min(cpu_count * 2, 12)),
        "db_pool_size": max(2, min(cpu_count * 2, 10)),
        "cache_ttl": 15 if ram_gb > 4 else 30,
        "max_connections": max(10, cpu_count * 5),
    }

    logger.info(f"Hardware config: {json.dumps(config)}")
    _HW_CACHE = config
    return config

def get_scan_workers():
    return detect_hardware()["scan_workers"]

def get_db_pool_size():
    return detect_hardware()["db_pool_size"]

def get_cache_ttl():
    return detect_hardware()["cache_ttl"]

def get_max_connections():
    return detect_hardware()["max_connections"]

def auto_tune():
    hw = detect_hardware()
    os.environ.setdefault("SCAN_WORKERS", str(hw["scan_workers"]))
    os.environ.setdefault("DB_POOL_SIZE", str(hw["db_pool_size"]))
    os.environ.setdefault("CACHE_TTL_SECONDS", str(hw["cache_ttl"]))
    os.environ.setdefault("MAX_CONNECTIONS", str(hw["max_connections"]))
    return hw
