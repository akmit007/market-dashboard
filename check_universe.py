"""Test only: can GitHub reach NSE's full stock list, and how fast is yfinance? Changes no data."""
import time, urllib.request
import yfinance as yf

URLS = [
 "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv",
 "https://archives.nseindia.com/content/equities/EQUITY_L.csv",
 "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv",
 "https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv",
]
for u in URLS:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            rows = r.read().decode("utf-8", "ignore").splitlines()
        print("OK  ", len(rows) - 1, "rows ->", u)
        print("     header:", rows[0][:100])
    except Exception as e:
        print("FAIL", u, "->", e)

syms = ["RELIANCE","TCS","INFY","HDFCBANK","ACE","CYIENT","BEML","SYRMA","JMA","ABB",
        "SBIN","GAIL","DLF","MANKIND","KIMS","CHALET","ZENTEC","VMART","SIGMAADV","UNOMINDA"]
t = time.time(); got = 0
for s in syms:
    try:
        mc = yf.Ticker(s + ".NS").fast_info["market_cap"]
        got += 1 if mc else 0
    except Exception as e:
        print("mcap fail", s, e)
print("market cap fetched for", got, "of", len(syms), "in", round(time.time() - t, 1), "sec")
t = time.time()
df = yf.download([s + ".NS" for s in syms], period="15mo", group_by="ticker", progress=False)
print("price download for", len(syms), "stocks took", round(time.time() - t, 1), "sec, rows:", len(df))
