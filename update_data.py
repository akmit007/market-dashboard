import json
from datetime import datetime, timezone, timedelta
import yfinance as yf

IST = timezone(timedelta(hours=5, minutes=30))

INDICES = {
    # Sectoral
    "Bank": ("^NSEBANK", "Sector"),
    "IT": ("^CNXIT", "Sector"),
    "Pharma": ("^CNXPHARMA", "Sector"),
    "Auto": ("^CNXAUTO", "Sector"),
    "FMCG": ("^CNXFMCG", "Sector"),
    "Metal": ("^CNXMETAL", "Sector"),
    "Realty": ("^CNXREALTY", "Sector"),
    "Energy": ("^CNXENERGY", "Sector"),
    "PSU Bank": ("^NSEPSU", "Sector"),
    "Media": ("^NSEMEDIA", "Sector"),
    "Financial Services": ("^CNXFIN", "Sector"),
    # Thematic
    "Infra": ("^CNXINFRA", "Theme"),
    "MNC": ("^CNXMNC", "Theme"),
    "Commodities": ("^CNXCMDT", "Theme"),
    "PSE": ("^CNXPSE", "Theme"),
    "Consumption": ("^CNXCONSUM", "Theme"),
    "Service Sector": ("^CNXSERVICE", "Theme"),
    "Midcap 100": ("^NSEMDCP100", "Theme"),
}

def pct_change(series, lookback):
    if len(series) <= lookback:
        return None
    prev = series[-(lookback + 1)]
    curr = series[-1]
    if prev == 0:
        return None
    return ((curr - prev) / prev) * 100

def main():
    # Benchmark: Nifty 500
    bench_hist = yf.Ticker("^CRSLDX").history(period="6mo")["Close"].dropna()
    bench_list = bench_hist.tolist()
    b_d = pct_change(bench_list, 1) or 0.0
    b_w = pct_change(bench_list, 5) or 0.0
    b_m = pct_change(bench_list, 21) or 0.0
    b_q = pct_change(bench_list, 63) or 0.0
    b_prev_m = ((bench_list[-22] - bench_list[-43]) / bench_list[-43]) * 100 if len(bench_list) >= 43 else 0.0

    # Last 64 sessions for benchmark chart
    spark_64 = [round(float(x), 2) for x in bench_list[-64:]]

    sectors_out = []
    counts = {"LEADING": 0, "STRENGTHENING": 0, "WEAKENING": 0, "WEAKEST": 0}

    for name, (sym, cat) in INDICES.items():
        try:
            hist = yf.Ticker(sym).history(period="6mo")["Close"].dropna().tolist()
            if len(hist) < 44:
                continue
            d = (pct_change(hist, 1) or 0.0) - b_d
            w = (pct_change(hist, 5) or 0.0) - b_w
            m = (pct_change(hist, 21) or 0.0) - b_m
            q = (pct_change(hist, 63) or 0.0) - b_q
            prev_m = ((hist[-22] - hist[-43]) / hist[-43]) * 100 - b_prev_m
            m_chg = m - prev_m  # Vertical axis for quadrant matrix

            # Rotation State (matching PDF logic: M vs preceding M)
            if m >= 0 and m_chg >= 0:
                status = "LEADING"
            elif m < 0 and m_chg >= 0:
                status = "STRENGTHENING"
            elif m >= 0 and m_chg < 0:
                status = "WEAKENING"
            else:
                status = "WEAKEST"

            counts[status] += 1
            raw_score = 50 + (0.15 * d + 0.35 * w + 0.30 * m + 0.20 * q) * 4.5
            score = round(max(0, min(100, raw_score)), 1)

            sectors_out.append({
                "name": name,
                "category": cat,
                "close": round(float(hist[-1]), 2),
                "d": round(d, 2),
                "w": round(w, 2),
                "m": round(m, 2),
                "q": round(q, 2),
                "m_chg": round(m_chg, 2),
                "score": score,
                "status": status
            })
        except Exception:
            continue

    sectors_out.sort(key=lambda x: x["score"], reverse=True)

    payload = {
        "last_updated": datetime.now(IST).strftime("%d %b %Y %H:%M IST"),
        "benchmark": {
            "name": "NIFTY 500",
            "close": round(float(bench_list[-1]), 2),
            "d": round(b_d, 2),
            "sparkline": spark_64
        },
        "snapshot": counts,
        "total": len(sectors_out),
        "sectors": sectors_out
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

if __name__ == "__main__":
    main()
