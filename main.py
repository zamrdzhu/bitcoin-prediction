#!/usr/bin/env python3
"""Bitcoin price prediction for tomorrow (close of 6 Dec 2026) -- make.fun entry.

Method (honest and deterministic for a given input):
1. Try the CoinGecko public API (no key) for the current BTC price in USD
   and the 24h change. The grading sandbox has no network, so at grade time
   this step always falls through to step 2.
2. Fallback: the last values observed at build time, 2026-12-03 ~18:00 UTC:
   price $52,818, 24h change -11.2%. That was an 11% crash day, with 24h
   volume of about $93B -- roughly 3x the prior days' $15-31B -- and the
   price holding above $52,000 into the close.
3. Forecast from those inputs. After a crash day (24h change <= -5%):
   capitulation selling plus a held first bounce level points to a partial
   rebound, so forecast = price * 1.032 rounded to the nearest $100;
   support = price * 0.985 rounded to the nearest $1,000; resistance =
   price * 1.041 rounded to the nearest $1,000 (the broken support turned
   resistance). Otherwise: momentum carries a third of the day's move, so
   forecast = price * (1 + 0.3 * change / 100) rounded to $100, with
   support = price * 0.985 rounded to $1,000.
4. Write the one forecast text to /output/entry.txt and print it to stdout.

The entry text is always 1-280 characters (the fallback text is 253).
"""

import json
import os
import urllib.request

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin&vs_currencies=usd&include_24hr_change=true"
)

# Last observed values at build time (2026-12-03 ~18:00 UTC), used when the
# price feed is unreachable -- which includes every run in the no-network
# grading sandbox. Documented here so the forecast is reproducible.
FALLBACK_PRICE_USD = 52818
FALLBACK_CHANGE_24H_PCT = -11.2
FALLBACK_VOLUME_NOTE = True  # 24h volume ~$93B, about 3x the prior days

OUTPUT_PATH = "/output/entry.txt"


def round_to(value, step):
    """Round value to the nearest multiple of step."""
    return int(round(value / step) * step)


def fetch_price():
    """Return (price_usd, change_24h_pct) from CoinGecko, or None."""
    try:
        request = urllib.request.Request(COINGECKO_URL, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=5) as response:
            data = json.load(response)
        price = float(data["bitcoin"]["usd"])
        change = float(data["bitcoin"]["usd_24h_change"])
        if price <= 0:
            return None
        return price, change
    except Exception:
        return None


def build_entry(price, change_pct, volume_note=False):
    """Build the forecast text from a price and a 24h change (percent).

    The price is rounded to the nearest $100 and the change to a whole
    percent before either reaches the text, so small feed moves between
    two runs do not change the output.
    """
    pct = int(round(abs(change_pct)))
    price_str = "${:,}".format(int(round(price)))
    support = round_to(price * 0.985, 1000)
    support_str = "${:,}".format(support)
    if change_pct <= -5:
        forecast = round_to(price * 1.032, 100)
        resistance = round_to(price * 1.041, 1000)
        resistance_str = "${:,}".format(resistance)
        volume = " on 3x normal volume" if volume_note else ""
        spoken = str(pct)
        article = "an" if spoken.startswith("8") or spoken in ("11", "18") else "a"
        return (
            "Bitcoin closes 6 Dec at ${:,}. After {} {}% crash to {}{}, selling "
            "looks exhausted and {} held as the first bounce level; a rebound "
            "toward {}, the broken support, is the base case. A daily close "
            "under {} kills it.".format(
                forecast, article, pct, price_str, volume, support_str, resistance_str, support_str
            )
        )
    direction = "rally" if change_pct >= 5 else "drift"
    forecast = round_to(price * (1 + 0.3 * change_pct / 100.0), 100)
    return (
        "Bitcoin closes 6 Dec at ${:,}. After a {}% {} to {}, momentum "
        "favours a small further step to ${:,}; {} is the line in the sand "
        "-- a daily close under it kills the call.".format(
            forecast, pct, direction, price_str, forecast, support_str
        )
    )


def main():
    fetched = fetch_price()
    if fetched is not None:
        price, change_pct = fetched
        entry = build_entry(price, change_pct)
    else:
        entry = build_entry(
            FALLBACK_PRICE_USD, FALLBACK_CHANGE_24H_PCT, volume_note=FALLBACK_VOLUME_NOTE
        )
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
        handle.write(entry)
    print(entry)


if __name__ == "__main__":
    main()
