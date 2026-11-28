#!/usr/bin/env python3
"""Look up on-chain activity (transaction count) for the addresses in
`inputs/forum_wallets.csv` and cache it in `inputs/forum_activity.csv`.

An address that never transacted carries no attribution value (a typo, a
throwaway, an example in a tutorial), so build.py drops it. Results are cached
and the script is resumable; only addresses missing from the cache are queried.

- bitcoin: blockchain.info multiaddr, 150 addresses per call (no key)
- ethereum / bsc: Etherscan API v2 (env ETHERSCAN_API_KEY); an EVM address
  is checked on Ethereum, and on BSC when it has no Ethereum activity
- tron: TronGrid account transactions (env TRONGRID_API_KEY optional)

Usage: python scripts/check_activity.py
"""
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "inputs", "forum_wallets.csv")
CACHE = os.path.join(ROOT, "inputs", "forum_activity.csv")
FIELDS = ["address", "network", "n_tx", "checked"]
UA = {"User-Agent": "wallet-attribution (github.com/prettydeath/wallet-attribution)"}
TODAY = date.today().isoformat()


def get_json(url, headers=None, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # rate limit / transient
            wait = 15 * (i + 1)
            print(f"  ! {e.__class__.__name__}: {e}; retry in {wait}s",
                  file=sys.stderr)
            time.sleep(wait)
    return None


def load_cache():
    if not os.path.exists(CACHE):
        return {}
    with open(CACHE, newline="", encoding="utf-8") as f:
        return {(r["address"], r["network"]): r for r in csv.DictReader(f)}


def save_cache(cache):
    tmp = CACHE + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        for k in sorted(cache):
            w.writerow(cache[k])
    os.replace(tmp, CACHE)


def put(cache, addr, net, n):
    cache[(addr, net)] = {"address": addr, "network": net, "n_tx": n,
                          "checked": TODAY}


def check_bitcoin(addrs, cache):
    for i in range(0, len(addrs), 150):
        chunk = addrs[i:i + 150]
        d = get_json("https://blockchain.info/multiaddr?n=0&active="
                     + "|".join(chunk))
        if d is None:
            continue
        seen = {a["address"]: a["n_tx"] for a in d.get("addresses", [])}
        for a in chunk:
            if a in seen:
                put(cache, a, "bitcoin", seen[a])
        if i // 150 % 10 == 0:
            save_cache(cache)
            print(f"  bitcoin {i + len(chunk)}/{len(addrs)}", file=sys.stderr)
        time.sleep(4)


def _etherscan_count(addr, chainid, key):
    base = "https://api.etherscan.io/v2/api?"
    n = 0
    for action in ("txlist", "tokentx"):
        q = urllib.parse.urlencode({
            "chainid": chainid, "module": "account", "action": action,
            "address": addr, "page": 1, "offset": 1, "sort": "asc",
            "apikey": key})
        d = get_json(base + q)
        time.sleep(0.25)
        if d is None:
            return None
        if d.get("status") == "1" and d.get("result"):
            return 1                      # active; exact count not needed
        if d.get("message", "").startswith("NOTOK"):
            return None
    return n


def check_evm(addrs, cache):
    key = os.environ.get("ETHERSCAN_API_KEY")
    if not key:
        print("  ! ETHERSCAN_API_KEY not set, skipping EVM", file=sys.stderr)
        return
    for i, a in enumerate(addrs):
        eth = _etherscan_count(a, 1, key)
        if eth is None:
            continue
        put(cache, a, "ethereum", eth)
        if not eth:
            bsc = _etherscan_count(a, 56, key)
            if bsc is not None:
                put(cache, a, "bsc", bsc)
        if i % 50 == 0:
            save_cache(cache)
            print(f"  evm {i}/{len(addrs)}", file=sys.stderr)


def check_tron(addrs, cache):
    key = os.environ.get("TRONGRID_API_KEY")
    hdr = {"TRON-PRO-API-KEY": key} if key else {}
    base = "https://api.trongrid.io/v1/accounts/"
    for a in addrs:
        n = 0
        for kind in ("transactions", "transactions/trc20"):
            d = get_json(f"{base}{a}/{kind}?limit=1", hdr, tries=3)
            time.sleep(0.5)
            if d is None:
                n = None
                break
            if d.get("data"):
                n = 1
                break
        if n is not None:
            put(cache, a, "tron", n)


def main():
    cache = load_cache()
    todo = {"bitcoin": [], "ethereum": [], "tron": []}
    with open(SRC, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            net = r["network"]
            if net in todo and (r["address"], net) not in cache:
                todo[net].append(r["address"])
    for net in todo:
        todo[net] = sorted(set(todo[net]))
        print(f"{net}: {len(todo[net])} to check", file=sys.stderr)
    try:
        check_tron(todo["tron"], cache)
        check_evm(todo["ethereum"], cache)
        check_bitcoin(todo["bitcoin"], cache)
    finally:
        save_cache(cache)
    print(f"cached {len(cache)} lookups", file=sys.stderr)


if __name__ == "__main__":
    main()
