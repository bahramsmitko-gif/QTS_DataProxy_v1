import os
import json
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

# --------------------------------------------
# QTS DataProxy v1 – Render Compatible Version
# --------------------------------------------

app = Flask(__name__)
CORS(app)

# Timeouts to prevent Render from hanging
TIMEOUT = 7


# ------------------------------
# Helper: Safe HTTP GET request
# ------------------------------
def safe_get(url, params=None, headers=None):
    try:
        r = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json(), None
    except Exception as e:
        return None, str(e)


# ----------------------------------------------------
# 1) Binance Futures Klines (QTS uses this heavily)
# ----------------------------------------------------
@app.route("/binance/klines", methods=["GET"])
def binance_klines():
    symbol = request.args.get("symbol")
    interval = request.args.get("interval", "1m")
    limit = request.args.get("limit", "200")

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    url = "https://fapi.binance.com/fapi/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}

    data, err = safe_get(url, params)
    if err:
        return jsonify({"error": err}), 500

    return jsonify(data)


# ----------------------------------------------------
# 2) Binance Futures Price / Ticker
# ----------------------------------------------------
@app.route("/binance/ticker", methods=["GET"])
def binance_ticker():
    symbol = request.args.get("symbol")

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    url = "https://fapi.binance.com/fapi/v1/ticker/price"
    params = {"symbol": symbol}

    data, err = safe_get(url, params)
    if err:
        return jsonify({"error": err}), 500

    return jsonify(data)


# ----------------------------------------------------
# 3) Bitunix Futures Klines
# ----------------------------------------------------
@app.route("/bitunix/klines", methods=["GET"])
def bitunix_klines():
    symbol = request.args.get("symbol")
    interval = request.args.get("interval", "1m")
    limit = request.args.get("limit", "200")

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    url = "https://fapi.bitunix.com/api/v1/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}

    data, err = safe_get(url, params)
    if err:
        return jsonify({"error": err}), 500

    return jsonify(data)


# ----------------------------------------------------
# 4) Bitunix Orderbook Depth (for QTS Orderbook Engine)
# ----------------------------------------------------
@app.route("/bitunix/depth", methods=["GET"])
def bitunix_depth():
    symbol = request.args.get("symbol")
    limit = request.args.get("limit", "20")

    if not symbol:
        return jsonify({"error": "symbol is required"}), 400

    url = "https://fapi.bitunix.com/api/v1/depth"
    params = {"symbol": symbol, "limit": limit}

    data, err = safe_get(url, params)
    if err:
        return jsonify({"error": err}), 500

    return jsonify(data)


# ---------------------------------------
# Root test endpoint (for your debugging)
# ---------------------------------------
@app.route("/")
def home():
    return jsonify({"status": "QTS DataProxy v1 ONLINE", "service": "Render"})


# ---------------------------------------
# Render Entry Point
# ---------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
