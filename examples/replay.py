"""Re-read published fields, compare independent votes, then check the actual resolver."""

import hashlib
from pathlib import Path

from eval_qspec import digest, load, resolve
from eval_qspec.spec import require

from .readers import (
    board_score,
    effort_score,
    html_score,
    pdf_score,
    read_protocol,
    vote_a,
    vote_b,
)

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "archive"
CASES = {
    "gpt-6-2-emergent": ("gpt-6-2", "emergent", "51.0", "YES"),
    "gpt-6-3-emergent": ("gpt-6-3", "emergent", "58.0", "NO"),
    "gpt-6-3-clinical": ("gpt-6-3", "clinical", "65.3", "NO"),
    "opus-standard": ("opus", "standard", "86.6", "NO"),
}


def archive():
    manifest = load(ARCHIVE / "manifest.json")
    files = {p.name for p in ARCHIVE.iterdir() if p.is_file() and p.name != "manifest.json"}
    require(files == manifest["files"].keys(), "missing or unlisted extracts")
    for name, sha in manifest["files"].items():
        require(
            hashlib.sha256((ARCHIVE / name).read_bytes()).hexdigest() == sha,
            f"changed extract {name}",
        )
    return manifest


def read_pair(manifest, key, metric):
    meta = manifest[key]
    if metric == "standard":
        a = effort_score(load(ARCHIVE / "opus-detail.json"))
        b = board_score(load(ARCHIVE / "opus-leaderboard.json"), meta["release"])
        return a, b, "Verified ARC-AGI-3 Standard"
    table = load(ARCHIVE / f"{key}-html.json")[metric]
    a = html_score(table, meta["model"], metric)
    b = pdf_score(
        (ARCHIVE / f"{key}-pdf.txt").read_text(encoding="utf-8"), meta["model"], metric
    )
    return a, b, f"Table {table['number']}, {metric}"


def packet(q, manifest, key, metric):
    """Assemble evidence from the archive. The question supplies only its hash and cutoff."""
    meta = manifest[key]
    a, b, locator = read_pair(manifest, key, metric)
    if metric == "standard":
        sources = ["detail", "leaderboard"]
        index = dict(meta["leaderboard"], oldest=meta["oldest"])
        dated = manifest["faq"]["retrieved"][:10]
    else:
        sources = ["html", "pdf"]
        index = {k: manifest["hub"][k] for k in ("url", "retrieved", "sha256", "oldest")}
        dated = meta["release"]
    note = load(ARCHIVE / "method-notes.json")[f"{key}-{metric}"]["text"]
    rows = [
        dict(
            meta[s],
            model=meta["model"],
            locator=locator,
            state="reported",
            protocol=read_protocol(note, metric, dated),
            value=score,
        )
        for s, score in zip(sources, (a, b))
    ]
    release = {
        "model": meta["model"],
        "date": meta["release"],
        "slug": rows[0]["url"].rsplit("/", 1)[1],
        "records": rows,
    }
    return {
        "question_sha256": digest(q),
        "as_of": q["resolve_at"],
        "index": index,
        "coverage": "complete",
        "releases": [release],
    }


def replay():
    manifest = archive()
    for name, (key, metric, expected_value, expected_status) in CASES.items():
        path = ROOT / "history" / name
        q = load(path / "question.json")
        actual = packet(q, manifest, key, metric)
        require(
            actual == load(path / "evidence.json"), f"archive and evidence differ in {name}"
        )
        a, b = [r["value"] for r in actual["releases"][0]["records"]]
        va, vb = vote_a(a, q), vote_b(b, q)
        outcome = resolve(q, actual)
        require(
            a == b == expected_value == outcome.get("value"), f"score disagreement in {name}"
        )
        require(
            va == vb == expected_status == outcome["status"], f"vote disagreement in {name}"
        )
        print(f"{name:20} A {a} {va:3}   B {b} {vb:3}   resolver {outcome['status']}")


if __name__ == "__main__":
    replay()
