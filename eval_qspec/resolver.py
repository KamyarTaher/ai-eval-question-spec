"""Pure resolution over a dated, curator-supplied snapshot. No network or system clock."""

import re

from .spec import FAMILIES, check_packet, check_question, digest, number


def _identity(q, release):
    family = FAMILIES[q["family"]]
    match = re.fullmatch(family["model"], release["model"])
    if not match or not q["starts_on"] <= release["date"] <= q["ends_on"]:
        return False
    slug = family["slug"].replace("VERSION", match[1].replace(".", "-"))
    return re.fullmatch(slug, release["slug"]) is not None


def _in_time(q, capture):
    """Late enough to include corrections made after launch, early enough to count."""
    return q["capture_from"] <= capture["retrieved"] <= q["resolve_at"]


def _decision(status, reason, **details):
    return {"status": status, "reason": reason, **details}


def _cancel(reason):
    return _decision("AMBIGUOUS_CANCEL", reason)


def _mismatch(reason):
    return _decision("SOURCE_MISMATCH", reason)


def resolve(q, packet):
    """Check the complete window first. A later score can never rescue a missing first one."""
    check_question(q)
    check_packet(packet)
    if packet["question_sha256"] != digest(q):
        return _mismatch("question changed")
    if packet["as_of"] < q["resolve_at"]:
        return _decision("PENDING", "before settlement")
    index = packet["index"]
    if index["url"] != q["index"] or not _in_time(q, index):
        return _mismatch("index page or capture time")
    if packet["coverage"] != "complete":
        return _cancel(packet["coverage"])
    if index["oldest"] >= q["starts_on"]:
        return _mismatch("index capture stops inside the release window")
    releases = packet["releases"]
    if not releases:
        return _cancel("no release")
    if any(not _identity(q, r) for r in releases):
        return _mismatch("family, slug or release date")
    if len({r["model"] for r in releases}) != len(releases):
        return _cancel("duplicate model or conflicting release dates")
    first_date = min(r["date"] for r in releases)
    first = [r for r in releases if r["date"] == first_date]
    if len(first) != 1:
        return _cancel("first release tied or duplicated")
    release = first[0]
    urls = [s.format(slug=release["slug"]) for s in q["source_order"]]
    rows = release["records"]
    if any(row["url"] not in urls or row["model"] != release["model"] for row in rows):
        return _mismatch("source or model")
    if any(not _in_time(q, row) for row in rows):
        return _mismatch("outside capture window")
    if len({r["url"] for r in rows}) != len(rows):
        return _cancel("duplicate observations")
    if len(rows) != len(urls):
        return _cancel("unaccounted source")
    for row in rows:
        if row["url"] == index["url"] and any(
            row[k] != index[k] for k in ("retrieved", "sha256")
        ):
            return _mismatch("inconsistent index capture")
    ranked = sorted(rows, key=lambda row: urls.index(row["url"]))
    for state in ("retracted", "retired", "withheld", "unclear"):
        if any(row["state"] == state for row in ranked):
            return _cancel(state)
    reported = [r for r in ranked if r["state"] == "reported"]
    if not reported or any(r["value"] is None or r["protocol"] is None for r in reported):
        return _cancel("no comparable disclosure")
    if any(r["protocol"] != q["protocol"] for r in reported):
        return _mismatch("edition, harness, metric or unit")
    if len({number(r["value"]) for r in reported}) != 1:
        return _cancel("sources disagree")
    winner = reported[0]
    score, threshold = number(winner["value"]), number(q["threshold"])
    yes = score >= threshold if q["comparison"] == "ge" else score < threshold
    return _decision(
        "YES" if yes else "NO",
        "published point estimate",
        model=release["model"],
        date=first_date,
        value=winner["value"],
        unit=q["protocol"]["unit"],
        source=winner["url"],
        locator=winner["locator"],
        sha256=winner["sha256"],
    )
