import json
import re

import pytest

from eval_qspec import check_question, digest, load, resolve
from eval_qspec.spec import FAMILIES, STATES, check_packet, number, parse
from examples.replay import ROOT

from .helpers import restate


@pytest.mark.parametrize(
    "name,op,value",
    [
        ("clinical", "ge", "66.5"),
        ("cyber", "ge", "40.0"),
        ("emergent", "lt", "55.0"),
        ("standard", "ge", "90.0"),
    ],
)
def test_live_question(name, op, value):
    q = load(ROOT.parent / f"questions/{name}.json")
    check_question(q)
    assert q["id"] == name + "-2027q2"
    assert q["comparison"] == op and q["threshold"] == value
    assert "from April to June 2027" in q["question"]
    assert (q["starts_on"], q["ends_on"]) == ("2027-04-01", "2027-06-30")
    assert q["capture_from"] == "2027-08-01T00:00:00Z"
    assert q["resolve_at"] == "2027-08-04T00:00:00Z"


def test_schema_matches_python_enums(case):
    q, packet = case
    contract = load(ROOT.parent / "schema/question.schema.json")
    data = load(ROOT.parent / "schema/evidence.schema.json")
    assert set(contract["required"]) == q.keys()
    assert set(data["required"]) == packet.keys()
    assert set(data["$defs"]["record"]["properties"]["state"]["enum"]) == set(STATES)
    for branch in contract["oneOf"]:
        props = branch["properties"]
        family = FAMILIES[props["family"]["const"]]
        assert family["sources"] == props["source_order"]["const"]
        assert family["index"] == props["index"]["const"]
        assert re.search(props["reference"]["pattern"], family["site"] + "faqs")
    assert set(data["properties"]["index"]["required"]) == packet["index"].keys()


def test_schema_and_python_accept_the_same_scores(case):
    pattern = load(ROOT.parent / "schema/question.schema.json")["$defs"]["score"]["pattern"]
    whole = ["0", "00", "7", "07", "55", "99", "100", "101", "-1", "+1", " 5", "5 ", "1e1", ""]
    tails = ["", ".", ".0", ".5", ".000000", ".000001", ".1234567", ".0%", "%", ",5"]
    seen = set()
    for value in (a + b for a in whole for b in tails):
        try:
            accepted = number(value) >= 0
        except ValueError:
            accepted = False
        assert accepted == bool(re.fullmatch(pattern, value)), value
        seen.add(accepted)
    assert seen == {True, False}


@pytest.mark.parametrize(
    "key,value",
    [
        ("schema", "eval-qspec/2"),
        ("id", "a/1"),
        ("family", "any"),
        ("starts_on", "2026-02-29"),
        ("starts_on", "20261211"),
        ("starts_on", "2026-12-12"),
        ("ends_on", "2026-12-28"),
        ("ends_on", "9999-12-31"),
        ("capture_from", "2026-12-12T11:59:59Z"),
        ("capture_from", "2026-12-28T20:00:00Z"),
        ("resolve_at", "2026-12-29"),
        ("resolve_at", "2026-12-29T00:00:00+01:00"),
        ("resolve_at", "2026-12-28 20:00:00Z"),
        ("resolve_at", "2026-12-28T20:00:00.5Z"),
        ("resolve_at", "2026-12-28T20:00Z"),
        ("comparison", "gt"),
        ("source_order", []),
        ("index", "https://example.org"),
        ("reference", "https://arcprize.org.bad/faq"),
        ("reference", "https://arcprize.org/faqs"),
        ("threshold", "56.0"),
        ("threshold", "55"),
        ("threshold", "55.00"),
        ("comparison", "ge"),
        ("question", "Did the score fall below 55.05?"),
        ("question", "Did the score fall under 55.0?"),
        ("method", None),
        ("decision", ""),
        ("cancel_if", " "),
        ("protocol", {}),
        ("protocol", ["edition", "harness", "metric", "unit"]),
        ("protocol", {"edition": "a", "harness": "b", "metric": "c", "unit": "fraction"}),
        ("protocol", {"edition": "", "harness": "b", "metric": "c", "unit": "percent"}),
        ("question", False),
        ("unknown", "field"),
    ],
)
def test_reject_invalid_question(case, key, value):
    q, _ = case
    q[key] = value
    with pytest.raises(ValueError):
        check_question(q)


def test_capture_waits_until_the_last_day_is_over_everywhere(case):
    """11 December ends at 12:00 UTC on the 12th at UTC-12. It ends at 08:00 in California."""
    q, _ = case
    q["capture_from"] = "2026-12-12T12:00:00Z"
    check_question(q)


@pytest.mark.parametrize(
    "value",
    [
        "",
        True,
        99,
        19.1,
        "-1",
        "01",
        "1e1",
        "NaN",
        "Infinity",
        "55%",
        "55 ",
        "100.000001",
        "99.1234567",
        "101",
        "５５",
    ],
)
def test_no_permissive_number_conversion(case, value):
    q, packet = case
    packet["releases"][0]["records"][0]["value"] = value
    with pytest.raises(ValueError):
        resolve(q, packet)
    q["threshold"] = value
    with pytest.raises(ValueError, match="invalid score|expected nonempty text"):
        check_question(q)


@pytest.mark.parametrize(
    "text",
    [
        '{"value":"22","value":"44"}',
        '{"x":{"a":1,"a":2}}',
        "[NaN]",
        "[Infinity]",
        "[-Infinity]",
    ],
)
def test_strict_json(text):
    with pytest.raises(ValueError):
        parse(text)


@pytest.mark.parametrize(
    "key,value",
    [
        ("state", "estimated"),
        ("retrieved", "2026-12-28T25:00:00Z"),
        ("sha256", "123"),
        ("locator", ""),
        ("extra", 0),
        ("state", "withheld"),
        ("state", "unavailable"),
        ("protocol", {"only": "edition"}),
    ],
)
def test_bad_evidence_is_input_error(case, key, value):
    q, packet = case
    packet["releases"][0]["records"][0][key] = value
    with pytest.raises(ValueError):
        resolve(q, packet)


@pytest.mark.parametrize(
    "path,value",
    [
        (("question_sha256",), "123"),
        (("as_of",), "28 December 2026"),
        (("coverage",), "mostly"),
        (("releases",), {}),
        (("note",), "unknown field"),
        (("index",), ["url", "retrieved", "sha256", "oldest"]),
        (("index", "url"), ""),
        (("index", "retrieved"), "2026-12-28"),
        (("index", "sha256"), None),
        (("index", "oldest"), "February 2025"),
        (("index", "note"), "unknown field"),
        (("releases", 0, "model"), ""),
        (("releases", 0, "slug"), None),
        (("releases", 0, "date"), "11 December 2026"),
        (("releases", 0, "records"), None),
        (("releases", 0, "note"), "unknown field"),
        (("releases", 0, "records", 0, "value"), "58.0%"),
        (("releases", 0, "records", 0, "protocol", "unit"), ""),
    ],
)
def test_every_packet_field_is_checked(case, path, value):
    _, packet = case
    check_packet(packet)
    target = packet
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValueError):
        check_packet(packet)


def test_unknown_state_cannot_hide_a_source(case):
    q, packet = case
    packet["releases"][0]["records"][0].update(state="estimated", value=None)
    with pytest.raises(ValueError, match="unknown disclosure state"):
        resolve(q, packet)


def test_unavailable_page_cannot_carry_a_hash(case):
    q, packet = case
    packet["releases"][0]["records"][0].update(state="unavailable", protocol=None, value=None)
    with pytest.raises(ValueError, match="unavailable page"):
        resolve(q, packet)


def test_resolver_refuses_an_invalid_question(case):
    """Without this check an unknown comparison would silently settle as strictly below."""
    q, packet = case
    q["comparison"] = "gt"
    packet["question_sha256"] = digest(q)
    with pytest.raises(ValueError, match="unknown comparison"):
        resolve(q, packet)


def test_canonical_digest(case):
    q, _ = case
    assert digest(q) == digest(parse(json.dumps(dict(reversed(list(q.items()))), indent=2)))
    assert digest(q) != digest(dict(q, threshold="55.01"))


def test_restated_question_is_valid(case):
    q, packet = case
    restate(q, packet, "ge", "58.0")
    assert resolve(q, packet)["status"] == "YES"
