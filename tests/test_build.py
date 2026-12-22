"""Tests for the merge / categorization logic in scripts/build.py."""
import importlib.util
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "build", os.path.join(ROOT, "scripts", "build.py"))
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

ROUTER = "0xd90e2f925da726b50c4ed8d0fb90ad053324f31b"
BINANCE = "0x28c6c06298d514db089934071355e5743bf21d60"


@pytest.fixture(autouse=True)
def fresh_records():
    build.records.clear()
    build.SKIPPED.clear()
    yield
    build.records.clear()
    build.SKIPPED.clear()


def final(address, network="ethereum", first_seen=None):
    key = (build.evm_lower(address), network)
    return build.finalize(build.records[key], first_seen)


# --- categorize ---------------------------------------------------------------

@pytest.mark.parametrize("entity,label,expected", [
    ("ofac-sanctions-lists", "Tornado.Cash: Router", "sanctioned"),
    ("", "Fake_Phishing123", "scam"),
    ("", "Ronin Bridge Exploiter", "hack"),
    ("tornado-cash", "Tornado.Cash: 1 ETH", "mixer"),
    ("binance", "Binance 14", "exchange"),
    ("blocked", "Blocked: 0x12", "frozen"),
    ("", "F2Pool Old", "mining"),
    ("uniswap", "Uniswap V3: Router", "defi"),
    ("", "Wormhole: Portal Token Bridge", "bridge"),
    ("", "Some Named Wallet", "entity"),
])
def test_categorize(entity, label, expected):
    assert build.categorize(entity, label) == expected


@pytest.mark.parametrize("entity,label,expected", [
    # tickers and LP pairs are names, not verdicts
    ("bscswap", "BSCswap: SCAM-LTC", "entity"),
    ("sushiswap", "SushiSwap: $PONZI-DAI", "defi"),
    ("burgerswap", "BurgerSwap: WASABI", "entity"),
    ("old-contract", "Bernie Madoff: Old PONZI Token", "entity"),
    ("binance-pegged", "Tornado.Cash: TORN Token", "entity"),
    # ...but the source's own slug still decides
    ("heist", "JAC: JAC Token", "hack"),
    # donation / grant addresses and substrings
    ("donate", "Tornado.Cash: Donate", "entity"),
    ("donate", "EtherScamDB: Donate", "entity"),
    ("gitcoin-grants", "Gitcoin Grants: Tornado.cash", "entity"),
    ("charity", "Endaoment: Vermont Hackerspaces Inc", "entity"),
    ("gambling", "BankHeist4D", "gambling"),
    ("reflexer-finance", "Reflexer: CoinJoin", "entity"),
    # real ones keep working
    ("mixer", "Tornado.Cash: 1,000 USDT", "mixer"),
    ("tornado-cash", "Tornado.Cash: Router", "mixer"),
    ("filament-exploit", "Filament Exploiter 48", "hack"),
    ("phish-hack", "Inferno Drainer", "hack"),
    ("bridged-token", "Fake_Phishing325636", "scam"),
    ("typhoon-network", "Typhoon Network: 10 BNB", "mixer"),
    ("typhoon-network", "Typhoon Network: Community Locked Token", "entity"),
])
def test_categorize_false_positives(entity, label, expected):
    assert build.categorize(entity, label) == expected


# --- sanctions ----------------------------------------------------------------

def test_stale_ofac_label_is_demoted_and_tagged():
    build.add(ROUTER, "ethereum", "Tornado.Cash", "Tornado.Cash: Router",
              "sanctioned", "eth-labels", "u", "medium")
    r = final(ROUTER)
    assert r["category"] == "mixer"
    assert "sanctioned" not in r["categories"]
    tags = r["tags"].split(";")
    assert "unverified-sanctions-label" in tags
    assert "ofac-delisted-2025-03-21" in tags
    assert "router" in tags


def test_current_ofac_list_keeps_sanctioned():
    build.add(ROUTER, "ethereum", "Tornado.Cash", "Tornado.Cash: Router",
              "sanctioned", "eth-labels", "u", "medium")
    build.add(ROUTER, "ethereum", "OFAC SDN", "OFAC sanctioned (ETH)",
              "sanctioned", "ofac-sdn", "u2", "high")
    r = final(ROUTER)
    assert r["category"] == "sanctioned"
    assert r["confidence"] == "high"
    assert r["method"] == "official"
    assert "unverified-sanctions-label" not in r["tags"]
    assert r["source"].split("+")[0] == "ofac-sdn"


def test_sanction_claim_without_other_meaning_becomes_entity():
    build.add("1BoatSLRHtKNngkdXEeobR76b53LETtpyT", "bitcoin", "",
              "OFAC Sanctioned", "sanctioned", "graphsense", "u", "high")
    r = final("1BoatSLRHtKNngkdXEeobR76b53LETtpyT", "bitcoin")
    assert r["category"] == "entity"
    assert "unverified-sanctions-label" in r["tags"]
    assert "ofac-delisted-2025-03-21" not in r["tags"]


# --- merge --------------------------------------------------------------------

def test_merge_keeps_all_categories_most_severe_first():
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u1", "medium")
    build.add(BINANCE, "ethereum", "", "USDT blacklisted by Tether", "frozen",
              "tether-blacklist", "u2", "high")
    r = final(BINANCE)
    assert r["category"] == "frozen"
    assert r["categories"] == "frozen;exchange"
    assert r["entity"] == "Binance"          # back-filled from the other claim
    assert r["label"] == "USDT blacklisted by Tether"
    assert r["source"] == "tether-blacklist+eth-labels"
    assert r["confidence"] == "high"
    assert r["method"] == "onchain-event"
    assert "frozen-current" in r["tags"]


def test_tie_keeps_first_claim_and_high_confidence_from_any_tied_source():
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u1", "medium")
    build.add(BINANCE, "ethereum", "Binance", "Binance (hot wallet)",
              "exchange", "cex-list", "u2", "high")
    r = final(BINANCE)
    assert r["label"] == "Binance 14"
    assert r["source_url"] == "u1"
    assert r["confidence"] == "high"
    assert r["method"] == "curated"
    assert "hot-wallet" in r["tags"]


def test_lower_category_does_not_raise_confidence():
    build.add(BINANCE, "ethereum", "", "Fake_Phishing1", "scam",
              "eth-labels", "u1", "medium")
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "cex-list", "u2", "high")
    r = final(BINANCE)
    assert r["category"] == "scam"
    assert r["confidence"] == "medium"
    assert build.is_conflict(r)


def test_free_text_sources_do_not_produce_tags():
    build.add(BINANCE, "ethereum", "", "fake deposit page, cold wallet scam",
              "scam", "mew-ethereum-lists", "u", "medium")
    assert final(BINANCE)["tags"] == ""


def test_first_seen_is_carried_over():
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")
    assert final(BINANCE, first_seen="2026-10-01")["first_seen"] == "2026-10-01"
    assert final(BINANCE)["first_seen"] == build.TODAY


def test_invalid_and_rerouted_addresses():
    build.add("0x12…ab", "ethereum", "", "junk", "scam", "x", "u")
    assert not build.records
    tron = "TNPeeaaFB7K9cmo4uQpcU32zGK8G1NYqeL"
    build.add(tron, "ethereum", "", "TRON addr on wrong chain", "scam", "x", "u")
    assert (tron, "tron") in build.records


# --- outputs ------------------------------------------------------------------

def _row(addr, cat, **kw):
    return {"address": addr, "network": "ethereum", "category": cat,
            "entity": kw.get("entity", ""), "label": "", "source": "s",
            "first_seen": kw.get("first_seen", "2026-10-01"),
            "last_updated": "2026-10-01"}


def test_diff_builds():
    prev = {("0xa", "ethereum"): _row("0xa", "sanctioned"),
            ("0xb", "ethereum"): _row("0xb", "exchange")}
    cur = {("0xa", "ethereum"): _row("0xa", "mixer"),
           ("0xc", "ethereum"): _row("0xc", "scam")}
    ch = {c["address"]: c for c in build.diff_builds(prev, cur)}
    assert ch["0xa"]["change"] == "category_changed"
    assert (ch["0xa"]["old_category"], ch["0xa"]["new_category"]) == (
        "sanctioned", "mixer")
    assert ch["0xb"]["change"] == "removed"
    assert ch["0xc"]["change"] == "added"
    assert all(c["date"] == build.TODAY for c in ch.values())


def test_json_text_is_valid_one_record_per_line():
    rows = [build.finalize({"address": BINANCE, "network": "ethereum",
                            "claims": [{"entity": "Binance", "label": "B",
                                        "category": "exchange",
                                        "source": "cex-list",
                                        "source_url": "u",
                                        "confidence": "high"}]})]
    text = build._json_text(rows)
    assert json.loads(text)[0]["address"] == BINANCE
    assert list(json.loads(text)[0]) == build.FIELDS
    assert len(text.strip().splitlines()) == 3
    assert json.loads(build._json_text([])) == []


def test_write_outputs_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "OUT", str(tmp_path / "data"))
    monkeypatch.setattr(build, "ROOT", str(tmp_path))
    # build 1 (no baseline -> no diff files)
    build.add(ROUTER, "ethereum", "Tornado.Cash", "Tornado.Cash: Router",
              "sanctioned", "eth-labels", "u", "medium")
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")
    s1 = build.write_outputs()
    assert s1["total"] == 2 and "changes" not in s1
    assert not (tmp_path / "data" / "changes.csv").exists()
    # build 2: Binance gone, a new address appears
    build.records.clear()
    build.add(ROUTER, "ethereum", "Tornado.Cash", "Tornado.Cash: Router",
              "sanctioned", "eth-labels", "u", "medium")
    build.add("0x" + "1" * 40, "ethereum", "", "Fake_Phishing9", "scam",
              "forta", "u", "medium")
    s2 = build.write_outputs()
    assert s2["changes"]["added"] == 1 and s2["changes"]["removed"] == 1
    removed = build._read_csv("removed.csv")
    assert [r["address"] for r in removed] == [BINANCE]
    assert removed[0]["removed_at"] == build.TODAY
    log = (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8")
    assert log.count(f"## {build.TODAY}") == 1
    # build 3: identical -> keeps last diff, changelog section not duplicated
    s3 = build.write_outputs()
    assert s3["changes"] == s2["changes"]
    assert (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8") == log
    # build 4: Binance returns -> leaves removed.csv
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")
    build.write_outputs()
    assert build._read_csv("removed.csv") == []
    all_rows = {r["address"]: r for r in build._read_csv("_all.csv")}
    assert all_rows[ROUTER]["category"] == "mixer"
    assert all_rows[ROUTER]["first_seen"] == build.TODAY


# --- forum leaks --------------------------------------------------------------

@pytest.mark.parametrize("src,expected", [
    ("bhf_io_2018", ("bhf.io", "2018")),
    ("darkmoney", ("darkmoney", "")),
    ("ru_botmastersupport_com_2021", ("ru.botmastersupport.com", "2021")),
    ("help_hack_2016", ("help_hack", "2016")),
    ("omerta_cc_2021", ("omerta.cc", "2021")),
])
def test_forum_name(src, expected):
    assert build.forum_name(src) == expected


def _forum_inputs(tmp_path, monkeypatch, wallets, activity):
    (tmp_path / "inputs").mkdir()
    (tmp_path / "inputs" / "forum_wallets.csv").write_text(
        "address,network,forum,kind,mentions\n" + wallets, encoding="utf-8")
    (tmp_path / "inputs" / "forum_activity.csv").write_text(
        "address,network,n_tx,checked\n" + activity, encoding="utf-8")
    monkeypatch.setattr(build, "ROOT", str(tmp_path))


BTC = "1BoatSLRHtKNngkdXEeobR76b53LETtpyT"


def test_forum_mention_is_low_and_tagged(tmp_path, monkeypatch):
    _forum_inputs(tmp_path, monkeypatch,
                  f"{BTC},bitcoin,legalizer_2018,mention,3\n",
                  f"{BTC},bitcoin,12,2026-11-28\n")
    assert build.load_forum_leaks() == 1
    r = final(BTC, "bitcoin")
    assert r["category"] == "underground-mention"
    assert r["confidence"] == "low"
    assert r["method"] == "leak"
    assert r["entity"] == "legalizer"
    assert r["label"] == "Mentioned on legalizer (2018 leak, 3 messages)"
    assert r["tags"] == "forum:legalizer"


def test_forum_drops_inactive_and_routes_evm_to_active_chain(tmp_path,
                                                             monkeypatch):
    evm = "0x" + "a" * 40
    _forum_inputs(tmp_path, monkeypatch,
                  f"{BTC},bitcoin,nulled_2016,mention,1\n"
                  f"{evm},ethereum,omerta_cc_2021,user_deposit,1\n",
                  f"{BTC},bitcoin,0,2026-11-28\n"
                  f"{evm},ethereum,0,2026-11-28\n{evm},bsc,4,2026-11-28\n")
    assert build.load_forum_leaks() == 1
    assert (BTC, "bitcoin") not in build.records
    assert (evm, "ethereum") not in build.records
    r = final(evm, "bsc")
    assert r["label"] == "omerta.cc user deposit address (2021 leak)"
    assert r["tags"] == "deposit;forum-deposit;forum:omerta.cc"


def test_forum_never_overrides_and_only_adds_tag(tmp_path, monkeypatch):
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")
    _forum_inputs(tmp_path, monkeypatch,
                  f"{BINANCE},ethereum,cracked_2019,mention,2\n",
                  f"{BINANCE},ethereum,99,2026-11-28\n")
    build.load_forum_leaks()
    r = final(BINANCE)
    assert r["category"] == "exchange" and r["entity"] == "Binance"
    assert r["confidence"] == "medium"
    assert r["categories"] == "exchange;underground-mention"
    assert "forum:cracked" in r["tags"].split(";")
    assert not build.is_conflict(r)


def test_forum_mention_does_not_replace_named_entity(tmp_path, monkeypatch):
    link = "0x514910771af9ca656af840dff83e8264ecf986ca"
    build.add(link, "ethereum", "chainlink", "Chainlink: LINK Token", "entity",
              "eth-labels", "u", "medium")
    _forum_inputs(tmp_path, monkeypatch,
                  f"{link},ethereum,breached_vc_2022,mention,1\n",
                  f"{link},ethereum,5,2026-11-28\n")
    build.load_forum_leaks()
    r = final(link)
    assert r["category"] == "entity" and r["label"] == "Chainlink: LINK Token"
    assert r["categories"] == "entity;underground-mention"
    assert "forum:breached.vc" in r["tags"]


def test_ransomlook_own_addresses(tmp_path, monkeypatch):
    (tmp_path / "onchain").mkdir()
    (tmp_path / "onchain" / "ransomlook.json").write_text(json.dumps([
        {"address": "0xD9E1D84369bf37Cdf06290846C95800e68A4Ff61",
         "network": "ethereum", "group": "shadowbyt3$", "family": ""},
        {"address": "bc1q0atx8akuccr0xctgt4yq4suwfl58kca0h2m5w3",
         "network": "bitcoin", "group": "blackwater", "family": "BlackWater"},
    ]), encoding="utf-8")
    monkeypatch.setattr(build, "SRC", str(tmp_path))
    assert build.load_ransomlook() == 2
    r = final("0xD9E1D84369bf37Cdf06290846C95800e68A4Ff61")
    assert r["category"] == "ransomware" and r["method"] == "curated"
    assert r["entity"] == "shadowbyt3$"
    assert r["source_url"] == "https://www.ransomlook.io/crypto/shadowbyt3%24"
    b = final("bc1q0atx8akuccr0xctgt4yq4suwfl58kca0h2m5w3", "bitcoin")
    assert b["label"] == "BlackWater ransomware"


def test_freeze_alert_other_chains(tmp_path, monkeypatch):
    (tmp_path / "onchain").mkdir()
    (tmp_path / "onchain" / "freeze_alert.json").write_text(json.dumps([
        {"address": "0xa8ba80e21271742f94bbc2e9937b9b94b6aed1b4",
         "network": "avalanche", "token": "USDT", "issuer": "Tether",
         "frozen_at": "2022-09-18T09:36:27Z", "tx": "0x1"},
        {"address": "Aw6YNM6EZMpAUtEi3HJK75DBP6UAa2U4natSnVtKBiMU",
         "network": "solana", "token": "USDC", "issuer": "Circle",
         "frozen_at": "2026-11-07T01:40:37Z", "tx": "s"},
    ]), encoding="utf-8")
    monkeypatch.setattr(build, "SRC", str(tmp_path))
    assert build.load_freeze_alert() == 2
    r = final("0xa8ba80e21271742f94bbc2e9937b9b94b6aed1b4", "avalanche")
    assert r["category"] == "frozen" and r["confidence"] == "high"
    assert r["method"] == "onchain-event" and "frozen-current" in r["tags"]
    assert r["label"] == "USDT frozen by Tether"
    s = final("Aw6YNM6EZMpAUtEi3HJK75DBP6UAa2U4natSnVtKBiMU", "solana")
    assert s["source"] == "circle-blacklist"
    assert s["label"] == "USDC frozen by Circle (token account owner)"


def test_changelog_keeps_hand_written_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "ROOT", str(tmp_path))
    (tmp_path / "CHANGELOG.md").write_text(
        f"# Data changelog\n\nintro\n\n## {build.TODAY}\n\n- new source `x`\n"
        "- total records: 10\n- added: 1\n- removed: 0\n- category changed: 1\n"
        "  - entity → scam: 1\n\n## 2020-01-01\n\n- total records: 9\n",
        encoding="utf-8")
    build.update_changelog({"total": 12, "added": 2, "removed": 0,
                            "category_changed": 0, "transitions": []})
    text = (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8")
    today = text.split(f"## {build.TODAY}\n", 1)[1].split("\n## ", 1)[0]
    assert "- new source `x`" in today
    assert "- total records: 12" in today and "total records: 10" not in today
    assert "entity → scam" not in today
    assert text.count(f"## {build.TODAY}") == 1 and "## 2020-01-01" in text


# --- a source that failed to load must not wipe its rows -----------------------

FROZEN_TRON = "TXyz" + "1" * 30
FROZEN_ETH = "0x" + "2" * 40


def _two_builds(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "OUT", str(tmp_path / "data"))
    monkeypatch.setattr(build, "ROOT", str(tmp_path))
    monkeypatch.setattr(build, "_valid", lambda a, n: True)
    build.add(FROZEN_ETH, "ethereum", "Binance", "Binance 7", "exchange",
              "eth-labels", "u", "medium")
    build.add(FROZEN_ETH, "ethereum", "", "USDT blacklisted by Tether",
              "frozen", "tether-blacklist", "u", "high")
    build.add(FROZEN_TRON, "tron", "", "USDT blacklisted by Tether",
              "frozen", "tether-blacklist", "u", "high")
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")
    build.write_outputs()
    build.records.clear()
    # build 2: the blacklist fetch failed, only eth-labels loaded
    build.add(FROZEN_ETH, "ethereum", "Binance", "Binance 7", "exchange",
              "eth-labels", "u", "medium")
    build.add(BINANCE, "ethereum", "Binance", "Binance 14", "exchange",
              "eth-labels", "u", "medium")


def test_skipped_source_rows_are_carried_over(tmp_path, monkeypatch):
    _two_builds(tmp_path, monkeypatch)
    build.mark_skipped({"tether-blacklist", "circle-blacklist"},
                       {"ethereum", "tron"}.__contains__)
    s = build.write_outputs()
    rows = {r["address"]: r for r in build._read_csv("_all.csv")}
    assert rows[FROZEN_TRON]["category"] == "frozen"      # not removed
    assert rows[FROZEN_ETH]["category"] == "frozen"       # not downgraded
    assert s["total"] == 3
    assert build._read_csv("removed.csv") == []


def test_skip_is_limited_to_its_networks(tmp_path, monkeypatch):
    _two_builds(tmp_path, monkeypatch)
    build.mark_skipped({"tether-blacklist"}, lambda n: n not in ("ethereum", "tron"))
    build.write_outputs()
    rows = {r["address"]: r for r in build._read_csv("_all.csv")}
    assert FROZEN_TRON not in rows
    assert rows[FROZEN_ETH]["category"] == "exchange"


def test_mass_removal_is_refused(tmp_path, monkeypatch):
    _two_builds(tmp_path, monkeypatch)
    monkeypatch.setattr(build, "MASS_REMOVAL_MIN", 0)
    monkeypatch.setattr(build, "MASS_REMOVAL_FRAC", 0)
    monkeypatch.delenv("ALLOW_MASS_REMOVAL", raising=False)
    before = (tmp_path / "data" / "_all.csv.gz").read_bytes() if (
        tmp_path / "data" / "_all.csv.gz").exists() else (
        tmp_path / "data" / "_all.csv").read_bytes()
    with pytest.raises(build.MassRemoval):
        build.write_outputs()
    after = (tmp_path / "data" / "_all.csv.gz").read_bytes() if (
        tmp_path / "data" / "_all.csv.gz").exists() else (
        tmp_path / "data" / "_all.csv").read_bytes()
    assert before == after                      # nothing was written
    monkeypatch.setenv("ALLOW_MASS_REMOVAL", "1")
    build.write_outputs()
    assert {r["address"] for r in build._read_csv("removed.csv")} == {FROZEN_TRON}
