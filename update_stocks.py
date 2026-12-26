"""Stock scanner for Market Command Centre (created by Amit). Writes stocks.json."""
import io, json, time, urllib.request, warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf

# Edit freely. Keys must match the group names in data.json. Symbols are NSE symbols.
GROUPS = {  # Sectors
 "Bank": ["HDFCBANK","ICICIBANK","SBIN","KOTAKBANK","AXISBANK","INDUSINDBK","BANKBARODA","PNB","CANBK","FEDERALBNK","IDFCFIRSTB","AUBANK","BANDHANBNK"],
 "Pharma": ["SUNPHARMA","DRREDDY","CIPLA","DIVISLAB","LUPIN","ZYDUSLIFE","AUROPHARMA","TORNTPHARM","ALKEM","MANKIND","GLENMARK","BIOCON","LAURUSLABS"],
 "IT": ["TCS","INFY","HCLTECH","WIPRO","TECHM","PERSISTENT","COFORGE","MPHASIS","OFSS","CYIENT","KPITTECH","TATAELXSI","LTTS","SONATSOFTW"],
 "FMCG": ["HINDUNILVR","ITC","NESTLEIND","BRITANNIA","DABUR","MARICO","GODREJCP","COLPAL","TATACONSUM","VBL","EMAMILTD"],
 "Auto": ["MARUTI","M&M","BAJAJ-AUTO","EICHERMOT","HEROMOTOCO","TVSMOTOR","ASHOKLEY","ESCORTS","FORCEMOT"],
 "Realty": ["DLF","GODREJPROP","OBEROIRLTY","PRESTIGE","PHOENIXLTD","LODHA","BRIGADE","SOBHA","ANANTRAJ"],
 "Energy": ["RELIANCE","ONGC","NTPC","POWERGRID","COALINDIA","IOC","BPCL","GAIL","TATAPOWER","ADANIGREEN","HINDPETRO","OIL","PETRONET"],
 "Metal": ["TATASTEEL","JSWSTEEL","HINDALCO","VEDL","JINDALSTEL","SAIL","NMDC","NATIONALUM","APLAPOLLO","HINDZINC","JSL"],
 "NBFC": ["BAJFINANCE","BAJAJFINSV","CHOLAFIN","SHRIRAMFIN","MUTHOOTFIN","MANAPPURAM","POONAWALLA","M&MFIN","SBICARD","ABCAPITAL","LTF","JIOFIN","CREDITACC","PFC","RECLTD","IREDA"],
 "Insurance": ["SBILIFE","HDFCLIFE","ICICIPRULI","ICICIGI","LICI","STARHEALTH","NIACL","GICRE","NIVABUPA"],
 "Capital Markets": ["BSE","CDSL","ANGELONE","MCX","HDFCAMC","NAM-INDIA","CAMS","KFINTECH","360ONE","NUVAMA","IEX","MOTILALOFS","UTIAMC","ABSLAMC"],
 "Hospitals": ["APOLLOHOSP","MAXHEALTH","FORTIS","MEDANTA","KIMS","RAINBOW","NH","ASTERDM","JLHL","SHALBY"],
 "Capital Goods": ["ABB","SIEMENS","CUMMINSIND","BHEL","THERMAX","HONAUT","GRINDWELL","AIAENG","ELGIEQUIP","TIMKEN","SKFINDIA","SCHAEFFLER","KIRLOSENG","TRITURBINE","CGPOWER","POLYCAB","KEI","HAVELLS","TITAGARH","JYOTICNC","LMW","ISGEC"],
 "Cement": ["ULTRACEMCO","SHREECEM","AMBUJACEM","ACC","DALBHARAT","JKCEMENT","RAMCOCEM","JKLAKSHMI","NUVOCO","STARCEMENT","BIRLACORPN"],
 "Power": ["NTPC","POWERGRID","TATAPOWER","ADANIPOWER","JSWENERGY","NHPC","SJVN","TORNTPOWER","CESC","NLCINDIA","ADANIENSOL"],
 "Telecom": ["BHARTIARTL","IDEA","INDUSTOWER","TATACOMM","HFCL","TEJASNET","ITI","RAILTEL"],
 "Media": ["SUNTV","ZEEL","PVRINOX","NETWORK18","SAREGAMA","TIPSMUSIC"],
 "Textiles": ["PAGEIND","KPRMILL","WELSPUNLIV","TRIDENT","VTL","GOKEX","RAYMOND","ARVIND"],
 "Chemicals": ["PIDILITIND","SRF","DEEPAKNTR","AARTIIND","ATUL","NAVINFLUOR","TATACHEM","FINEORG","GALAXYSURF","CLEAN","VINATIORGA","ALKYLAMINE","ANURAS","BALAMINES"],
 "Consumer Durables": ["VOLTAS","BLUESTARCO","HAVELLS","CROMPTON","DIXON","WHIRLPOOL","AMBER","KAJARIACER","CERA","BATAINDIA","RELAXO","VGUARD","SYMPHONY"],
 "Retail": ["DMART","TRENT","ABFRL","VMART","SHOPERSTOP","ETERNAL","SWIGGY","NYKAA","FIRSTCRY","VEDANT"],
 "Tourism & Hotels": ["INDHOTEL","EIHOTEL","LEMONTREE","CHALET","IRCTC","INDIGO","THOMASCOOK","EASEMYTRIP","SAMHI"],
 "Logistics": ["CONCOR","DELHIVERY","BLUEDART","TCI","GATEWAY","ALLCARGO","MAHLOG","VRLLOG","TRANSPORTCORP"],
 "Paper & Packaging": ["JKPAPER","WSTCSTPAPR","TNPL","HUHTAMAKI","UFLEX","COSMOFIRST","MOLDTKPAC"],
 "Auto Ancillary": ["BOSCHLTD","MOTHERSON","SONACOMS","UNOMINDA","ENDURANCE","SUNDRMFAST","SCHAEFFLER","CRAFTSMAN","TIINDIA","SUPRAJIT","RKFORGE","BHARATFORG","CIEINDIA","GABRIEL","MINDACORP","SANSERA","BELRISE","JAMNAAUTO"],
 "Tyres": ["MRF","APOLLOTYRE","CEATLTD","JKTYRE","BALKRISIND"],
 "Housing Finance": ["LICHSGFIN","PNBHOUSING","CANFINHOME","AAVAS","HOMEFIRST","APTUS","REPCOHOME","AADHARHFC","HUDCO"],
 "PSU Banks": ["SBIN","BANKBARODA","PNB","CANBK","UNIONBANK","BANKINDIA","INDIANB","IOB","CENTRALBK","UCOBANK","MAHABANK","PSB"],
 "Private Banks": ["HDFCBANK","ICICIBANK","KOTAKBANK","AXISBANK","INDUSINDBK","FEDERALBNK","IDFCFIRSTB","RBLBANK","BANDHANBNK","YESBANK","AUBANK","CSBBANK","DCBBANK","KARURVYSYA","CUB","TMB","SOUTHBANK"],
 "Steel": ["TATASTEEL","JSWSTEEL","JINDALSTEL","SAIL","JSL","APLAPOLLO","RATNAMANI","WELCORP","LLOYDSME","JINDALSAW"],
 "Non-Ferrous & Mining": ["HINDALCO","VEDL","NATIONALUM","HINDZINC","HINDCOPPER","NMDC","MOIL","GMDCLTD"],
 "Oil & Gas": ["RELIANCE","ONGC","OIL","IOC","BPCL","HINDPETRO","GAIL","PETRONET","IGL","MGL","GUJGASLTD","ATGL","GSPL","CASTROLIND","MRPL","CHENNPETRO"],
 "Agrochem & Fertilizers": ["UPL","PIIND","DHANUKA","SUMICHEM","RALLIS","BAYERCROP","COROMANDEL","CHAMBLFERT","DEEPAKFERT","GNFC","RCF","NFL","FACT","PARADEEP","GSFC"],
 "Sugar & Ethanol": ["BALRAMCHIN","TRIVENI","DALMIASUG","EIDPARRY","PRAJIND","DHAMPURSUG","AVADHSUGAR","RENUKA"],
 "Jewellery": ["TITAN","KALYANKJIL","SENCO","THANGAMAYL","PCJEWELLER"],
 "QSR & Restaurants": ["JUBLFOOD","DEVYANI","WESTLIFE","SAPPHIRE","BARBEQUE","RBA"],
 "Paints & Building Materials": ["ASIANPAINT","BERGEPAINT","KANSAINER","INDIGOPNTS","AKZOINDIA","CENTURYPLY","ASTRAL","SUPREMEIND","FINOLEXIND","PRINCEPIPE","CERA","KAJARIACER","SOMANYCERA"],
}
THEMES = {  # Themes
 "PSE": ["NTPC","POWERGRID","ONGC","COALINDIA","BEL","HAL","IOC","GAIL","SAIL","RVNL","IRCTC","NMDC","PFC","RECLTD","NHPC"],
 "MNC": ["NESTLEIND","HINDUNILVR","ABB","SIEMENS","BOSCHLTD","COLPAL","PGHH","GILLETTE","SANOFI","CUMMINSIND","SKFINDIA","WHIRLPOOL"],
 "Infra": ["LT","ADANIPORTS","ULTRACEMCO","SHREECEM","AMBUJACEM","KEC","NCC","IRB","RVNL","CONCOR","GMRAIRPORT"],
 "Consumption": ["HINDUNILVR","ITC","TITAN","TRENT","DMART","ASIANPAINT","BAJAJ-AUTO","MARUTI","M&M","NESTLEIND","BRITANNIA","JUBLFOOD","DABUR","PAGEIND","VBL"],
 "Defence": ["HAL","BEL","BDL","MAZDOCK","COCHINSHIP","GRSE","BEML","SOLARINDS","DATAPATTNS","ZENTEC","PARAS","MTARTECH","ASTRAMICRO","APOLLO","IDEAFORGE","AVANTEL","MIDHANI","BHARATFORG","CENTUM"],
 "Railways": ["RVNL","IRCON","IRFC","RAILTEL","TITAGARH","JWL","TEXRAIL","BEML","IRCTC","CONCOR","RITES"],
 "Renewable & Solar": ["SUZLON","INOXWIND","WAAREEENER","PREMIERENE","ADANIGREEN","NTPCGREEN","KPIGREEN","SWSOLAR","IREDA","ACMESOLAR","JSWENERGY","TATAPOWER"],
 "EV & Mobility": ["OLECTRA","OLAELEC","EXIDEIND","TVSMOTOR","M&M","UNOMINDA","SONACOMS","JBMA"],
 "Electronics Manufacturing": ["DIXON","KAYNES","SYRMA","AVALON","CYIENTDLM","AMBER","PGEL","HBLENGINE"],
 "Transformers & T&D": ["POWERINDIA","CGPOWER","TRIL","VOLTAMP","SHILCTECH","INDOTECH","GVT&D","KEC"],
 "Cables & Wires": ["POLYCAB","KEI","FINCABLES","RRKABEL","UNIVCABLES","STLTECH"],
 "Grid EPC & Towers": ["KEC","KPIL","SKIPPER","TECHNOE","GENUSPOWER"],
 "Shipbuilding": ["COCHINSHIP","MAZDOCK","GRSE","SWANDEF"],
 "Water & Environment": ["WABAG","IONEXCHANG","EMSLIMITED","PRAJIND","THERMAX"],
 "Data Centres & AI": ["NETWEB","ANANTRAJ","E2E","RAILTEL","TATACOMM","STLTECH","HFCL","TEJASNET","TATAELXSI"],
 "New Age Internet": ["ETERNAL","SWIGGY","NYKAA","PAYTM","POLICYBZR","NAUKRI","INDIAMART","MAPMYINDIA","CARTRADE","FIRSTCRY"],
}
SUBSECTORS = {  # name: (parent sector, symbols)
 "IT Services": ("IT", ["TCS","INFY","HCLTECH","WIPRO","TECHM"]),
 "Mid-cap IT Services": ("IT", ["PERSISTENT","COFORGE","MPHASIS","SONATSOFTW","ZENSARTECH","BSOFT","MASTEK","BSOFT","ECLERX","BIRLASOFT"]),
 "Engineering R&D Services": ("IT", ["LTTS","KPITTECH","TATAELXSI","CYIENT"]),
 "Software Products": ("IT", ["OFSS","INTELLECT","NEWGEN","TANLA","ROUTE","RATEGAIN","LATENTVIEW","MAPMYINDIA"]),
 "Large Formulations": ("Pharma", ["SUNPHARMA","DRREDDY","CIPLA","LUPIN","ZYDUSLIFE","TORNTPHARM","ALKEM","MANKIND","AUROPHARMA","GLENMARK"]),
 "API & CDMO": ("Pharma", ["DIVISLAB","LAURUSLABS","SYNGENE","GRANULES","SUVENPHAR","NEULANDLAB","SEQUENT","JUBLPHARMA"]),
 "Diagnostics": ("Pharma", ["LALPATHLAB","METROPOLIS","THYROCARE","VIJAYA","KRSNAA"]),
 "Mid-cap Formulations": ("Pharma", ["AJANTPHARM","ERIS","IPCALAB","NATCOPHARM","JBCHEPHARM","ALEMBICLTD","GLAXO","PFIZER","ABBOTINDIA","SANOFI","MARKSANS","WOCKPHARMA"]),
 "Large Private Banks": ("Bank", ["HDFCBANK","ICICIBANK","KOTAKBANK","AXISBANK","INDUSINDBK"]),
 "Mid-size Private Banks": ("Bank", ["FEDERALBNK","IDFCFIRSTB","RBLBANK","BANDHANBNK","YESBANK"]),
 "Small Finance Banks": ("Bank", ["AUBANK","UJJIVANSFB","EQUITASBNK","CAPITALSFB","JSFB","ESAFSFB","SURYODAY"]),
 "Regional Banks": ("Bank", ["CSBBANK","DCBBANK","KARURVYSYA","CUB","TMB","SOUTHBANK","J&KBANK","KTKBANK"]),
 "Two Wheelers": ("Auto", ["BAJAJ-AUTO","EICHERMOT","HEROMOTOCO","TVSMOTOR"]),
 "Passenger Vehicles": ("Auto", ["MARUTI","M&M","HYUNDAI"]),
 "Commercial Vehicles & Tractors": ("Auto", ["ASHOKLEY","ESCORTS","FORCEMOT","SMLISUZU"]),
 "Packaged Foods": ("FMCG", ["NESTLEIND","BRITANNIA","TATACONSUM","VBL","BIKAJI","HATSUN","PATANJALI","AWL"]),
 "Home & Personal Care": ("FMCG", ["HINDUNILVR","DABUR","GODREJCP","COLPAL","EMAMILTD","MARICO","JYOTHYLAB","BAJAJCON","GILLETTE","PGHH"]),
 "Tobacco & Liquor": ("FMCG", ["ITC","GODFRYPHLP","VSTIND","RADICO","UNITDSPR","UBL","TILAKNAGAR","SULA"]),
 "Electricals & Cables": ("Capital Goods", ["POLYCAB","KEI","HAVELLS","FINCABLES","RRKABEL","UNIVCABLES"]),
 "Industrial Machinery": ("Capital Goods", ["CUMMINSIND","THERMAX","GRINDWELL","AIAENG","ELGIEQUIP","KIRLOSENG","TRITURBINE","ISGEC","LMW","KSB"]),
 "Bearings": ("Capital Goods", ["TIMKEN","SKFINDIA","SCHAEFFLER","NRBBEARING"]),
 "Heavy Electricals": ("Capital Goods", ["BHEL","SIEMENS","ABB","GVT&D","TRIL","CGPOWER","POWERINDIA"]),
 "Vehicle & Consumer Finance": ("NBFC", ["BAJFINANCE","CHOLAFIN","SHRIRAMFIN","M&MFIN","SBICARD","POONAWALLA","ABCAPITAL","LTF"]),
 "Gold Loan & Microfinance": ("NBFC", ["MUTHOOTFIN","MANAPPURAM","CREDITACC","SPANDANA","IIFL","FUSION"]),
 "Infra Finance": ("NBFC", ["PFC","RECLTD","IREDA","IRFC","HUDCO"]),
 "Life Insurance": ("Insurance", ["SBILIFE","HDFCLIFE","ICICIPRULI","LICI"]),
 "General & Health Insurance": ("Insurance", ["ICICIGI","STARHEALTH","NIACL","GICRE","NIVABUPA"]),
 "Brokers & Exchanges": ("Capital Markets", ["BSE","MCX","CDSL","ANGELONE","MOTILALOFS","IEX","360ONE","NUVAMA"]),
 "AMC & Registrars": ("Capital Markets", ["HDFCAMC","NAM-INDIA","UTIAMC","ABSLAMC","CAMS","KFINTECH"]),
 "Specialty Chemicals": ("Chemicals", ["SRF","DEEPAKNTR","AARTIIND","ATUL","NAVINFLUOR","FINEORG","GALAXYSURF","CLEAN","VINATIORGA","ALKYLAMINE","ANURAS"]),
 "Commodity Chemicals": ("Chemicals", ["TATACHEM","GNFC","GUJALKALI","GHCL","CHEMPLASTS","NOCIL"]),
 "Residential Developers": ("Realty", ["DLF","GODREJPROP","OBEROIRLTY","PRESTIGE","LODHA","BRIGADE","SOBHA","SUNTECK","MAHLIFE","KOLTEPATIL"]),
 "Refining & Marketing": ("Energy", ["RELIANCE","IOC","BPCL","HINDPETRO","MRPL","CHENNPETRO"]),
 "Upstream Oil & Gas": ("Energy", ["ONGC","OIL"]),
 "Gas Distribution": ("Energy", ["GAIL","IGL","MGL","GUJGASLTD","ATGL","PETRONET","GSPL"]),
 "Power Generation": ("Power", ["NTPC","TATAPOWER","ADANIPOWER","JSWENERGY","NHPC","SJVN","NLCINDIA"]),
 "Power Transmission & Distribution": ("Power", ["POWERGRID","CESC","ADANIENSOL","TORNTPOWER"]),
 "Cooling & Appliances": ("Consumer Durables", ["VOLTAS","BLUESTARCO","WHIRLPOOL","SYMPHONY","HAVELLS","CROMPTON"]),
 "Footwear": ("Consumer Durables", ["BATAINDIA","RELAXO","CAMPUS","LIBERTSHOE","METROBRAND"]),
 "Apparel & Lifestyle Retail": ("Retail", ["TRENT","ABFRL","VMART","VEDANT","SHOPERSTOP","METROBRAND"]),
 "E-commerce": ("Retail", ["ETERNAL","SWIGGY","NYKAA","FIRSTCRY"]),
}
SUB_MEMBERS = {k: v[1] for k, v in SUBSECTORS.items()}
PARENT = {k: v[0] for k, v in SUBSECTORS.items()}
ALL_GROUPS = {**GROUPS, **THEMES, **SUB_MEMBERS}
KIND = {**{g: "Sector" for g in GROUPS}, **{g: "Theme" for g in THEMES}, **{g: "Sub-sector" for g in SUB_MEMBERS}}
INDUSTRY_URL = "https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv"
CLASS_CACHE = "class_cache.json"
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
                df = yf.download(batch, period="26mo", interval="1d", auto_adjust=True,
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
    def pr(s, k, off=0):
        if len(s) <= k + off:
            return None
        return float(s.iloc[-1 - off] / s.iloc[-1 - off - k] - 1)
    rel, mom = [], []
    for k in (21, 63, 126, 252):
        a, b, pa, pb = pr(c, k), pr(bench, k), pr(c, k, k), pr(bench, k, k)
        r_now = None if a is None or b is None else (a - b) * 100
        r_prev = None if pa is None or pb is None else (pa - pb) * 100
        rel.append(None if r_now is None else round(r_now, 2))
        mom.append(None if r_now is None or r_prev is None else round(r_now - r_prev, 2))
    return {"s": sym, "rs_raw": num / den, "_rest": rest, "close": round(close, 2),
            "d": round((ret(c, 1) or 0) * 100, 2), "w": round((ret(c, 5) or 0) * 100, 2),
            "m": round((ret(c, 21) or 0) * 100, 2), "q": round((ret(c, 63) or 0) * 100, 2),
            "a50": int(close > E50), "mp": round((ret(c.iloc[:-21], 21) or 0) * 100, 2) if n > 45 else 0.0, "rel": rel, "mom": mom, "setup": setup,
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


def load_industries():
    try:
        req = urllib.request.Request(INDUSTRY_URL, headers={"User-Agent": "Mozilla/5.0"})
        txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        df = pd.read_csv(io.StringIO(txt))
        df.columns = [c.strip() for c in df.columns]
        return {str(a).strip(): str(b).strip() for a, b in zip(df["Symbol"], df["Industry"])}
    except Exception as e:
        print("industry list failed:", e)
        return {}


def yahoo_industry(sym, deadline):
    if time.time() > deadline:
        return None
    try:
        i = yf.Ticker(sym + ".NS").info
        name = i.get("industry") or i.get("sector")
        return str(name) if name else None
    except Exception:
        return None


def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return {}


def med(vals):
    return round(float(np.median(vals)), 1)


def tfm(lst, key, i):
    v = [x[key][i] for x in lst if x[key][i] is not None]
    return med(v) if len(v) >= 3 else None


INDEX_CANDS = [
    ("Nifty 50", [("^NSEI", "Nifty 50")]),
    ("Largecap", [("^CNX100", "Nifty 100")]),
    ("Midcap", [("NIFTYMIDCAP150.NS", "Nifty Midcap 150"), ("NIFTY_MIDCAP_100.NS", "Nifty Midcap 100"), ("^CNXMIDCAP", "Nifty Midcap 100")]),
    ("Smallcap", [("NIFTYSMLCAP250.NS", "Nifty Smallcap 250"), ("^CNXSC", "Nifty Smallcap 100"), ("NIFTY_SMLCAP_100.NS", "Nifty Smallcap 100")]),
]


def index_card(label, cands):
    for tkr, full in cands:
        try:
            c = yf.Ticker(tkr).history(period="4mo")["Close"].dropna()
            if len(c) < 25:
                continue
            ret = lambda k: round(float(c.iloc[-1] / c.iloc[-1 - k] - 1) * 100, 2) if len(c) > k else None
            return {"name": label, "full": full, "close": round(float(c.iloc[-1]), 2), "d": ret(1), "w": ret(5),
                    "m": ret(21), "q": ret(63), "spark": [round(float(x), 1) for x in c.iloc[-64:]], "src": "index"}
        except Exception as e:
            print("index failed:", tkr, e)
    return None


def cap_proxy(rows):
    srt = sorted(rows, key=lambda r: -r["mcap"])
    parts = {"Largecap": srt[:100], "Midcap": srt[100:250], "Smallcap": srt[250:]}
    out = {}
    for name, lst in parts.items():
        if len(lst) >= 10:
            f = lambda k: round(float(np.median([x[k] for x in lst])), 2)
            out[name] = {"name": name, "full": "Median of %d stocks" % len(lst), "close": None,
                         "d": f("d"), "w": f("w"), "m": f("m"), "q": f("q"), "spark": None, "src": "stocks"}
    return out


def main():
    grouped = {s for g in ALL_GROUPS.values() for s in g}
    universe = load_universe()
    if universe is None:
        print("NSE list unavailable, using the group stocks only")
        universe = []
    symbols = sorted(set(universe) | grouped)
    data = download([s + ".NS" for s in symbols])
    bench = None
    for b in BENCH:
        try:
            hist = yf.Ticker(b).history(period="26mo", auto_adjust=True)["Close"].dropna()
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
        r["groups"] = [g for g, lst in ALL_GROUPS.items() if r["s"] in lst]
    industries = load_industries()
    for r in rows:
        ind = industries.get(r["s"])
        if ind and ind not in r["groups"]:
            r["groups"].append(ind); KIND.setdefault(ind, "Industry")
    ycache = load_json(CLASS_CACHE)
    todo = [r["s"] for r in sorted(rows, key=lambda x: bool(x["groups"])) if r["s"] not in ycache]
    if todo:
        deadline = time.time() + 10 * 60
        with ThreadPoolExecutor(2) as ex:
            for sym, name in zip(todo, ex.map(lambda x: yahoo_industry(x, deadline), todo)):
                if name:
                    ycache[sym] = name
        with open(CLASS_CACHE, "w") as f:
            json.dump(ycache, f, separators=(",", ":"))
    for r in rows:
        y = ycache.get(r["s"])
        if y and y not in r["groups"]:
            r["groups"].append(y); KIND.setdefault(y, "Industry")
        if not r["groups"]:
            r["groups"] = ["Unclassified"]
    members = {}
    for r in rows:
        for g in r["groups"]:
            members.setdefault(g, []).append(r)
    summary = []
    for g, lst in members.items():
        if len(lst) < 3 or g == "Unclassified":
            continue
        mm = med([x["m"] for x in lst]); mc = med([x["m"] - x["mp"] for x in lst])
        status = ("LEADING" if mc > 0 else "WEAKENING") if mm > 0 else ("STRENGTHENING" if mc > 0 else "WEAKEST")
        summary.append({"name": g, "kind": KIND.get(g, "Industry"), "parent": PARENT.get(g, ""), "n": len(lst),
                        "m_chg": mc, "status": status,
                        "rel": [tfm(lst, "rel", i) for i in range(4)], "mom": [tfm(lst, "mom", i) for i in range(4)],
                        "rs": int(round(med([x["rs"] for x in lst]))), "d": med([x["d"] for x in lst]),
                        "w": med([x["w"] for x in lst]), "m": med([x["m"] for x in lst]), "q": med([x["q"] for x in lst]),
                        "above50": round(100 * float(np.mean([x["a50"] for x in lst]))),
                        "setups": sum(x["setup"] in ACTIVE for x in lst)})
    summary.sort(key=lambda x: -x["rs"])
    indices = []
    try:
        proxy = cap_proxy(rows)
        for label, cands in INDEX_CANDS:
            card = index_card(label, cands)
            if card is None:
                card = proxy.get(label)
                if card is None:
                    continue
                print("index not found, using stocks median:", label)
            indices.append(card)
    except Exception as e:
        print("indices failed:", e)
    now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b %Y %H:%M IST")
    with open("stocks.json", "w", encoding="utf-8") as f:
        json.dump({"last_updated": now, "universe": len(rows), "scanned": len(symbols), "min_mcap_cr": MIN_MCAP_CR, "mcap_missing": len(cands) - got, "groups_summary": summary, "indices": indices,
                   "stocks": rows}, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", len(rows), "stocks")


if __name__ == "__main__":
    main()
