"""Closed version-1 input schema. Scores are decimal strings on a 0 to 100 scale."""

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HUB = "https://deploymentsafety.openai.com/"
ARC = "https://arcprize.org/"
BOARD = ARC + "leaderboard"
FAMILIES = {
    "astra": {
        "site": HUB,
        "index": HUB,
        "model": r"GPT-([1-9][0-9]*(?:\.[0-9]+)?) Astra",
        # A joint card names its tiers. A card for the whole family, like /gpt-5-6, names none.
        "slug": "gpt-VERSION(?:(?:-(?:sol|terra|luna))*-astra(?:-(?:sol|terra|luna))*)?",
        "sources": [HUB + "{slug}", HUB + "{slug}/{slug}.pdf"],
    },
    "opus": {
        "site": ARC,
        "index": BOARD,
        "model": r"Claude Opus ([1-9][0-9]*(?:\.[0-9]+)?)",
        "slug": "anthropic-claude-opus-VERSION",
        "sources": [ARC + "results/{slug}", BOARD],
    },
}
STATES = ("reported", "unavailable", "withheld", "retired", "retracted", "unclear")
NUMBER = r"(?:0|[1-9][0-9]?|100)(?:\.[0-9]{1,6})?"
WORDING = {"lt": "below", "ge": "reach"}
# A calendar day ends last at UTC-12, which is noon UTC on the next day.
DAY_OVER = timedelta(hours=36)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def _object(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate JSON key")
    return dict(pairs)


def _invalid(token):
    raise ValueError(f"invalid JSON constant {token}")


def parse(text):
    return json.loads(text, object_pairs_hook=_object, parse_constant=_invalid)


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), f"expected fields {keys}")


def word(value):
    require(
        isinstance(value, str) and value.strip() == value and value, "expected nonempty text"
    )
    return value


def day(value):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", word(value)), "expected YYYY-MM-DD")
    return date.fromisoformat(value)


def stamp(value):
    require(
        re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", word(value)),
        "expected UTC timestamp to the second",
    )
    return datetime.fromisoformat(value[:-1] + "+00:00")


def number(value):
    require(re.fullmatch(NUMBER, word(value)) and Decimal(value) <= 100, "invalid score")
    return Decimal(value)


def hash_value(value):
    require(re.fullmatch("[a-f0-9]{64}", word(value)), "invalid SHA-256")


def protocol(p):
    fields(p, "edition harness metric unit")
    for value in p.values():
        word(value)


def check_question(q):
    fields(
        q,
        "schema id question decision family starts_on ends_on capture_from resolve_at "
        "reference method protocol comparison threshold index source_order cancel_if",
    )
    require(q["schema"] == "eval-qspec/1", "unknown question schema")
    require(re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", word(q["id"])), "invalid id")
    for key in ("question", "decision", "method", "cancel_if"):
        word(q[key])
    require(day(q["starts_on"]) <= day(q["ends_on"]), "invalid release window")
    last_day = datetime.combine(day(q["ends_on"]), time(), timezone.utc)
    require(
        stamp(q["capture_from"]) - last_day >= DAY_OVER,
        "capture starts before the last release day is over everywhere",
    )
    require(stamp(q["capture_from"]) < stamp(q["resolve_at"]), "invalid capture window")
    require(word(q["family"]) in FAMILIES, "unknown model family")
    family = FAMILIES[q["family"]]
    require(
        q["index"] == family["index"] and q["source_order"] == family["sources"],
        "unknown or unordered sources",
    )
    require(
        re.fullmatch(re.escape(family["site"]) + "[a-z0-9/-]+", word(q["reference"])),
        "invalid reference",
    )
    protocol(q["protocol"])
    require(q["protocol"]["unit"] in ("percent", "points"), "unknown unit")
    require(word(q["comparison"]) in WORDING, "unknown comparison")
    number(q["threshold"])
    stated = rf"\b{WORDING[q['comparison']]} {re.escape(q['threshold'])}(?!\.?[0-9])"
    require(re.search(stated, q["question"]), "question text and predicate disagree")


def check_record(row):
    fields(row, "model url locator retrieved sha256 state protocol value")
    for key in ("model", "url", "locator"):
        word(row[key])
    stamp(row["retrieved"])
    require(row["state"] in STATES, "unknown disclosure state")
    if row["state"] == "unavailable":
        require(
            row["sha256"] is None and row["protocol"] is None,
            "unavailable page cannot have a hash or protocol",
        )
    else:
        hash_value(row["sha256"])
    if row["protocol"] is not None:
        protocol(row["protocol"])
    if row["value"] is not None:
        require(row["state"] == "reported", "only reported rows can carry values")
        number(row["value"])


def check_packet(p):
    fields(p, "question_sha256 as_of index coverage releases")
    hash_value(p["question_sha256"])
    stamp(p["as_of"])
    fields(p["index"], "url retrieved sha256 oldest")
    word(p["index"]["url"])
    stamp(p["index"]["retrieved"])
    hash_value(p["index"]["sha256"])
    day(p["index"]["oldest"])
    require(p["coverage"] in ("complete", "incomplete", "retired"), "invalid coverage")
    require(isinstance(p["releases"], list), "expected release list")
    for release in p["releases"]:
        fields(release, "model date slug records")
        word(release["model"])
        word(release["slug"])
        day(release["date"])
        require(isinstance(release["records"], list), "expected record list")
        for row in release["records"]:
            check_record(row)
