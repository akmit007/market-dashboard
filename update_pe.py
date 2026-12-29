#!/usr/bin/env python3
"""
Market Command Centre ke liye official NSE EOD index PE update karta hai.

Output: pe.json
Source: NSE daily index file
  https://nsearchives.nseindia.com/content/indices/ind_close_all_DDMMYYYY.csv

GitHub Actions workflow mein scanner ke baad, commit se pehle chalao:
  - name: Update index PE
    run: python update_pe.py

Dhyan: workflow ke commit step mein pe.json bhi add hona chahiye.
Agar commit step sirf data.json/stocks.json add karta hai, to usme pe.json jod do.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "pe.json"
HOSTS = (
    "https://nsearchives.nseindia.com",
    "https://archives.nseindia.com",
)

# Frontend inhi canonical keys ko padhta hai.
WANTED = {
    "nifty500": "Nifty 500",
    "nifty50": "Nifty 50",
    "nifty100": "Nifty 100",
    "niftymidcap150": "Nifty Midcap 150",
    "niftysmallcap250": "Nifty Smallcap 250",
}

ALIASES = {
    "largecap": "nifty100",
    "midcap": "niftymidcap150",
    "smallcap": "niftysmallcap250",
    "nifty": "nifty50",
}


def canon(name: object) -> str:
    key = re.sub(r"[^a-z0-9]", "", str(name or "").lower())
    return ALIASES.get(key, key)


def clean_header(name: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower())


def to_float(value: object) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "").removesuffix("x").removesuffix("X")
    if not text or text in {"-", "--", "NA", "N/A"}:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if number > 0 else None


def parse_date(value: object) -> str:
    text = str(value or "").strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y", "%d %b %Y", "%d-%B-%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def parse_csv_text(text: str, fallback_date: date) -> dict | None:
    """NSE ind_close_all CSV ko pe.json format mein badlo."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        return None

    fields = {clean_header(name): name for name in reader.fieldnames if name}
    name_field = fields.get("indexname")
    pe_field = fields.get("pe")
    if not name_field or not pe_field:
        return None

    date_field = fields.get("indexdate")
    close_field = fields.get("closingindexvalue")
    pb_field = fields.get("pb")
    dy_field = fields.get("divyield")

    indices: dict[str, dict[str, float]] = {}
    as_of = fallback_date.isoformat()

    for row in reader:
        key = canon(row.get(name_field))
        if key not in WANTED:
            continue

        pe = to_float(row.get(pe_field))
        if pe is None or pe >= 200:
            continue

        item: dict[str, float] = {"pe": round(pe, 2)}

        pb = to_float(row.get(pb_field)) if pb_field else None
        if pb is not None:
            item["pb"] = round(pb, 2)

        div_yield = to_float(row.get(dy_field)) if dy_field else None
        if div_yield is not None:
            item["div_yield"] = round(div_yield, 2)

        close = to_float(row.get(close_field)) if close_field else None
        if close is not None:
            item["close"] = round(close, 2)

        indices[key] = item

        if date_field:
            parsed = parse_date(row.get(date_field))
            if parsed:
                as_of = parsed

    # Kam se kam 4 main index milein tabhi file ko valid maano.
    if len(indices) < 4:
        return None

    ordered = {key: indices[key] for key in WANTED if key in indices}
    return {
        "as_of": as_of,
        "source": "NSE EOD ind_close_all",
        "indices": ordered,
    }


def download_csv(day: date) -> str | None:
    stamp = day.strftime("%d%m%Y")
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MarketCommandCentre/1.0)",
        "Accept": "text/csv,text/plain,*/*",
    }

    for host in HOSTS:
        url = f"{host}/content/indices/ind_close_all_{stamp}.csv"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                raw = response.read()
            return raw.decode("utf-8-sig", errors="replace")
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                # Weekend/holiday ya aaj ki EOD file abhi publish nahi hui.
                return None
            print(f"Warning: {url} -> HTTP {exc.code}", file=sys.stderr)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            print(f"Warning: {url} -> {exc}", file=sys.stderr)

    return None


def fetch_latest(days_back: int = 14) -> dict | None:
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    for offset in range(days_back + 1):
        day = today - timedelta(days=offset)
        text = download_csv(day)
        if not text:
            continue
        data = parse_csv_text(text, day)
        if data:
            return data
    return None


def write_json_atomic(path: Path, data: dict) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Update pe.json from official NSE EOD index file")
    parser.add_argument("--strict", action="store_true", help="PE fetch fail ho to workflow bhi fail karo")
    parser.add_argument("--days-back", type=int, default=14, help="Kitne din peeche tak EOD file dhoondhni hai")
    args = parser.parse_args()

    data = fetch_latest(max(0, args.days_back))
    if not data:
        message = "PE update nahi hua: latest NSE EOD file nahi mili. Purani pe.json/seed value hi dikhegi."
        print(message, file=sys.stderr)
        return 1 if args.strict else 0

    write_json_atomic(OUTPUT, data)
    print(f"pe.json updated: {data['as_of']} · {len(data['indices'])} indices")
    for key, label in WANTED.items():
        if key in data["indices"]:
            print(f"  {label}: PE {data['indices'][key]['pe']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
