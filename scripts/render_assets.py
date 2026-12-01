#!/usr/bin/env python3
"""Render README badges and charts from data/stats.json.

- data/badges/<name>.json  shields.io endpoint badges (addresses, networks,
                           updated, frozen, sanctioned, ransomware, hack, scam)
- data/charts/categories.svg  records by category
- data/charts/networks.svg    records by network (top 12 + the rest)

Called at the end of build.py, so the README numbers never go stale.
Usage: python scripts/render_assets.py
"""
import json
import os
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

BG0, BG1 = "#0d1b2a", "#14263d"
TEXT, MUTED, GRID = "#f2f5f9", "#9db3cc", "#22384f"
SEVERE = "#eb6834"          # sanctions, hacks, ransomware...
WARN = "#e0a43a"            # scams, frozen, mixers, gambling...
NEUTRAL = "#6da6ee"         # exchanges and services
QUIET = "#5b7896"           # entity, underground-mention

CATEGORY_COLOR = {
    "sanctioned": SEVERE, "terrorism": SEVERE, "ransomware": SEVERE,
    "hack": SEVERE, "extremism": SEVERE, "darknet": SEVERE,
    "scam": WARN, "frozen": WARN, "mixer": WARN, "gambling": WARN,
    "exchange": NEUTRAL, "mining": NEUTRAL, "defi": NEUTRAL,
    "bridge": NEUTRAL, "service": NEUTRAL, "mev": NEUTRAL,
    "entity": QUIET, "underground-mention": QUIET,
}
FONT = "system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
MONO = "ui-monospace,Menlo,Consolas,monospace"


def fmt(n):
    return f"{n:,}"


def short(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{round(n / 1000)}k"
    return fmt(n)


def badge(label, message, color):
    return {"schemaVersion": 1, "label": label, "message": message,
            "color": color, "labelColor": "1A2330"}


def write_badges(stats):
    cat = stats.get("by_category", {})
    out = {
        "addresses": badge("addresses", fmt(stats["total"]), "2ea44f"),
        "networks": badge("networks", str(len(stats["by_network"])), "1f6feb"),
        "updated": badge("data", stats.get("generated", ""), "6f42c1"),
        "frozen": badge("frozen USDT/USDC", fmt(cat.get("frozen", 0)), "e0a43a"),
        "sanctioned": badge("OFAC SDN", fmt(cat.get("sanctioned", 0)), "eb6834"),
        "ransomware": badge("ransomware", fmt(cat.get("ransomware", 0)), "eb6834"),
        "hack": badge("hacks", fmt(cat.get("hack", 0)), "eb6834"),
        "scam": badge("scams", fmt(cat.get("scam", 0)), "e0a43a"),
        "exchange": badge("exchange wallets", fmt(cat.get("exchange", 0)), "6da6ee"),
    }
    d = os.path.join(DATA, "badges")
    os.makedirs(d, exist_ok=True)
    for name, body in out.items():
        with open(os.path.join(d, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False)
            f.write("\n")


def bar_chart(title, subtitle, items, color_of, width=1200):
    """Horizontal bars, length proportional to the square root of the count
    so the long tail stays visible; every bar prints its exact count."""
    row, top, left, right = 34, 96, 250, 150
    height = top + row * len(items) + 34
    vmax = max(v for _, v in items) ** 0.5 or 1
    span = width - left - right
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{escape(title)}">',
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/>'
        '</linearGradient></defs>',
        f'<rect width="{width}" height="{height}" rx="20" fill="url(#bg)"/>',
        f'<text x="40" y="52" font-family="Georgia,\'Times New Roman\',serif" '
        f'font-size="30" font-weight="600" fill="{TEXT}">{escape(title)}</text>',
        f'<text x="40" y="78" font-family="{FONT}" font-size="17" '
        f'fill="{MUTED}">{escape(subtitle)}</text>',
    ]
    for i, (name, v) in enumerate(items):
        y = top + i * row
        w = max(3, round(span * v ** 0.5 / vmax))
        parts += [
            f'<text x="{left - 16}" y="{y + 20}" text-anchor="end" '
            f'font-family="{MONO}" font-size="16" fill="{MUTED}">{escape(name)}</text>',
            f'<rect x="{left}" y="{y + 6}" width="{span}" height="20" rx="4" fill="{GRID}"/>',
            f'<rect x="{left}" y="{y + 6}" width="{w}" height="20" rx="4" '
            f'fill="{color_of(name)}"/>',
            f'<text x="{left + w + 10}" y="{y + 21}" font-family="{MONO}" '
            f'font-size="15" fill="{TEXT}">{fmt(v)}</text>',
        ]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def write_charts(stats):
    d = os.path.join(DATA, "charts")
    os.makedirs(d, exist_ok=True)
    cats = sorted(stats["by_category"].items(), key=lambda kv: -kv[1])
    with open(os.path.join(d, "categories.svg"), "w", encoding="utf-8") as f:
        f.write(bar_chart(
            "Records by category",
            f"{fmt(stats['total'])} addresses · build {stats.get('generated', '')}",
            cats, lambda c: CATEGORY_COLOR.get(c, QUIET)))
    nets = sorted(stats["by_network"].items(), key=lambda kv: -kv[1])
    top, rest = nets[:12], nets[12:]
    if rest:
        top.append((f"+{len(rest)} more", sum(v for _, v in rest)))
    with open(os.path.join(d, "networks.svg"), "w", encoding="utf-8") as f:
        f.write(bar_chart(
            "Records by network",
            f"{len(nets)} networks · build {stats.get('generated', '')}",
            top, lambda n: QUIET if n.startswith("+") else NEUTRAL))


def render(stats=None):
    if stats is None:
        with open(os.path.join(DATA, "stats.json"), encoding="utf-8") as f:
            stats = json.load(f)
    write_badges(stats)
    write_charts(stats)


if __name__ == "__main__":
    render()
    print("badges and charts rendered")
