"""One append-only JSONL journal per frozen question. Use a single writer."""

from pathlib import Path

from .resolver import resolve
from .spec import canonical, digest, fields, parse, require, word


def _entry(q, packet, reason, previous):
    word(reason)
    result = resolve(q, packet)
    require(result["status"] != "PENDING", "cannot log an early verdict")
    if previous is not None:
        require(q == previous["question"], "corrections cannot move the goalposts")
        require(packet["as_of"] >= previous["packet"]["as_of"], "backdated correction")
        changed = any(
            packet[k] != previous["packet"][k] for k in ("index", "coverage", "releases")
        )
        require(changed, "correction must change evidence beyond the run date")
    body = {
        "kind": "correction" if previous else "resolution",
        "previous": previous["id"] if previous else None,
        "question": q,
        "packet": packet,
        "result": result,
        "reason": reason,
    }
    return dict(body, id=digest(body))


def verify(path, expected_head=None):
    """Recompute both the decision and the chain. Optional external head detects truncation."""
    head = None
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            require(line.endswith("\n"), "partial journal entry")
            item = parse(line)
            fields(item, "kind previous question packet result reason id")
            expected = _entry(item["question"], item["packet"], item["reason"], head)
            require(canonical(item) == canonical(expected), "journal changed")
            head = item
    require(head is not None, "empty journal")
    if expected_head is not None:
        require(head["id"] == expected_head, "unexpected journal head")
    return head


def append(path, q, packet, reason, corrects=None):
    """Create once. Each correction must cite the exact current head."""
    path = Path(path)
    old = verify(path, corrects) if corrects is not None else None
    item = _entry(q, packet, reason, old)
    with path.open("a" if old else "x", encoding="utf-8", newline="\n") as stream:
        stream.write(canonical(item) + "\n")
    return item
