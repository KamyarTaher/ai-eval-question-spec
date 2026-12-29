"""Change one decision at a time in memory. Each change must produce a wrong outcome here."""

import sys
from copy import deepcopy
from types import ModuleType
from unittest import mock

from eval_qspec import digest, load, resolve
from examples.replay import ROOT

from .helpers import restate

MUTATIONS = {
    "resolver": {
        "include lower boundary": ("score < threshold", "score <= threshold"),
        "exclude upper boundary": ("score >= threshold", "score > threshold"),
        "use latest release": ("first_date = min(", "first_date = max("),
        "accept a tie for first": ("len(first) != 1", "False"),
        "accept a changed protocol": ('r["protocol"] != q["protocol"]', "False"),
        "accept conflicting scores": (
            'len({number(r["value"]) for r in reported}) != 1',
            "False",
        ),
        "silently skip a retraction": ('"retracted", "retired"', '"retired"'),
        "silently skip a withheld score": ('"withheld", "unclear"', '"unclear"'),
        "silently skip a missing source": ("len(rows) != len(urls)", "False"),
        "count one page as two sources": (
            'len({r["url"] for r in rows}) != len(rows)',
            "False",
        ),
        "ignore source priority": ("winner = reported[0]", "winner = reported[-1]"),
        "accept a page about another model": ('row["model"] != release["model"]', "False"),
        "accept launch-day captures": ('q["capture_from"] <= capture', "capture"),
        "accept late captures": (' <= q["resolve_at"]\n', "\n"),
        "accept a truncated index": ('index["oldest"] >= q["starts_on"]', "False"),
        "accept incomplete coverage": ('packet["coverage"] != "complete"', "False"),
        "settle early": ('packet["as_of"] < q["resolve_at"]', "False"),
        "ignore frozen question": ('packet["question_sha256"] != digest(q)', "False"),
        "settle an invalid question": ("    check_question(q)\n", ""),
    },
    "spec": {
        "end the last day at midnight UTC": ("timedelta(hours=36)", "timedelta(hours=24)"),
        "let wording and predicate drift": ('re.search(stated, q["question"])', "True"),
        "cite another publisher's method": ('re.escape(family["site"])', '".*"'),
        "reject a family launch card": (
            "(?:-(?:sol|terra|luna))*)?",
            "(?:-(?:sol|terra|luna))*)",
        ),
        "accept a card without Astra": (")*-astra(", ")*(?:-astra)?("),
        "skip a source in an unknown state": ('row["state"] in STATES', "True"),
    },
}


def variant(q, p, **release):
    """Rename the single release consistently in every place that carries its name."""
    p = deepcopy(p)
    p["releases"][0].update(release)
    for row, template in zip(p["releases"][0]["records"], q["source_order"]):
        row.update(url=template.format(slug=p["releases"][0]["slug"]))
    return p


def probes():
    folder = ROOT / "history/gpt-6-3-emergent"
    q, p = load(folder / "question.json"), load(folder / "evidence.json")
    yield q, p, "NO"
    for key, expected in [
        ("version-bump", "SOURCE_MISMATCH"),
        ("launch-day-capture", "SOURCE_MISMATCH"),
        ("truncated-index", "SOURCE_MISMATCH"),
        ("retraction", "AMBIGUOUS_CANCEL"),
        ("withheld", "AMBIGUOUS_CANCEL"),
        ("disagreement", "AMBIGUOUS_CANCEL"),
    ]:
        yield q, load(ROOT / f"edge/{key}.json"), expected
    for op, expected in [("lt", "NO"), ("ge", "YES")]:
        equal, evidence = deepcopy(q), deepcopy(p)
        restate(equal, evidence, op, "58.0")
        yield equal, evidence, expected
    yield q, dict(p, as_of="2026-12-28T19:59:59Z"), "PENDING"
    yield q, dict(p, coverage="incomplete"), "AMBIGUOUS_CANCEL"
    yield dict(q, decision="Reworded."), p, "SOURCE_MISMATCH"
    late = deepcopy(p)
    late["releases"][0]["records"][1]["retrieved"] = "2026-12-28T20:00:01Z"
    yield q, late, "SOURCE_MISMATCH"
    other = deepcopy(p)
    other["releases"][0]["records"][1]["model"] = "GPT-6.2 Astra"
    yield q, other, "SOURCE_MISMATCH"
    alone = deepcopy(p)
    alone["releases"][0]["records"].pop()
    yield q, alone, "AMBIGUOUS_CANCEL"
    repeated = deepcopy(p)
    repeated["releases"][0]["records"] = [deepcopy(alone["releases"][0]["records"][0])] * 2
    yield q, repeated, "AMBIGUOUS_CANCEL"
    vague = deepcopy(p)
    vague["releases"][0]["records"][0].update(state="estimated", value=None)
    yield q, vague, "INPUT_ERROR"
    twin = dict(p["releases"][0], model="GPT-7 Astra", slug="gpt-7-astra")
    yield q, dict(p, releases=[*p["releases"], twin]), "AMBIGUOUS_CANCEL"
    yield q, variant(q, p, slug="gpt-6-3"), "NO"
    yield q, variant(q, p, slug="gpt-6-3-sol"), "SOURCE_MISMATCH"
    both = dict(q, starts_on="2026-11-17")
    earlier = {
        "model": "GPT-6.2 Astra",
        "date": both["starts_on"],
        "slug": "gpt-6-2-astra-sol",
        "records": [],
    }
    releases = [earlier, *p["releases"]]
    yield both, dict(p, releases=releases, question_sha256=digest(both)), "AMBIGUOUS_CANCEL"
    for change in [
        {"comparison": "gt"},
        {"threshold": "60"},
        {"capture_from": "2026-12-12T11:59:59Z"},
        {"reference": "https://arcprize.org/faqs"},
    ]:
        edited = dict(q, **change)
        yield edited, dict(p, question_sha256=digest(edited)), "INPUT_ERROR"


def outcome(resolver, q, packet):
    try:
        return resolver(q, packet)
    except ValueError:
        return {"status": "INPUT_ERROR"}


def mutant(changed, source):
    """Load a throwaway copy of the package with one module replaced. Nothing is written."""
    modules = {name: ModuleType(name) for name in ("mutant", "mutant.spec", "mutant.resolver")}
    with mock.patch.dict(sys.modules, modules):
        for part in ("spec", "resolver"):
            text = source if part == changed else read(part)
            scope = modules[f"mutant.{part}"].__dict__
            scope["__package__"] = "mutant"
            # Local package source with fixed substitutions. No evidence is executable.
            exec(compile(text, f"<{part}>", "exec"), scope)  # noqa: S102
    return modules["mutant.resolver"].resolve


def read(part):
    return (ROOT.parent / f"eval_qspec/{part}.py").read_text(encoding="utf-8")


def run():
    baseline = []
    for q, packet, expected in probes():
        result = outcome(resolve, q, packet)
        if result["status"] != expected or outcome(mutant(None, ""), q, packet) != result:
            raise RuntimeError(f"unmodified control failed, expected {expected}: {result}")
        baseline.append((q, packet, result))
    total = 0
    for part, changes in MUTATIONS.items():
        for name, (original, change) in changes.items():
            if read(part).count(original) != 1:
                raise RuntimeError(f"stale mutation: {name}")
            changed = mutant(part, read(part).replace(original, change))
            if all(outcome(changed, q, p) == result for q, p, result in baseline):
                raise RuntimeError(f"survived: {name}")
            print(f"detected: {name}")
            total += 1
    print(f"Detected {total}/{total} mutations")


if __name__ == "__main__":
    run()
