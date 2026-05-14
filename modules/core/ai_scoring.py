"""
Upgrade 9: AI-predicted opportunity scoring via OmniCore Gemini kernel.
"""
import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OMNICORE_URL = os.getenv("OMNICORE_URL", "http://127.0.0.1:3003")

class OpportunityScorer:
    def __init__(self):
        self._history = []
        self._model = None

    def _init_gemini(self):
        if not self._model and GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=GEMINI_API_KEY)
                self._model = genai.GenerativeModel("gemini-2.0-flash")
                logger.info("Gemini model initialized for opportunity scoring")
            except Exception as e:
                logger.warning(f"Gemini init failed: {e}")

    async def score_opportunity(self, opportunity: dict) -> float:
        self._init_gemini()
        if not self._model:
            return self._heuristic_score(opportunity)

        prompt = f"""Score this arbitrage opportunity 0-100 based on likelihood of execution success:
Chain: {opportunity.get('chain')}
Profit USD: {opportunity.get('profit_usd')}
Gas Cost USD: {opportunity.get('gas_cost_usd')}
Slippage: {opportunity.get('slippage_bps')} bps
Liquidity Depth: {opportunity.get('liquidity_depth')}
Route Length: {opportunity.get('route_length')} hops
Historical Success Rate: {self._calculate_history_success(opportunity)}
Return only a number 0-100."""
        try:
            resp = await self._model.generate_content_async(prompt)
            score = float(resp.text.strip())
            return max(0.0, min(100.0, score))
        except Exception as e:
            logger.debug(f"Gemini scoring failed: {e}")
            return self._heuristic_score(opportunity)

    def _heuristic_score(self, opp: dict) -> float:
        profit = opp.get("profit_usd", 0)
        gas = opp.get("gas_cost_usd", 1)
        slippage = opp.get("slippage_bps", 0)
        liquidity = opp.get("liquidity_depth", 0)
        route_len = opp.get("route_length", 2)

        if profit <= 0 or gas <= 0:
            return 0.0

        profit_ratio = profit / gas
        score = 0.0
        if profit_ratio > 5.0:
            score += 40
        elif profit_ratio > 2.0:
            score += 25
        else:
            score += 10

        if slippage < 10:
            score += 20
        elif slippage < 50:
            score += 10

        if liquidity > 100000:
            score += 20
        elif liquidity > 10000:
            score += 10

        if route_len <= 2:
            score += 20
        elif route_len <= 3:
            score += 10

        hist = self._calculate_history_success(opp)
        score += hist * 10

        return min(100.0, score)

    def _calculate_history_success(self, opp: dict) -> float:
        if not self._history:
            return 0.5
        chain = opp.get("chain")
        pair = opp.get("pair", "")
        relevant = [h for h in self._history[-100:]
                     if h.get("chain") == chain and h.get("pair") == pair]
        if not relevant:
            return 0.5
        successes = sum(1 for h in relevant if h.get("success"))
        return successes / len(relevant) if relevant else 0.5

    def record_result(self, opportunity: dict, success: bool, profit: float = 0.0):
        self._history.append({
            "chain": opportunity.get("chain"),
            "pair": opportunity.get("pair"),
            "success": success,
            "profit": profit,
            "timestamp": __import__("time").time(),
        })
        if len(self._history) > 1000:
            self._history = self._history[-500:]

scorer = OpportunityScorer()
