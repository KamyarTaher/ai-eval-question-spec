from copy import deepcopy

import pytest

from eval_qspec import digest, load, resolve
from examples.replay import ARCHIVE, ROOT

from .helpers import restate


def rows(packet):
    return packet["releases"][0]["records"]


def status(q, packet):
    return resolve(q, packet)["status"]


@pytest.mark.parametrize(
    "name,expected",
    [
        ("withheld", "AMBIGUOUS_CANCEL"),
        ("version-bump", "SOURCE_MISMATCH"),
        ("harness-change", "SOURCE_MISMATCH"),
        ("retraction", "AMBIGUOUS_CANCEL"),
        ("disagreement", "AMBIGUOUS_CANCEL"),
        ("retirement", "AMBIGUOUS_CANCEL"),
        ("missing-score", "AMBIGUOUS_CANCEL"),
        ("launch-day-capture", "SOURCE_MISMATCH"),
        ("truncated-index", "SOURCE_MISMATCH"),
        ("fallback", "NO"),
    ],
)
def test_edge_packets(case, name, expected):
    q, _ = case
    packet = load(ROOT / f"edge/{name}.json")
    result = resolve(q, packet)
    assert result["status"] == expected
    if name == "fallback":
        assert result["source"].endswith(".pdf")
    else:
        assert "value" not in result


@pytest.mark.parametrize(
    "op,value,expected",
    [
        ("lt", "54.999999", "YES"),
        ("lt", "55", "NO"),
        ("lt", "55.000001", "NO"),
        ("ge", "54.999999", "NO"),
        ("ge", "55.000000", "YES"),
        ("ge", "55.000001", "YES"),
        ("ge", "100.000000", "YES"),
        ("ge", "0", "NO"),
    ],
)
def test_exact_boundary(case, op, value, expected):
    q, packet = case
    restate(q, packet, op, "55.0")
    for row in rows(packet):
        row["value"] = value
    assert status(q, packet) == expected


def test_order_and_equivalent_precision(case):
    q, packet = case
    rows(packet)[1]["value"] = "58"
    before = deepcopy(packet)
    outcome = resolve(q, packet)
    assert packet == before
    assert outcome["source"] == rows(packet)[0]["url"]
    assert outcome["value"] == "58.0"
    rows(packet).reverse()
    assert resolve(q, packet) == outcome


def test_frozen_question(case):
    q, packet = case
    q["decision"] += " Reworded after publication."
    assert resolve(q, packet)["reason"] == "question changed"


@pytest.mark.parametrize("key", ["metric", "unit", "edition", "harness"])
def test_no_swapped_protocol_even_on_secondary(case, key):
    q, packet = case
    rows(packet)[1]["protocol"][key] += "-other"
    assert status(q, packet) == "SOURCE_MISMATCH"


@pytest.mark.parametrize(
    "key,value",
    [
        ("url", "https://deploymentsafety.openai.com/gpt-6-3-astra?metric=other"),
        ("url", "https://deploymentsafety.openai.com.example/gpt-6-3-astra"),
        ("url", "https://deploymentsafety.openai.com/gpt-6-2-astra-sol"),
        ("model", "GPT-6.2 Astra"),
        ("retrieved", "2026-12-28T20:00:01Z"),
        ("retrieved", "2026-12-28T18:59:59Z"),
    ],
)
def test_source_mismatch(case, key, value):
    q, packet = case
    rows(packet)[0][key] = value
    assert status(q, packet) == "SOURCE_MISMATCH"


@pytest.mark.parametrize(
    "change",
    [
        "empty",
        "implicit-fallback",
        "duplicate",
        "no-protocol",
        "unavailable",
        "no-release",
        "incomplete",
        "retired",
        "tie",
    ],
)
def test_incomplete_evidence(case, change):
    q, packet = case
    if change == "empty":
        rows(packet).clear()
    if change == "implicit-fallback":
        rows(packet).pop(0)
    if change == "duplicate":
        rows(packet).append(deepcopy(rows(packet)[0]))
    if change == "no-protocol":
        rows(packet)[0]["protocol"] = None
    if change == "unavailable":
        for row in rows(packet):
            row.update(state="unavailable", protocol=None, value=None, sha256=None)
    if change == "no-release":
        packet["releases"] = []
    if change in ("incomplete", "retired"):
        packet["coverage"] = change
    if change == "tie":
        packet["releases"].append(deepcopy(packet["releases"][0]))
    assert status(q, packet) == "AMBIGUOUS_CANCEL"


def test_one_page_recorded_twice_is_not_two_sources(case):
    q, packet = case
    rows(packet)[1] = deepcopy(rows(packet)[0])
    assert resolve(q, packet)["reason"] == "duplicate observations"


def test_two_unavailable_pages_disclose_nothing(case):
    q, packet = case
    for row in rows(packet):
        row.update(state="unavailable", protocol=None, value=None, sha256=None)
    assert resolve(q, packet)["reason"] == "no comparable disclosure"


def test_index_integrity():
    path = ROOT / "history/opus-standard"
    q, packet = load(path / "question.json"), load(path / "evidence.json")
    packet["index"]["sha256"] = "0" * 64
    assert status(q, packet) == "SOURCE_MISMATCH"


@pytest.mark.parametrize(
    "key,value",
    [
        ("retrieved", "2026-12-28T18:59:59Z"),
        ("retrieved", "2026-12-28T20:00:01Z"),
        ("url", "https://example.org/"),
        ("oldest", "2026-12-11"),
        ("oldest", "2026-12-12"),
    ],
)
def test_index_must_cover_closed_window(case, key, value):
    q, packet = case
    packet["index"][key] = value
    assert status(q, packet) == "SOURCE_MISMATCH"


def test_index_reaching_one_day_past_the_window_is_enough(case):
    q, packet = case
    packet["index"]["oldest"] = "2026-12-10"
    assert status(q, packet) == "NO"


@pytest.mark.parametrize(
    "key,value",
    [
        ("slug", "gpt-6-3-astra/../other"),
        ("model", "GPT-6.3 Sol"),
        ("date", "2026-12-10"),
        ("date", "2026-12-12"),
        ("slug", "gpt-6-2-astra"),
        ("slug", "gpt-6-3-sol"),
        ("slug", "gpt-6-3-astra-preview"),
        ("slug", "gpt-6-3x"),
        ("slug", "gpt-6"),
        ("model", "GPT-6 Astra"),
        ("model", "GPT\u20116.3 Astra"),
    ],
)
def test_release_filter(case, key, value):
    q, packet = case
    packet["releases"][0][key] = value
    assert status(q, packet) == "SOURCE_MISMATCH"


@pytest.mark.parametrize("slug", ["gpt-6-3", "gpt-6-3-astra-sol", "gpt-6-3-sol-astra-luna"])
def test_family_and_joint_launch_cards(case, slug):
    """OpenAI used /gpt-5-6 for three tiers and /gpt-6-2-astra-sol for two."""
    q, packet = case
    release = packet["releases"][0]
    release["slug"] = slug
    for row, template in zip(release["records"], q["source_order"]):
        row["url"] = template.format(slug=slug)
    assert status(q, packet) == "NO"


def test_real_correction_after_launch_day(case):
    """GPT-6 Astra scored 63.4 on launch day. OpenAI corrected the card to 64.7 later."""
    q, packet = case
    history = load(ARCHIVE / "gpt-6-revision.json")
    launch, corrected, _ = history["readings"]
    q.update(starts_on=history["released"], ends_on=history["released"])
    restate(q, packet, "ge", "64.0")
    release = packet["releases"][0]
    release.update(model="GPT-6 Astra", date=history["released"], slug="gpt-6-astra")
    for row, template in zip(release["records"], q["source_order"]):
        row.update(model="GPT-6 Astra", url=template.format(slug="gpt-6-astra"))
        row.update(value=launch["cell"].split()[0], retrieved=launch["captured"])
    assert resolve(q, packet)["reason"] == "outside capture window"
    for row in release["records"]:
        row.update(value=corrected["cell"].split()[0], retrieved=q["capture_from"])
    assert status(q, packet) == "YES"
    assert launch["captured"] < "2026-09-22" < corrected["captured"]


def test_one_failed_lookup_on_launch_day_is_no_fallback(case):
    q, packet = case
    early = {"state": "unavailable", "sha256": None, "protocol": None, "value": None}
    rows(packet)[0].update(early, retrieved="2026-12-11T18:00:00Z")
    assert resolve(q, packet)["reason"] == "outside capture window"


def test_no_early_verdict(case):
    q, packet = case
    packet["as_of"] = "2026-12-28T19:59:59Z"
    assert status(q, packet) == "PENDING"


def test_no_late_reopening(case):
    q, packet = case
    packet["as_of"] = "2027-01-01T00:00:00Z"
    rows(packet)[0]["retrieved"] = "2026-12-28T20:00:01Z"
    assert status(q, packet) == "SOURCE_MISMATCH"


def test_cannot_skip_first_undisclosed_release(case):
    q, packet = case
    q["starts_on"] = "2026-11-17"
    packet["question_sha256"] = digest(q)
    packet["releases"].append(
        {
            "model": "GPT-6.2 Astra",
            "date": "2026-11-17",
            "slug": "gpt-6-2-astra-sol",
            "records": [],
        }
    )
    assert status(q, packet) == "AMBIGUOUS_CANCEL"
    packet["releases"].reverse()
    assert status(q, packet) == "AMBIGUOUS_CANCEL"


@pytest.mark.parametrize(
    "key,version,score,outcome",
    [
        ("emergent", "gpt-6-3-emergent", "55.0", "NO"),
        ("clinical", "gpt-6-3-clinical", "66.5", "YES"),
        ("standard", "opus-standard", "90.0", "YES"),
    ],
)
@pytest.mark.parametrize("captured", ["capture_from", "resolve_at"])
def test_prospective_exact_cutoff(key, version, score, outcome, captured):
    """Synthetic evidence for each live contract, at both ends of the capture window."""
    q = load(ROOT.parent / "questions" / (key + ".json"))
    p = load(ROOT / "history" / version / "evidence.json")
    p.update(as_of=q["resolve_at"], question_sha256=digest(q))
    p["index"].update(retrieved=q[captured])
    p["releases"][0]["date"] = q["ends_on"]
    for row in rows(p):
        row.update(retrieved=q[captured], value=score, locator="synthetic boundary case")
    assert status(q, p) == outcome


@pytest.mark.parametrize(
    "change,outcome",
    [
        ({"value": "40.0"}, "YES"),
        ({"value": "39.9"}, "NO"),
        ({"value": None, "state": "unclear"}, "AMBIGUOUS_CANCEL"),
        ({"value": "40.9", "harness": "persistent-mode"}, "SOURCE_MISMATCH"),
    ],
)
def test_sandbox_bench_question(change, outcome):
    """A new score for GPT-6.3 Astra means a changed test, so the collector records unclear."""
    q = load(ROOT.parent / "questions/cyber.json")
    p = load(ROOT / "history/gpt-6-3-emergent/evidence.json")
    p.update(as_of=q["resolve_at"], question_sha256=digest(q))
    p["index"].update(retrieved=q["capture_from"])
    p["releases"][0]["date"] = q["starts_on"]
    harness = change.pop("harness", q["protocol"]["harness"])
    for row in rows(p):
        row.update(change, retrieved=q["capture_from"], locator="synthetic")
        row["protocol"] = dict(q["protocol"], harness=harness)
    assert status(q, p) == outcome


def test_sandbox_bench_scores_of_old_models_changed():
    """The README opens with these numbers. The tripwire compares a new card with the last."""
    notes = load(ARCHIVE / "method-notes.json")
    cards = [notes[f"sandbox-bench-2026-{day}"]["text"] for day in ("09-03", "11-17", "12-11")]
    for text, scores in zip(cards, (["45.5%"], ["36.4", "18.2"], ["29.5", "22.7", "13.6"])):
        assert all(score in text for score in scores)
    assert "29.5% for GPT-6.3 Astra" in load(ROOT.parent / "questions/cyber.json")["method"]


def test_live_index_shown_without_a_click_is_too_short():
    """On 28 December the Hub showed 8 of 41 cards, 41 days back. A quarter needs 91."""
    hub = load(ARCHIVE / "manifest.json")["hub"]
    q = load(ROOT.parent / "questions/emergent.json")
    p = load(ROOT / "history/gpt-6-3-emergent/evidence.json")
    p.update(as_of=q["resolve_at"], question_sha256=digest(q))
    p["index"].update(retrieved=q["capture_from"], oldest="2027-06-21")
    assert hub["shown_before_click"] < hub["listed"]
    assert status(q, p) == "SOURCE_MISMATCH"


def test_two_different_models_same_day(case):
    q, p = case
    p["releases"].append(
        {"model": "GPT-7 Astra", "date": q["starts_on"], "slug": "gpt-7-astra", "records": []}
    )
    assert resolve(q, p)["reason"] == "first release tied or duplicated"


def test_conflicting_release_dates(case):
    q, p = case
    q["starts_on"] = "2026-12-10"
    p["question_sha256"] = digest(q)
    p["releases"].append(dict(p["releases"][0], date=q["starts_on"]))
    assert status(q, p) == "AMBIGUOUS_CANCEL"


def test_unavailable_cannot_have_protocol(case):
    q, p = case
    rows(p)[0].update(state="unavailable", sha256=None, value=None)
    with pytest.raises(ValueError, match="unavailable"):
        resolve(q, p)


def test_secondary_withdrawal_blocks_primary(case):
    q, p = case
    rows(p)[1].update(state="retracted", value=None)
    assert resolve(q, p) == {"status": "AMBIGUOUS_CANCEL", "reason": "retracted"}


def test_edge_files_change_only_what_they_name(case):
    """Each synthetic packet is the genuine one with a single first record or index edited."""
    _, genuine = case
    for path in sorted((ROOT / "edge").iterdir()):
        packet = load(path)
        assert packet != genuine
        if path.stem == "truncated-index":
            packet["index"] = genuine["index"]
        else:
            assert rows(packet)[0]["locator"] == f"Synthetic test only, {path.stem}"
            rows(packet)[0] = rows(genuine)[0]
        assert packet == genuine
