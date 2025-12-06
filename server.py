# server.py
import os
import logging
from typing import Optional

import httpx
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse

# --------- تنظیمات لاگ ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [proxy] %(message)s",
)
logger = logging.getLogger("qts_proxy")

# --------- تنظیمات Upstream ها ----------
BINANCE_FAPI_URL = os.getenv("BINANCE_FAPI_URL", "https://fapi.binance.com")
BITUNIX_FUTURES_URL = os.getenv("BITUNIX_FUTURES_URL", "https://fapi.bitunix.com")

TIMEOUT = float(os.getenv("QTS_PROXY_TIMEOUT", "5.0"))

app = FastAPI(
    title="QTS DataProxy v1",
    version="1.0.0",
    description="Lightweight data proxy for QTS (Binance / Bitunix klines + depth).",
)


# --------- ابزار مشترک برای درخواست HTTP ----------

async def _forward_get_json(
    url: str,
    params: dict,
    timeout: float = TIMEOUT,
) -> JSONResponse:
    """
    درخواست GET به upstream، برمی‌گرداند JSON خام همان صرافی.
    """
    logger.info("Proxy GET | url=%s | params=%s", url, params)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(
                url,
                params=params,
                headers={
                    "User-Agent": "QTS-DataProxy/1.0",
                    "Accept": "application/json",
                },
            )
    except httpx.RequestError as exc:
        logger.error("Upstream request error: %s", exc)
        raise HTTPException(status_code=502, detail="Upstream connection error")

    if resp.status_code != 200:
        logger.error("Upstream HTTP %s | body=%s", resp.status_code, resp.text)
        raise HTTPException(
            status_code=502,
            detail=f"Upstream HTTP {resp.status_code}: {resp.text[:200]}",
        )

    try:
        data = resp.json()
    except ValueError:
        logger.error("Invalid JSON from upstream: %s", resp.text[:200])
        raise HTTPException(status_code=502, detail="Invalid JSON from upstream")

    return JSONResponse(content=data)


# --------- Endpoints عمومی ----------

@app.get("/health")
async def health():
    return {"status": "ok", "service": "QTS_DataProxy_v1"}


# =========================
#   BINANCE FUTURES
# =========================

@app.get("/binance/fapi/klines")
async def binance_fapi_klines(
    symbol: str = Query(..., description="e.g. BTCUSDT"),
    interval: str = Query("1m", description="e.g. 1m, 5m, 15m"),
    limit: int = Query(200, ge=1, le=1500),
):
    """
    رو‌به‌روی `/fapi/v1/klines` بایننس.
    """
    url = f"{BINANCE_FAPI_URL}/fapi/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    return await _forward_get_json(url, params)


@app.get("/binance/fapi/depth")
async def binance_fapi_depth(
    symbol: str = Query(..., description="e.g. BTCUSDT"),
    limit: int = Query(50, ge=5, le=500),
):
    """
    رو‌به‌روی `/fapi/v1/depth` بایننس برای Orderbook.
    """
    url = f"{BINANCE_FAPI_URL}/fapi/v1/depth"
    params = {"symbol": symbol, "limit": limit}
    return await _forward_get_json(url, params)


# =========================
#   BITUNIX FUTURES (اختیاری)
# =========================

@app.get("/bitunix/futures/klines")
async def bitunix_futures_klines(
    symbol: str = Query(..., description="e.g. BTCUSDT"),
    interval: str = Query("1m", description="e.g. 1m, 5m, 15m"),
    limit: int = Query(200, ge=1, le=1500),
):
    """
    پروکسی برای `/api/v1/klines` بیتونیکس (اگر روزی استیبل شد).
    """
    url = f"{BITUNIX_FUTURES_URL}/api/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    return await _forward_get_json(url, params)


@app.get("/bitunix/futures/depth")
async def bitunix_futures_depth(
    symbol: str = Query(..., description="e.g. BTCUSDT"),
    limit: int = Query(50, ge=5, le=500),
):
    """
    پروکسی برای `/api/v1/depth` بیتونیکس (اگر داشت).
    """
    url = f"{BITUNIX_FUTURES_URL}/api/v1/depth"
    params = {"symbol": symbol, "limit": limit}
    return await _forward_get_json(url, params)
