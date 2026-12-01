<p align="center"><img src="assets/banner.svg" alt="wallet-attribution - who is behind a crypto address" width="100%"></p>

<p align="center">
  <a href="https://github.com/prettydeath/wallet-attribution/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/prettydeath/wallet-attribution/actions/workflows/tests.yml/badge.svg"></a>
  <a href="https://github.com/prettydeath/wallet-attribution/actions/workflows/refresh.yml"><img alt="weekly refresh" src="https://github.com/prettydeath/wallet-attribution/actions/workflows/refresh.yml/badge.svg"></a>
  <a href="https://github.com/prettydeath/wallet-attribution/releases/latest"><img alt="release" src="https://img.shields.io/github/v/release/prettydeath/wallet-attribution?label=release&color=1A2330"></a>
  <img alt="data date" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fupdated.json">
  <img alt="networks" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fnetworks.json">
  <img alt="format" src="https://img.shields.io/badge/format-CSV%20%2B%20JSON-6f42c1">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-green">
</p>

<h3 align="center">One open dataset of labelled crypto addresses: exchanges, sanctions, hacks, ransomware, scams, mixers and frozen stablecoin wallets.</h3>

<p align="center"><b><a href="https://github.com/prettydeath/wallet-attribution/releases/latest">Latest release</a></b> · <a href="https://github.com/prettydeath/wallet-attribution/raw/main/data/_all.csv.gz">Download everything (CSV.gz)</a> · <a href="schema.md">Schema</a> · <a href="CHANGELOG.md">Changelog</a> · <a href="#sources">Sources</a></p>

<p align="center">
  <img alt="addresses" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Faddresses.json&style=for-the-badge">
  <img alt="exchange wallets" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fexchange.json&style=for-the-badge">
  <img alt="frozen" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Ffrozen.json&style=for-the-badge">
  <img alt="OFAC SDN" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fsanctioned.json&style=for-the-badge">
  <img alt="ransomware" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fransomware.json&style=for-the-badge">
  <img alt="hacks" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fhack.json&style=for-the-badge">
  <img alt="scams" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprettydeath%2Fwallet-attribution%2Fmain%2Fdata%2Fbadges%2Fscam.json&style=for-the-badge">
</p>

## Why

- **One schema, many chains.** Bitcoin, Ethereum, TRON and dozens more networks, from 13 free sources, merged into the same thirteen columns per address.
- **Every claim is kept.** An address that is both an exchange wallet and frozen by Tether says so (`categories = frozen;exchange`), with the method behind each label: official disclosure, on-chain event, curated list, scraped label or leak.
- **Checked, not just copied.** Sanctions are verified against the current OFAC SDN list, stablecoin freezes are replayed from the issuers' own on-chain actions so unfreezes count, and token names such as `SCAM-LTC` are not read as verdicts.
- **Fresh and auditable.** A weekly workflow rebuilds everything and opens a pull request with a row-level diff. Each merge becomes a dated release.

## Look up an address

```bash
curl -sL https://github.com/prettydeath/wallet-attribution/raw/main/data/_all.csv.gz \
  | gunzip | grep -i 0x28c6c06298d514db089934071355e5743bf21d60
```

```python
import pandas as pd

df = pd.read_csv("https://github.com/prettydeath/wallet-attribution/raw/main/data/_all.csv.gz")
df[df.address.str.lower() == "0x28c6c06298d514db089934071355e5743bf21d60"]
# address, network, entity, label, category, source, source_url, confidence,
# last_updated, categories, tags, method, first_seen
```

```sql
-- DuckDB, straight from GitHub
SELECT category, count(*) FROM 'https://github.com/prettydeath/wallet-attribution/raw/main/data/ethereum.csv'
GROUP BY 1 ORDER BY 2 DESC;
```

> An address that is **not** in the dataset is *no data*, not a clean verdict.

## What's inside

<p align="center"><img src="data/charts/categories.svg" alt="Records by category" width="100%"></p>
<p align="center"><img src="data/charts/networks.svg" alt="Records by network" width="100%"></p>

<sub>Charts and the counters above are regenerated by every build (`scripts/render_assets.py`). Bar length is the square root of the count, so the long tail stays visible.</sub>

| Group | Categories | What it means |
|---|---|---|
| ⛔ **Risk** | `sanctioned` · `terrorism` · `ransomware` · `hack` · `scam` · `darknet` · `extremism` | OFAC SDN, terror financing, ransom payments, exploiters and drainers, phishing and fraud |
| 🧊 **Frozen** | `frozen` | USDT / USDT0 / USDC **currently** frozen by Tether or Circle on 12 chains |
| 🏦 **Services** | `exchange` · `mixer` · `gambling` · `mining` · `service` · `bridge` · `defi` · `mev` | Exchange hot/cold/deposit and proof-of-reserves wallets, mixers, casinos, pools, protocols |
| 🔎 **Context** | `entity` · `underground-mention` | A named owner outside the buckets above; an address seen in a public leak of an underground forum (low confidence, never overrides) |

Field definitions and merge rules: [`schema.md`](schema.md).

```
data/
  <network>.csv / .json      per-network files, same thirteen columns (> 50 MB gzip-compressed)
  _all.csv.gz / _all.json.gz everything combined
  stats.json                 counts by network / category / method / tag / source
  changes.csv / removed.csv  row-level diff of the latest build / rows that left
  conflicts.csv              addresses whose sources disagree
  badges/ charts/            README counters and charts
inputs/                      committed inputs (forum-leak wallets + activity cache)
scripts/                     fetch_sources.sh · fetch_onchain.py · build.py · enrich.py · …
```

## How it works

```mermaid
flowchart LR
  A["Label datasets<br/>eth-labels · etherscan-labels · GraphSense · Forta · MEW · cex-list"] --> B
  O["Official<br/>OFAC SDN · exchange proof-of-reserves"] --> B
  C["On-chain events<br/>USDT / USDC blacklists · usdt-freeze-alert"] --> B
  R["Ransomware<br/>Ransomwhere · RansomLook"] --> B
  L["Forum leaks<br/>checksum + activity filter"] --> B
  B["build.py<br/>one claim per source"] --> M{"merge by<br/>(address, network)"}
  M --> D[("data/<br/>CSV + JSON")]
  D --> P["weekly PR<br/>diff · changelog"]
  P --> V["dated release<br/>vYYYY.MM.DD"]
```

Sanctions only come from the **current OFAC SDN list**: explorer labels keep "OFAC" tags after delistings, so those are re-categorized and tagged `unverified-sanctions-label` (Tornado.Cash, delisted 2025-03-21, becomes `mixer`). When sources disagree, the most severe category wins and every other category stays in `categories`.

## Sources

| Source | Covers | Category | Link |
|--------|--------|----------|------|
| **eth-labels** | ~144k labelled addresses on 9 EVM chains (ETH, BSC, Base, Arbitrum, Optimism, Avalanche, Gnosis, Celo, WorldChain) | exchange / defi / bridge / entity | https://github.com/dawsbot/eth-labels |
| **cex-list** | Curated CEX hot-wallet addresses (Ethereum) | exchange | https://github.com/tradezon/cex-list |
| **MyEtherWallet/ethereum-lists** | Phishing / scam dark-list | scam | https://github.com/MyEtherWallet/ethereum-lists |
| **OFAC SDN (0xB10C)** | US-sanctioned addresses across BTC, ETH, LTC, BCH, XRP, TRX, BSC, ARB, and more | sanctioned | https://github.com/0xB10C/ofac-sanctioned-digital-currency-addresses |
| **DefiLlama-Adapters** | **Officially-disclosed proof-of-reserves wallets** exchanges publish on their own transparency pages — the `cex/` registry (~100 exchanges: Arkham, BingX, BitMart, BitMEX, MEXC, Crypto.com, Deribit, OSL, Phemex, WOO X, …) plus the older OKX, Binance, Bitget, Gate, KuCoin, HTX, Bitfinex, Coinbase adapters, across 40+ chains incl. BTC/LTC/DOGE/TRON/SOL/XRP/ADA cold wallets; also the address-book entries for FBI-attributed DPRK wallets, seized Silk Road funds and Mt. Gox | exchange / hack / darknet (`confidence: high`) | https://github.com/DefiLlama/DefiLlama-Adapters |
| **GraphSense TagPacks** (MIT) | ~525k curated tags, mostly **Bitcoin**: exchange clusters, mining pools, CoinJoin (Wasabi/Samourai), ransomware, sextortion spam, hacks, terrorism financing, USDT blacklist | exchange / mining / mixer / ransomware / scam / hack / terrorism / frozen | https://github.com/graphsense/graphsense-tagpacks |
| **Forta labelled-datasets** (MIT) | Phishing addresses, exploiter wallets and malicious contracts + their deployers (Ethereum, Optimism) | scam / hack | https://github.com/forta-network/labelled-datasets |
| **Ransomwhere** | Crowdsourced ransomware payment addresses with family names (Locky, Conti, Ryuk, NetWalker…), via its open export API | ransomware | https://ransomwhe.re |
| **RansomLook** (CC BY 4.0) | Ransomware wallets RansomLook curates itself, by group (its Ransomwhere mirror is skipped — already loaded directly) | ransomware | https://www.ransomlook.io/crypto |
| **USDT / USDC blacklists (on-chain)** | Addresses **currently** frozen by Tether (Ethereum + TRON) and Circle (Ethereum), rebuilt from the contracts' own `AddedBlackList`/`RemovedBlackList` and `Blacklisted`/`UnBlacklisted` events — unfreezes are applied | frozen (`confidence: high`) | Tether / Circle contracts |
| **usdt-freeze-alert** | USDT / USDT0 / USDC **currently** frozen on other chains — Arbitrum, Avalanche, Polygon, Celo, Kaia, Kava, HyperEVM, Plasma, NEAR, Aptos, TON (executed issuer multisig calls) and Solana (frozen token accounts → owner wallet) | frozen (`confidence: high`) | https://github.com/prettydeath/usdt-freeze-alert |
| **etherscan-labels** (MIT) | Scraped label pages of Etherscan, BscScan, Polygonscan, Arbiscan, Optimism, Snowtrace, FtmScan | all categories | https://github.com/brianleect/etherscan-labels |
| **Forum leaks** | Addresses found in publicly leaked databases of underground forums (BHF, Nulled, Cracked, OGUsers, Breached, Legalizer, xss.is, omerta.cc deposit addresses, …). Address + forum only — no usernames or message text; checksum-validated and kept only with on-chain activity | underground-mention (`confidence: low`, never overrides another category) | [schema.md](schema.md#forum-leaks) |

## Rebuild / update

```bash
bash scripts/fetch_sources.sh     # pull latest upstream data into ./sources
                                  # (also runs scripts/fetch_onchain.py)
python3 scripts/build.py          # normalize -> ./data  (needs: pip install pyyaml)
```

A GitHub Actions workflow (`.github/workflows/refresh.yml`) does this **every
Monday** and opens a pull request with the diff; merging it publishes a dated
release (`vYYYY.MM.DD`). What changed between builds is in `CHANGELOG.md`,
`data/changes.csv` and `data/removed.csv`. `sources/` is git-ignored — only the
normalized `data/` is versioned, which keeps diffs clean and reviewable.

<details>
<summary><b>Official exchange wallets (proof-of-reserves)</b></summary>

Exchanges publish their own wallet addresses on transparency / proof-of-reserves
pages. Those officially-disclosed wallets are pulled in via the DefiLlama-Adapters
source and tagged `category = exchange`, `confidence = high`,
`source = defillama-cex` — including **cold wallets** on non-EVM chains
(BTC, LTC, DOGE, TRON, Solana, XRP, Cardano…) that the label datasets miss.
This is the cleanest free way to attribute an exchange's *own* declared wallets.

</details>

<details>
<summary><b>On-chain and open-API sources (<code>fetch_onchain.py</code>)</b></summary>

`scripts/fetch_onchain.py` (run by `fetch_sources.sh`) snapshots data that lives
on-chain or behind open APIs into `sources/onchain/`:

- **Stablecoin blacklists.** Every blacklist / un-blacklist event of USDT
  (Ethereum, TRON) and USDC (Ethereum) is replayed in order, so the result is the
  *current* frozen set: an address Circle unfroze in 2025 (e.g. the Tornado.Cash
  router after its OFAC delisting) is not included.
- **Frozen wallets on other chains** from the public
  [usdt-freeze-alert](https://github.com/prettydeath/usdt-freeze-alert) database:
  executed freeze / unfreeze calls are replayed the same way.
- **Ransomwhere** export and **RansomLook**'s own ransomware wallets.

No API key is strictly needed, but a free Etherscan key is **recommended**: put it
in the `ETHERSCAN_API_KEY` environment variable (several keys may be given,
comma-separated; they are rotated). Without a key the script falls back to the
keyless Blockscout API, which is throttled and whose index was found to miss a few
2020 USDT events. TRON events come from TronGrid. A failed refresh keeps the
previous snapshot.

</details>

<details>
<summary><b>Live API enrichment (CSV-driven)</b></summary>

The static datasets cover *known* wallets. To attribute addresses they miss —
especially **TRON exchange deposit/hot wallets** tagged on Tronscan
(`Binance-Hot`, `OKX`, `Bybit`, …) — use the enricher. It is configured with two
plain CSV files.

**1. Put your API keys in `config/providers.csv`** and flip `enabled` to `true`:

```csv
provider,api_key,enabled,base_url,sleep
tronscan,YOUR_TRONSCAN_KEY,true,,0.25
trongrid,,false,,0.25
etherscan,YOUR_ETHERSCAN_KEY,false,,0.25
```

**2. List the addresses in `config/addresses.csv`** (network optional — auto-detected):

```csv
address,network
TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t,tron
0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045,ethereum
```

**3. Run:**

```bash
python3 scripts/enrich.py            # reads both CSVs, appends results
python3 scripts/build.py             # fold the new labels into data/
```

| Provider (`providers.csv`) | Networks | What it returns | API key |
|----------|----------|-----------------|---------|
| `tronscan` | TRON | Public address tags incl. exchange names (`Binance-Hot`, …) — the strongest free TRON attribution | recommended (free at tronscan.org) |
| `trongrid` | TRON | Account metadata — flags smart-contract addresses (no public labels) | optional |
| `etherscan` | ETH, BSC, Polygon, Arbitrum, Optimism, Base, … | Verified-contract names via the Etherscan **v2** unified API (one key, all chains) | required |
| `goplus` | 30+ EVM chains | Risk flags from GoPlus Security (SlowMist / BlockSec data): sanctioned, hack, scam, darknet, mixer. Clean addresses yield no label | none (keyless, rate-limited) |

```bash
python3 scripts/enrich.py --addresses TR7...,TX...      # inline instead of the CSV
python3 scripts/enrich.py --from-data --network tron --limit 200  # enrich gaps in data/
python3 scripts/enrich.py --dry-run                     # print, write nothing
python3 scripts/enrich.py --selftest                    # verify parsing offline (no network)
```

Results are appended (de-duplicated) to `enriched/api_labels.jsonl`, which is
committed and re-read by `build.py`. To add a provider, subclass `Provider` in
`scripts/enrich.py`, implement `endpoint()` + `_parse()`, and add it to
`PROVIDER_CLASSES` and `config/providers.csv`.

</details>

## Coverage notes (honest limitations)

- **EVM chains are richest** — most labels come from `eth-labels`.
- **Scraped labels.** `eth-labels` and `etherscan-labels` are third-party MIT
  repositories built by scraping Etherscan-family explorers, whose terms restrict
  scraping. This project does not scrape; it redistributes those repositories as
  published and marks every such record `method: scraped`. If that matters for
  your use, filter `method != scraped`. On BSC this is ~3.2k of 3.5k records,
  mostly token / LP-pair contracts (`entity`), not attributions of who owns a wallet.
- **Token names are not verdicts.** A ticker such as `SCAM`, `PONZI` or `WASABI`
  in a token or LP-pair label (`BSCswap: SCAM-LTC`) does not trigger `scam` /
  `mixer`; only the source's own slug (`heist`, `phish-hack`, …) does.
- **Bitcoin** is well covered (~500k addresses) thanks to GraphSense TagPacks —
  but most of its exchange tags come from address **clustering** (`confidence: medium`)
  and the dataset is largely historical (many tags date from 2013–2020).
- `mixer` on Bitcoin includes CoinJoin **output** addresses (Wasabi / Samourai):
  they show the coins were mixed, not that the owner is a mixer operator.
- **Forum-leak mentions** (`underground-mention`) say an address appeared on a
  forum, not who owns it — seller, buyer, escrow or an exchange deposit.
- **TRON** entity labels are thin in public repos; enrich against **Tronscan**.
  **Dogecoin** has no public labelled list yet.
- Public lists cover exchanges' **main hot/cold wallets**, not the per-user deposit
  addresses an exchange issues to each customer — those are only recoverable through
  on-chain **tracing**.

<details>
<summary><b>How to extend it</b></summary>

Add a `load_<source>()` function in `scripts/build.py` that calls `add(...)` (one
claim per address: entity, label, category, source, url, confidence), give the
source a `method` in `SOURCE_METHOD`, and add its fetch to `scripts/fetch_sources.sh`
or `scripts/fetch_onchain.py`. The merge handles overlaps automatically.

To add a **category**: give it a rank in `CATEGORY_PRIORITY`, map label slugs to it
in `SLUG_CATEGORY` (and/or a keyword tuple in `categorize()`), and describe it in
[`schema.md`](schema.md).

```bash
pip install pyyaml pytest
pytest -q tests
```

</details>

## Used by

[wallet-risk-intel](https://github.com/lethanhlam2794/wallet-risk-intel) · [aml-checker](https://github.com/Asapsobi/aml-checker-v1) · [RANKR](https://github.com/wlylabs/RANKR) · [bitcoin-address-labels](https://github.com/sorukumar/bitcoin-address-labels) · [LEDGERHUNT](https://github.com/Wh0mever/LEDGERHUNT-CRYPTO) · [usdt-freeze-alert](https://github.com/prettydeath/usdt-freeze-alert) · [drainer-watch](https://github.com/prettydeath/drainer-watch)

## Citing

See [`CITATION.cff`](CITATION.cff). Dated GitHub releases are set up for Zenodo archiving (a DOI per release under one concept DOI).

## Licensing

The **code** (scripts and tooling) is released under the MIT License — see
[`LICENSE`](LICENSE).

The **data** under `data/` aggregates third-party datasets, each of which retains
its own upstream license (see [Sources](#sources)). Review those before any
redistribution or commercial use. RansomLook data is CC BY 4.0; the OFAC SDN data
is US-government public record.
