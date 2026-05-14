sup_status = self._supervisor.status() if self._supervisor else {}
pe_stats   = self._price_engine.stats() if self._price_engine else {}

return {
    "status":       "ok",
    "eth_price":    eth_price,
    "action":       action,
    "portfolio":    portfolio.summary(),
    "cache_stats":  price_cache.stats(),
    "price_engine": pe_stats,
    "sup_status":   sup_status,   # ← add this
    "sidecars": {
        "dex_ok": self._supervisor.dex_ok() if self._supervisor else False,
        "tx_ok":  self._supervisor.tx_ok()  if self._supervisor else False,
    },
}