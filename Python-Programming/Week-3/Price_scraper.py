#!/usr/bin/env python3
"""
Price Scraper + Currency Converter
----------------------------------
Scrapes book titles and prices from https://books.toscrape.com/ (prices are in GBP),
converts them to another currency using a free exchange-rate API, prints a table,
saves CSV + JSON, and optionally plots original vs converted prices.

Usage examples:
    python Price_scraper.py                       # GBP -> KES, 20 books
    python Price_scraper.py --to USD --count 15
    python Price_scraper.py --to EUR --plot
    python Price_scraper.py --interactive         # choose currencies at a prompt

Requires: requests, beautifulsoup4, pandas  (optional: tabulate, matplotlib)
"""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
CATALOGUE_URL = BASE_URL + "catalogue/page-{}.html"
SOURCE_CURRENCY = "GBP"  # books.toscrape.com lists prices in pounds

# Free, keyless endpoint from ExchangeRate-API (https://www.exchangerate-api.com/docs/free)
RATES_URL = "https://open.er-api.com/v6/latest/{}"

HEADERS = {"User-Agent": "Mozilla/5.0 (educational price-scraper project)"}
TIMEOUT = 10
RETRIES = 3


# --------------------------------------------------------------------------- #
# Networking helpers
# --------------------------------------------------------------------------- #
def fetch(url, retries=RETRIES):
    """GET a URL with retries and clear error messages. Returns Response or None."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            resp.encoding = "utf-8"  # avoids 'Â£' mojibake on the currency symbol
            return resp
        except requests.exceptions.ConnectionError:
            print(f"[!] Connection error for {url} (attempt {attempt}/{retries})")
        except requests.exceptions.Timeout:
            print(f"[!] Timeout for {url} (attempt {attempt}/{retries})")
        except requests.exceptions.HTTPError as e:
            print(f"[!] HTTP error for {url}: {e}")
            if e.response is not None and e.response.status_code < 500:
                return None  # client errors (404 etc.) won't improve on retry
        except requests.exceptions.RequestException as e:
            print(f"[!] Request failed for {url}: {e}")
        time.sleep(1.5 * attempt)
    return None


# --------------------------------------------------------------------------- #
# Scraping + cleaning
# --------------------------------------------------------------------------- #
def clean_price(text):
    """'£51.77' -> 51.77. Returns None if no number is found."""
    match = re.search(r"\d+(?:[.,]\d+)?", text.replace(",", ""))
    return float(match.group()) if match else None


def clean_title(text):
    return " ".join(text.split()).strip()


def scrape_books(count):
    """Scrape at least `count` books, following pagination."""
    products = []
    page = 1
    while len(products) < count:
        resp = fetch(CATALOGUE_URL.format(page))
        if resp is None:
            print(f"[!] Could not load page {page}; stopping with {len(products)} products.")
            break

        soup = BeautifulSoup(resp.text, "html.parser")
        items = soup.select("article.product_pod")
        if not items:
            break  # ran out of pages

        for item in items:
            try:
                title = clean_title(item.h3.a["title"])
                price = clean_price(item.select_one("p.price_color").get_text())
                if title and price is not None:
                    products.append({"name": title, "price_original": price})
            except (AttributeError, KeyError, TypeError):
                continue  # skip malformed entries rather than crash
            if len(products) >= count:
                break
        page += 1

    return products


# --------------------------------------------------------------------------- #
# Currency conversion
# --------------------------------------------------------------------------- #
def get_rate(base, target):
    """Fetch the base->target exchange rate. Returns (rate, api_last_updated) or (None, None)."""
    resp = fetch(RATES_URL.format(base))
    if resp is None:
        return None, None
    try:
        data = resp.json()
        if data.get("result") != "success":
            print(f"[!] Rate API error: {data.get('error-type', 'unknown')}")
            return None, None
        rates = data["rates"]
        if target not in rates:
            print(f"[!] Unsupported currency code: {target}")
            return None, None
        return float(rates[target]), data.get("time_last_update_utc")
    except (ValueError, KeyError) as e:
        print(f"[!] Could not parse rate response: {e}")
        return None, None


def prompt_currency(label, default):
    value = input(f"{label} currency code [{default}]: ").strip().upper()
    return value or default


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #
def show_table(df):
    try:
        from tabulate import tabulate
        print(tabulate(df, headers="keys", tablefmt="github", showindex=False, floatfmt=".2f"))
    except ImportError:
        with pd.option_context("display.max_colwidth", 50, "display.width", 140):
            print(df.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))


def plot_prices(df, src, dst, path="price_comparison.png"):
    try:
        import matplotlib
        matplotlib.use("Agg")  # works without a display; file is saved either way
        import matplotlib.pyplot as plt
    except ImportError:
        print("[!] matplotlib not installed; skipping chart.")
        return

    labels = [n if len(n) <= 25 else n[:22] + "..." for n in df["name"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, max(5, len(df) * 0.4)), sharey=True)
    ax1.barh(labels, df[f"price_{src}"], color="#4C72B0")
    ax1.set_title(f"Original price ({src})")
    ax1.invert_yaxis()
    ax2.barh(labels, df[f"price_{dst}"], color="#55A868")
    ax2.set_title(f"Converted price ({dst})")
    fig.suptitle("Original vs converted book prices")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    print(f"Chart saved to {path}")
    try:
        plt.show()
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description="Scrape book prices and convert currency.")
    parser.add_argument("--count", type=int, default=20, help="number of products (min 10, default 20)")
    parser.add_argument("--from", dest="src", default=SOURCE_CURRENCY, help="source currency (default GBP)")
    parser.add_argument("--to", dest="dst", default="KES", help="target currency (default KES)")
    parser.add_argument("--interactive", action="store_true", help="choose currencies at a prompt")
    parser.add_argument("--plot", action="store_true", help="save a bar chart of original vs converted")
    parser.add_argument("--out", default="books_prices", help="output file prefix (default books_prices)")
    args = parser.parse_args()

    if args.interactive:
        args.src = prompt_currency("Source (site lists prices in GBP)", SOURCE_CURRENCY)
        args.dst = prompt_currency("Target", "KES")
    src, dst = args.src.upper(), args.dst.upper()
    count = max(10, args.count)

    print(f"Scraping {count} products from {BASE_URL} ...")
    products = scrape_books(count)
    if len(products) == 0:
        sys.exit("No products scraped. Check your internet connection and try again.")
    if len(products) < 10:
        print(f"[!] Only {len(products)} products scraped (target was at least 10).")

    print(f"Fetching {src} -> {dst} exchange rate ...")
    rate, rate_updated = get_rate(src, dst)
    if rate is None:
        sys.exit("Could not get an exchange rate; conversion aborted.")

    converted_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    df = pd.DataFrame(products)
    df = df.rename(columns={"price_original": f"price_{src}"})
    df[f"price_{dst}"] = (df[f"price_{src}"] * rate).round(2)
    df["rate"] = round(rate, 6)
    df["converted_at"] = converted_at

    print(f"\n1 {src} = {rate:,.4f} {dst}   (converted at {converted_at})\n")
    show_table(df[["name", f"price_{src}", f"price_{dst}"]])

    csv_path, json_path = f"{args.out}.csv", f"{args.out}.json"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "source_currency": src,
                "target_currency": dst,
                "rate": rate,
                "rate_source_updated": rate_updated,
                "converted_at": converted_at,
                "products": df.drop(columns=["rate", "converted_at"]).to_dict(orient="records"),
            },
            f, indent=2, ensure_ascii=False,
        )
    print(f"\nSaved {len(df)} products to {csv_path} and {json_path}")

    if args.plot:
        plot_prices(df, src, dst)


if __name__ == "__main__":
    main()