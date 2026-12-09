from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import requests


def _get_json(url: str, timeout: int = 7):
    try:
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def obtener_todas_las_tasas() -> dict:
    tasas = {
        "bcv_usd": 0.0,
        "bcv_eur": 0.0,
        "paralelo_usd": 0.0,
        "paralelo_eur": 0.0,
        "binance_usdt": 0.0,
        "hora": datetime.now().strftime("%H:%M:%S"),
        "ok": False,
    }

    urls = {
        "dolares": "https://ve.dolarapi.com/v1/dolares",
        "euros": "https://ve.dolarapi.com/v1/euros",
        "dolarvzla": "https://rates.dolarvzla.com/bcv/current.json",
        "binance": "https://criptoya.com/api/binancep2p/USDT/VES/100",
    }

    with ThreadPoolExecutor(max_workers=4) as ex:
        futuros = {k: ex.submit(_get_json, url) for k, url in urls.items()}
        resultados = {k: f.result() for k, f in futuros.items()}

    # 1. Dólares (DolarAPI)
    dolares = resultados.get("dolares")
    if isinstance(dolares, list):
        for item in dolares:
            fuente = (item.get("fuente") or "").lower()
            prom = float(item.get("promedio") or 0)
            if fuente == "oficial" and prom > 0:
                tasas["bcv_usd"] = round(prom, 4)
            elif fuente == "paralelo" and prom > 0:
                tasas["paralelo_usd"] = round(prom, 4)

    # 2. Euros (DolarAPI)
    euros = resultados.get("euros")
    if isinstance(euros, list):
        for item in euros:
            fuente = (item.get("fuente") or "").lower()
            prom = float(item.get("promedio") or 0)
            if fuente == "oficial" and prom > 0:
                tasas["bcv_eur"] = round(prom, 4)
            elif fuente == "paralelo" and prom > 0:
                tasas["paralelo_eur"] = round(prom, 4)

    # 3. Respaldo BCV (DolarVZLA) si faltó alguno
    dv = resultados.get("dolarvzla")
    if isinstance(dv, dict) and "current" in dv:
        cur = dv["current"]
        if tasas["bcv_usd"] == 0 and cur.get("usd"):
            tasas["bcv_usd"] = round(float(cur["usd"]), 4)
        if tasas["bcv_eur"] == 0 and cur.get("eur"):
            tasas["bcv_eur"] = round(float(cur["eur"]), 4)

    # 4. Binance P2P USDT (CriptoYa)
    bin_data = resultados.get("binance")
    if isinstance(bin_data, dict):
        ask = float(bin_data.get("ask") or 0)
        bid = float(bin_data.get("bid") or 0)
        if ask > 0 and bid > 0:
            tasas["binance_usdt"] = round((ask + bid) / 2, 4)
        elif ask > 0 or bid > 0:
            tasas["binance_usdt"] = round(ask or bid, 4)

    tasas["ok"] = any(
        tasas[k] > 0 for k in ("bcv_usd", "bcv_eur", "paralelo_usd", "paralelo_eur", "binance_usdt")
    )
    return tasas