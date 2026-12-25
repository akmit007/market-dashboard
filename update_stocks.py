"""Stock scanner for Market Command Centre (created by Amit). Writes stocks.json."""
import io, json, time, urllib.request, warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf

# Edit freely. Keys must match the group names in data.json. Symbols are NSE symbols.
GROUPS = {
 "Bank": ["HDFCBANK","ICICIBANK","SBIN","KOTAKBANK","AXISBANK","INDUSINDBK","BANKBARODA","PNB","CANBK","FEDERALBNK","IDFCFIRSTB","AUBANK","BANDHANBNK"],
 "Pharma": ["SUNPHARMA","DRREDDY","CIPLA","DIVISLAB","LUPIN","ZYDUSLIFE","AUROPHARMA","TORNTPHARM","ALKEM","MANKIND","GLENMARK","BIOCON","LAURUSLABS"],
 "IT": ["TCS","INFY","HCLTECH","WIPRO","TECHM","LTIM","PERSISTENT","COFORGE","MPHASIS","OFSS","CYIENT","KPITTECH"],
 "FMCG": ["HINDUNILVR","ITC","NESTLEIND","BRITANNIA","DABUR","MARICO","GODREJCP","COLPAL","TATACONSUM","VBL","EMAMILTD"],
 "Auto": ["MARUTI","M&M","BAJAJ-AUTO","EICHERMOT","HEROMOTOCO","TVSMOTOR","ASHOKLEY","BOSCHLTD","MRF","BALKRISIND","MOTHERSON","UNOMINDA","SONACOMS"],
 "Realty": ["DLF","GODREJPROP","OBEROIRLTY","PRESTIGE","PHOENIXLTD","LODHA","BRIGADE"],
 "Energy": ["RELIANCE","ONGC","NTPC","POWERGRID","COALINDIA","IOC","BPCL","GAIL","TATAPOWER","ADANIGREEN","HINDPETRO","OIL","PETRONET"],
 "PSE": ["NTPC","POWERGRID","ONGC","COALINDIA","BEL","HAL","IOC","GAIL","SAIL","RVNL","IRCTC","NMDC","PFC","RECLTD","NHPC"],
 "MNC": ["NESTLEIND","HINDUNILVR","ABB","SIEMENS","BOSCHLTD","COLPAL","PGHH","GILLETTE","SANOFI","CUMMINSIND","SKFINDIA","WHIRLPOOL"],
 "Infra": ["LT","ADANIPORTS","ULTRACEMCO","SHREECEM","AMBUJACEM","KEC","NCC","IRB","RVNL","CONCOR","GMRAIRPORT"],
 "Consumption": ["HINDUNILVR","ITC","TITAN","TRENT","DMART","ASIANPAINT","BAJAJ-AUTO","MARUTI","M&M","NESTLEIND","BRITANNIA","JUBLFOOD","DABUR","PAGEIND","VBL"],
 "Metal": ["TATASTEEL","JSWSTEEL","HINDALCO","VEDL","JINDALSTEL","SAIL","NMDC","NATIONALUM","APLAPOLLO","HINDZINC","JSL"],
}
BENCH = ["^CRSLDX", "^NSEI"]
warnings.filterwarnings("ignore")
EQUITY_URLS = ["https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
               "https://archives.nseindia.com/content/equities/EQUITY_L.csv"]
MIN_MCAP_CR = 500        # market cap floor, in crore rupees
MIN_TURNOVER_CR = 0.25   # skip stocks whose 50-day average daily traded value is below this (crore rupees)
ACTIVE = ("Breakout", "Near breakout", "Pullback", "Early recovery")


def download(tickers):
    out = {}
    for i in range(0, len(tickers), 100):
        batch, df = tickers[i:i + 100], None
        for _ in range(3):
            try:
                df = yf.download(batch, period="15mo", interval="1d", auto_adjust=True,
                                 group_by="ticker", progress=False, threads=True)
                break
            except Exception as e:
                print("retry:", e); time.sleep(5)
        if df is None or df.empty:
            continue
        for t in batch:
            try:
                x = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                x = x.dropna(subset=["Close"])
                if len(x):
                    out[t] = x
            except KeyError:
                pass
    return out


def analyze(sym, df, bench):
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    n = len(c)
    if n < 130:
        return None
    close = float(c.iloc[-1])
    ret = lambda s, k: float(s.iloc[-1] / s.iloc[-1 - k] - 1) if len(s) > k else None
    num = den = 0.0
    for k, w in ((63, .4), (126, .2), (189, .2), (252, .2)):
        a, b = ret(c, k), ret(bench, k)
        if a is not None and b is not None:
            num += w * (a - b); den += w
    if den == 0:
        return None
    e20, e50, e200 = (c.ewm(span=k, adjust=False).mean() for k in (20, 50, 200))
    E20, E50, E200 = float(e20.iloc[-1]), float(e50.iloc[-1]), float(e200.iloc[-1])
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])
    hi55, hi52 = float(h.iloc[-56:-1].max()), float(h.iloc[-252:].max())
    avgv = float(v.iloc[-21:-1].mean()) or 1.0
    volx = float(v.iloc[-1]) / avgv
    up = n >= 200 and close > E50 > E200

    ref, setup = close, "–"
    if close > hi55 * 1.05 and close > E50:
        setup = "Extended"
    elif close >= hi55 and close > E50:
        setup, ref = "Breakout", hi55
    elif up and hi55 * 0.97 <= close < hi55:
        setup, ref = "Near breakout", hi55
    elif up and abs(close / E20 - 1) <= 0.02:
        setup = "Pullback"
    elif close > E50 and (c.iloc[-6:-1] < e50.iloc[-6:-1]).any() and E50 >= float(e50.iloc[-6]) * 0.995:
        setup = "Early recovery"

    stop = max(float(l.iloc[-10:].min()), ref - 3 * atr)
    if stop >= ref:
        stop = ref - 2 * atr
    k = sum([close > E20, E20 > E50, close > E50, n >= 200 and E50 > E200])
    prox = 20 * min(max(1 - ((hi52 - close) / hi52) / 0.25, 0), 1)
    vt = float(v.iloc[-10:].mean()) / (float(v.iloc[-50:].mean()) or 1.0)
    rest = 25 * k / 4 + prox + 15 * min(max((vt - 0.8) / 0.7, 0), 1)
    return {"s": sym, "rs_raw": num / den, "_rest": rest, "close": round(close, 2),
            "d": round((ret(c, 1) or 0) * 100, 2), "w": round((ret(c, 5) or 0) * 100, 2),
            "m": round((ret(c, 21) or 0) * 100, 2), "setup": setup,
            "ref": round(ref, 2), "stop": round(stop, 2), "risk": round((ref - stop) / ref * 100, 1),
            "volx": round(volx, 2), "from_high": round((close / hi52 - 1) * 100, 1)}


def load_universe():
    for u in EQUITY_URLS:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
            df = pd.read_csv(io.StringIO(txt))
            df.columns = [c.strip() for c in df.columns]
            df = df[df["SERIES"].str.strip().isin(["EQ", "BE"])]
            syms = sorted(set(df["SYMBOL"].str.strip()))
            if len(syms) > 1000:
                return syms
        except Exception as e:
            print("universe failed:", u, e)
    return None


CACHE_FILE = "mcap_cache.json"
DEADLINE = time.time() + 25 * 60


def mcap_inr(sym):
    t = yf.Ticker(sym + ".NS")
    for k in range(2):
        if time.time() > DEADLINE:
            return None
        try:
            m = t.fast_info["market_cap"]
            if m:
                return float(m)
        except Exception:
            pass
        try:
            m = t.info.get("marketCap")
            if m:
                return float(m)
        except Exception:
            pass
        time.sleep(1.5 * (k + 1))
    return None


def load_cache():
    try:
        with open(CACHE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def main():
    grouped = {s for g in GROUPS.values() for s in g}
    universe = load_universe()
    if universe is None:
        print("NSE list unavailable, using the group stocks only")
        universe = []
    symbols = sorted(set(universe) | grouped)
    data = download([s + ".NS" for s in symbols])
    bench = None
    for b in BENCH:
        try:
            hist = yf.Ticker(b).history(period="15mo", auto_adjust=True)["Close"].dropna()
            if len(hist) > 250:
                bench = hist; break
        except Exception as e:
            print("benchmark failed:", b, e)
    if bench is None:
        raise SystemExit("benchmark missing, keeping old stocks.json")
    cands = []
    for s in symbols:
        df = data.get(s + ".NS")
        if df is None or len(df) < 130:
            continue
        turnover = float((df["Close"] * df["Volume"]).iloc[-50:].mean()) / 1e7
        if turnover >= MIN_TURNOVER_CR:
            cands.append(s)
    print(len(symbols), "symbols,", len(data), "with price data,", len(cands), "after liquidity filter")
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    cache = load_cache()
    last = {s: float(data[s + ".NS"]["Close"].iloc[-1]) for s in cands}

    def stale(s):
        e = cache.get(s)
        return e is None or (today - datetime.strptime(e[1], "%Y-%m-%d").date()).days > 30

    for workers, pause in ((4, 0), (2, 30)):
        todo = [s for s in cands if stale(s)]
        if not todo:
            break
        time.sleep(pause)
        with ThreadPoolExecutor(workers) as ex:
            for s, m in zip(todo, ex.map(mcap_inr, todo)):
                if m:
                    cache[s] = [m / last[s], str(today)]
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f, separators=(",", ":"))
    caps = {s: (cache[s][0] * last[s] / 1e7 if s in cache else None) for s in cands}
    got = sum(v is not None for v in caps.values())
    print("market cap known for", got, "of", len(cands))
    if not cands or got < 0.75 * len(cands):
        raise SystemExit("market cap coverage too low, progress saved, run again. Keeping old stocks.json")
    rows = []
    for s in cands:
        mc = caps[s]
        if mc is None or mc < MIN_MCAP_CR:
            continue
        r = analyze(s, data[s + ".NS"], bench)
        if r:
            r["mcap"] = int(round(mc)); rows.append(r)
    if len(rows) < 20:
        raise SystemExit("too little data, keeping old stocks.json")
    pr = pd.Series([r["rs_raw"] for r in rows]).rank(pct=True) * 98 + 1
    for r, p in zip(rows, pr):
        r["rs"] = int(round(p))
        r["score"] = int(round(0.4 * r["rs"] + r.pop("_rest")))
        r.pop("rs_raw")
        r["groups"] = [g for g, lst in GROUPS.items() if r["s"] in lst] or ["Unclassified"]
    now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y %H:%M IST")
    with open("stocks.json", "w", encoding="utf-8") as f:
        json.dump({"last_updated": now, "universe": len(rows), "scanned": len(symbols), "min_mcap_cr": MIN_MCAP_CR, "mcap_missing": len(cands) - got,
                   "stocks": rows}, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", len(rows), "stocks")


if __name__ == "__main__":
    main()
