#!/usr/bin/env python3
"""Validate and normalize wallet addresses taken from public leaks of
underground forums into `inputs/forum_wallets.csv`.

Input (not published): `inputs/_raw/forum_wallets.csv` (src,value,n,kind) and
`inputs/_raw/forum_exclude.csv` (one address per line). Only addresses with a
valid checksum are kept; anything in the exclude list is dropped. Output keeps
the address, network, forum, kind of evidence and mention count, nothing else.

Usage: python scripts/prepare_forum.py
"""
import csv
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "inputs", "_raw")
OUT = os.path.join(ROOT, "inputs", "forum_wallets.csv")

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B58_IDX = {c: i for i, c in enumerate(B58)}

# base58check version byte -> network
B58_VERSIONS = {
    0x00: "bitcoin", 0x05: "bitcoin",          # P2PKH, P2SH (LTC legacy P2SH too)
    0x30: "litecoin", 0x32: "litecoin",        # L..., M...
    0x1E: "dogecoin", 0x16: "dogecoin",        # D..., 9/A...
    0x41: "tron",                              # T...
}


def b58decode_check(s):
    n = 0
    for c in s:
        if c not in B58_IDX:
            return None
        n = n * 58 + B58_IDX[c]
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    raw = b"\x00" * (len(s) - len(s.lstrip("1"))) + raw
    if len(raw) != 25:
        return None
    body, chk = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] != chk:
        return None
    return body


BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _polymod(values):
    gen = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    chk = 1
    for v in values:
        top = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if (top >> i) & 1 else 0
    return chk


def bech32_ok(addr):
    """Segwit v0 (bech32) / v1+ (bech32m) address checksum."""
    if addr.lower() != addr and addr.upper() != addr:
        return False
    addr = addr.lower()
    pos = addr.rfind("1")
    if pos < 1 or pos + 7 > len(addr) or len(addr) > 90:
        return False
    hrp, data = addr[:pos], addr[pos + 1:]
    if any(c not in BECH32 for c in data):
        return False
    d = [BECH32.index(c) for c in data]
    expanded = [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]
    const = _polymod(expanded + d)
    witver = d[0]
    return (witver == 0 and const == 1) or (witver > 0 and const == 0x2BC830A3)


def classify(addr):
    """Return the network of a well-formed address, else None."""
    a = addr.strip()
    if re.fullmatch(r"0x[0-9a-fA-F]{40}", a):
        return "ethereum"
    if a.lower().startswith("bc1") and bech32_ok(a):
        return "bitcoin"
    if a.lower().startswith("ltc1") and bech32_ok(a):
        return "litecoin"
    if 26 <= len(a) <= 35:
        body = b58decode_check(a)
        if body is not None:
            return B58_VERSIONS.get(body[0])
    return None


def main():
    src_path = os.path.join(RAW, "forum_wallets.csv")
    exc_path = os.path.join(RAW, "forum_exclude.csv")
    with open(exc_path, encoding="utf-8") as f:
        exclude = {line.strip().strip('"').lower() for line in f if line.strip()}
    rows, bad, excluded = {}, 0, 0
    with open(src_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            addr = r["value"].strip()
            net = classify(addr)
            if not net:
                bad += 1
                continue
            if addr.lower() in exclude:
                excluded += 1
                continue
            key = (addr.lower() if net == "ethereum" else addr, net, r["src"])
            cur = rows.setdefault(key, {"kind": r["kind"], "mentions": 0})
            cur["mentions"] += int(r["n"] or 1)
    out = sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2]))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["address", "network", "forum", "kind", "mentions"])
        for (addr, net, src), v in out:
            w.writerow([addr, net, src, v["kind"], v["mentions"]])
    print(f"forum: kept {len(out)} rows, bad checksum {bad}, "
          f"excluded (seized/case overlap) {excluded}", file=sys.stderr)


if __name__ == "__main__":
    main()
