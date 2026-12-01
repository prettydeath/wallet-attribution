# Schema

Every record — in both the per-network CSV and JSON files — has the same thirteen fields.
The first nine are the original schema; `categories`, `tags`, `method` and `first_seen`
were added in November 2026 and are appended at the end, so positional readers keep working.

| Field          | Type   | Description                                                                 |
|----------------|--------|-----------------------------------------------------------------------------|
| `address`      | string | The wallet/contract address, original casing (EVM matched case-insensitively). |
| `network`      | string | Chain slug: `ethereum`, `bsc`, `polygon`, `base`, `arbitrum`, `optimism`, `avalanche`, `gnosis`, `celo`, `worldchain`, `tron`, `bitcoin`, `litecoin`, `bitcoin-cash`, `dogecoin`, `xrp`, … |
| `entity`       | string | Owning entity / project, e.g. `Binance`, `Uniswap`, `OFAC SDN`.             |
| `label`        | string | Human-readable name tag, e.g. `Binance 14`, `Tornado.Cash Router`.          |
| `category`     | string | One of the categories below (`exchange`, `sanctioned`, `scam`, `hack`, `ransomware`, `mixer`, `mining`, …). |
| `source`       | string | Upstream dataset(s). Multiple joined with `+` when records were merged.      |
| `source_url`   | string | Link to the upstream dataset.                                               |
| `confidence`   | string | `high` (curated / official lists), `medium` (scraped labels) or `low` (an address seen in a forum leak, nothing more). |
| `last_updated` | string | ISO date the record was (re)built.                                          |
| `categories`   | string | Every category any source gave the address, most severe first, `;`-separated (e.g. `frozen;exchange`). `category` is the first one. |
| `tags`         | string | `;`-separated qualifiers — see *Tags* below.                                 |
| `method`       | string | How the strongest source behind `category` knows it: `official` (OFAC list, exchange's own proof-of-reserves disclosure), `onchain-event` (stablecoin blacklist events), `curated` (GraphSense, Forta, cex-list, MEW, Ransomwhere, RansomLook), `api` (enrich.py providers), `scraped` (explorer label pages), `leak` (public leaks of underground forums). |
| `first_seen`   | string | ISO date of the first build that contained the record. Records present before the schema change carry their last build date before it (`2026-10-01`). |

## Uniqueness & merge rules

The primary key is `(address, network)` — EVM addresses are lower-cased for matching.
When the same address appears in more than one source, records are **merged**, not duplicated:

- Every source's claim is kept: all categories go to `categories`.
- The **higher-priority (more severe) category** becomes `category`, in this order:
  `sanctioned > terrorism > ransomware > hack > scam = darknet > extremism = frozen
  > exchange = mixer > gambling = mining = service = bridge > mev = defi > entity = underground-mention`; a forum mention never replaces a named entity (ties keep the source loaded first).
  On a tie the record seen first is kept.
- Missing `entity` / `label` fields are back-filled from the other record.
- All contributing sources are kept in `source`, joined with `+`.
- The record takes the highest confidence among the sources backing the winning category.
- **Sanctions are verified.** Only the current OFAC SDN list (`ofac-sdn`) can make
  an address `sanctioned`. A sanction label from any other dataset (Etherscan
  "OFAC Blocked", eth-labels, GraphSense) is re-read without the sanction words —
  `Tornado.Cash: Router` becomes `mixer` — and tagged `unverified-sanctions-label`.
  Tornado.Cash was removed from the SDN list on 2025-03-21; its addresses also get
  `ofac-delisted-2025-03-21`.
- Strings that are not a valid address for their network (truncated `0x12…ab`
  scrape artefacts, page text) are dropped; an address filed under the wrong
  chain is re-routed by its format.

So a Binance address that is also in the curated CEX list keeps `category = exchange`
and `source = cex-list+eth-labels`.

## Category definitions

| Category | Meaning | Main sources |
|----------|---------|--------------|
| `sanctioned` | On the US OFAC SDN list (or tagged "OFAC Blocked"). | ofac-sdn, graphsense, eth-labels |
| `terrorism` | Terrorism-financing campaigns (e.g. US forfeiture of al-Qaeda wallets). | graphsense |
| `ransomware` | Ransom payment addresses (Locky, Ryuk, …). | ransomwhere, ransomlook, graphsense |
| `hack` | Exploiters, heist wallets, drainers, attributed state hackers (Lazarus / DPRK). | eth-labels, forta, graphsense, defillama |
| `scam` | Phishing, fraud, ponzi, sextortion-spam, dark-list addresses. | mew, forta, graphsense, eth-labels |
| `darknet` | Darknet markets (e.g. seized Silk Road wallets). | defillama |
| `extremism` | Donation addresses of extremist groups. | graphsense |
| `frozen` | Blacklisted by a stablecoin issuer (USDT/USDC) / "Blocked" on Etherscan. Records with source `tether-blacklist` / `circle-blacklist` are the **current** on-chain state (`high`); others are older label snapshots and may since have been unfrozen. | tether-/circle-blacklist (contract events on ETH/TRON; usdt-freeze-alert on other chains), graphsense, eth-labels |
| `exchange` | Centralised-exchange hot/cold/deposit wallets (Binance, Coinbase, OKX…). | defillama, cex-list, eth-labels, graphsense |
| `mixer` | Mixers and CoinJoin coordinators/outputs (Tornado.Cash, Wasabi, Samourai…). | graphsense, eth-labels |
| `gambling` | Online casinos, dice and betting contracts. | graphsense, eth-labels |
| `mining` | Mining pools and payout addresses. | graphsense, eth-labels |
| `service` | Payment processors, custodial wallets, OTC desks, fiat gateways. | graphsense, eth-labels |
| `bridge` | Cross-chain bridges. | eth-labels |
| `mev` | MEV bots and block builders. | eth-labels |
| `defi` | DeFi protocol contracts (DEXes, lending, staking…). | eth-labels, graphsense |
| `underground-mention` | The address appears in a public leak of an underground forum (posts, private messages, or the forum's own deposit addresses). It does **not** say who owns it — seller, buyer, escrow or an exchange deposit — so it never overrides another category. | forum-leaks |
| `entity` | A known named entity that doesn't fit the buckets above. | all |

Labels from free-form datasets (eth-labels, etherscan-labels) are categorised by
`categorize()` in `scripts/build.py`: severe keywords first (OFAC → hack → scam →
mixer), then the exact label-slug table `SLUG_CATEGORY`, then softer keywords
(exchange, gambling, mining, MEV, bridge, DeFi). GraphSense tags map through
`GS_ABUSE` (what the funds were used for — wins) and `GS_CATEGORY`.

## Tags

| Tag | Meaning |
|-----|---------|
| `hot-wallet` / `cold-wallet` / `deposit` | Wallet role named in the label. |
| `proof-of-reserves` | Officially disclosed by the exchange (DefiLlama `cex/`). |
| `deployer` | Deployer of a (malicious) contract. |
| `router` | Protocol router contract. |
| `frozen-current` | In the **current** USDT/USDC blacklist (replayed contract events). |
| `unverified-sanctions-label` | Some dataset called it sanctioned, the current SDN list does not. |
| `ofac-delisted-2025-03-21` | Tornado.Cash address delisted by OFAC. |
| `forum:<name>` | Seen in the public leak of that underground forum (added even when another category wins). |
| `forum-deposit` | A deposit address the forum issued to a user (custodial, controlled by the forum operator). |

Tags from free-text sources (MEW dark-list comments) are not derived.

## Forum leaks

`source = forum-leaks`, `method = leak`, `confidence = low`, `category = underground-mention`.
Wallet addresses extracted from databases of underground forums that have leaked
publicly (BHF, Nulled, Cracked, OGUsers, Breached, xss.is, omerta.cc and others).
Only the fact *"this address appears on forum X"* is published: no usernames,
no message text, no links to the dumps. Databases obtained through seizures or
from criminal cases are not used.

- `label`: `Mentioned on <forum> (<year> leak, <n> messages)`, or
  `<forum> user deposit address (<year> leak)` for addresses the forum generated.
- Every address passes a checksum check (base58check / bech32) and must have
  on-chain activity (`scripts/check_activity.py`, cached in
  `inputs/forum_activity.csv`); an EVM address is placed on Ethereum or BSC,
  wherever it transacted.
- The input is `inputs/forum_wallets.csv` (address, network, forum, kind,
  mentions), prepared by `scripts/prepare_forum.py`.

## Build artefacts

| File | Content |
|------|---------|
| `data/stats.json` | Counts by network / category / method / tag / source, conflicts, last diff summary. |
| `data/changes.csv` | Row-level diff of the latest build that changed something: `added`, `removed`, `category_changed` (with old/new category). |
| `data/removed.csv` | Cumulative list of rows that left the dataset, with `first_seen` and `removed_at`; a row that comes back is dropped from it. |
| `data/conflicts.csv` | Addresses whose sources disagree in a way worth reviewing: a "bad" category (sanctioned, terrorism, ransomware, hack, scam, darknet, extremism) together with a benign one (exchange, defi, bridge, service, mining, mev). |
| `CHANGELOG.md` | One section per build date with the change counts. |
