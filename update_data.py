import json
from datetime import datetime, timezone, timedelta
import yfinance as yf

IST = timezone(timedelta(hours=5, minutes=30))

INDICES = {
    "Nifty Bank": "^NSEBANK",
    "Nifty IT": "^CNXIT",
    "Nifty Pharma": "^CNXPHARMA",
    "Nifty Auto": "^CNXAUTO",
    "Nifty FMCG": "^CNXFMCG",
    "Nifty Metal": "^CNXMETAL",
    "Nifty Realty": "^CNXREALTY",
    "Nifty Energy": "^CNXENERGY",
}

def calc_returns(ticker_symbol):
    try:
        hist = yf.Ticker(ticker_symbol).history(period="3mo")
        if len(hist) < 22:
            return None
        closes = hist["Close"].dropna().tolist()
        last = closes[-1]
        d = ((last - closes[-2]) / closes[-2]) * 100 if len(closes) >= 2 else 0
        w = ((last - closes[-6]) / closes[-6]) * 100 if len(closes) >= 6 else 0
        m = ((last - closes[-22]) / closes[-22]) * 100 if len(closes) >= 22 else 0
        return round(last, 2), round(d, 2), round(w, 2), round(m, 2)
    except Exception:
        return None

def get_status(d, w, m):
    if m > 0 and w >= 0:
        return "LEADING"
    if m > 0 and w < 0:
        return "WEAKENING"
    if m <= 0 and w >= 0:
        return "STRENGTHENING"
    return "WEAKEST"

def main():
    bench = calc_returns("^CRSLDX")
    sectors_out = []

    for name, sym in INDICES.items():
        res = calc_returns(sym)
        if res:
            close, d, w, m = res
            sectors_out.append({
                "name": name,
                "close": close,
                "d": d,
                "w": w,
                "m": m,
                "status": get_status(d, w, m)
            })

    payload = {
        "last_updated": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        "benchmark": {
            "name": "NIFTY 500",
            "close": bench[0] if bench else 0,
            "d": bench[1] if bench else 0
        },
        "sectors": sectors_out
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

if __name__ == "__main__":
    main()
