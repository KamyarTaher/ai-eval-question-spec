"""Two extraction paths. Each takes a different publisher rendering as input."""

import re
from decimal import Decimal
from fractions import Fraction

from eval_qspec.spec import require


def html_score(table, model, metric):
    """Reader A looks up a named row and column. Keep punctuation until the field is selected."""
    col = table["header"].index(model)
    label = {"clinical": "HealthBench Professional", "emergent": "MentalHealthBench (emergent)"}
    [row] = [r for r in table["rows"] if r[0] == label[metric]]
    pattern = (
        r"([0-9]+\.[0-9]+) \([0-9.]+, [0-9,]+\)"
        if metric == "clinical"
        else r"([0-9]+\.[0-9]+)% ± [0-9.]+"
    )
    hit = re.fullmatch(pattern, row[col])
    require(hit, "unexpected HTML cell")
    return hit[1]


def pdf_score(text, model, metric):
    """Reader B uses positioned PDF text. Confirm the rightmost column before reading it."""
    clinical, emergent = text.strip().split("\n\nTable ")
    table = clinical if metric == "clinical" else emergent
    lines = table.splitlines()
    [i] = [i for i, line in enumerate(lines) if line.rstrip().endswith("Astra")]
    require(lines[i - 1].split()[-1] + " Astra" == model, "wrong rightmost PDF model")
    if metric == "emergent":
        [end] = [j for j, line in enumerate(lines) if line.strip() == "(emergent)"]
        require(lines[end - 2].strip() == "MentalHealthBench", "wrong PDF row")
        values = re.findall(r"(\d+\.\d+)%\s+±\s+\d+\.\d+", lines[end - 1])
        require(len(values) == 6, "incomplete PDF row")
        return values[-1]
    require("HealthBench Professional" in lines[0], "wrong PDF benchmark")
    # Adjacent cells wrap onto different lines. Read only the rightmost column above '('.
    start = lines[i].rfind("Astra") - 3
    column = " ".join(line[start:].strip() for line in lines[i + 1 :])
    hit = re.match(r"\s*(\d+\.\d+)\s+\(", column)
    require(hit, "unknown adjusted-score layout")
    return hit[1]


def effort_score(rows):
    """Reader A recomputes the best Standard effort from the model page."""
    header, _, *efforts = rows
    col = header.index("ARC-AGI-3 · Standard")
    require(
        {r[0] for r in efforts} == {"Max", "XHigh", "High", "Medium", "Low"},
        "unexpected efforts",
    )
    scores = [r[col].split("%")[0] for r in efforts]
    return max(scores, key=Decimal)


def board_score(rows, release):
    """Reader B uses only the verified summary row, independently of effort names."""
    header, row = rows
    require(row[header.index("Date")] == release, "wrong ARC release")
    cell = dict(zip(header, row))["ARC-AGI-3 · Standard"]
    require(cell.endswith("%"), "expected a percentage")
    return cell[:-1]


def read_protocol(note, metric, dated):
    """Rebuild the protocol from the publisher's wording. It is never copied from the question."""

    def find(pattern):
        hit = re.search(pattern, note)
        require(hit, f"unclear method, expected: {pattern}")
        return [group.replace(",", "") for group in hit.groups()]

    if metric == "emergent":
        require("task-clipped" not in note, "unclear method, two clipping rules")
        find("scores at maximum reasoning effort")
        find("Each response receives a rubric-based score clipped to 0–100 percent")
        find("average four independent responses within each task, then average task scores")
        tasks, emergent = find(r"([\d,]+) overall, .* and ([\d,]+) emergent tasks")
        edition = f"MentalHealthBench-{tasks}-emergent{emergent}-{dated}"
        rest = ("max-effort-clip-response-mean4-then-tasks", "emergent-mean", "percent")
    elif metric == "clinical":
        find("At maximum reasoning effort")
        find("visible text after rendering, excluding formatting markup")
        rate, step, start = find(
            r"([\d.]+)-point penalty per (\d+) visible characters above ([\d,]+) and a "
            "corresponding bonus below"
        )
        edition = f"HealthBench-Professional-{dated}"
        harness = f"max-effort-rendered-no-markup-{start}-{rate}-per-{step}"
        rest = (harness, "length-adjusted", "points")
    else:
        find("Verified Leaderboard shows results from tests we run on the semi-private dataset")
        find("standard harness gives models the same setup")
        find("Models can carry forward notes between turns")
        find("Long conversations are truncated")
        [games] = find(r"Semi-private eval \| \d+ \| \d+ \| (\d+)")
        edition = f"ARC-AGI-3-verified-semi-private{games}-{dated}"
        rest = ("standard-notes-truncation", "best-across-efforts", "percent")
    return dict(zip(("edition", "harness", "metric", "unit"), (edition, *rest)))


def vote_a(text, q):
    score, target = Decimal(text), Decimal(q["threshold"])
    yes = score < target if q["comparison"] == "lt" else score >= target
    return "YES" if yes else "NO"


def vote_b(text, q):
    difference = Fraction(text) - Fraction(q["threshold"])
    return {"lt": ("YES", "NO"), "ge": ("NO", "YES")}[q["comparison"]][int(difference >= 0)]
