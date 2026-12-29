import json
import subprocess
import sys

import pytest

from eval_qspec import digest, load
from eval_qspec.audit import append, verify
from eval_qspec.spec import canonical
from examples.replay import ROOT

HEAD = "3b7ce6d7902c1242e07f6259a283cdadcf6982f46e6901efa642582a105d1c95"


def test_checked_in_correction():
    assert verify(ROOT / "corrections.jsonl", HEAD)["result"]["status"] == "NO"


def test_documented_heads_are_current():
    guide = (ROOT.parent / "RESOLUTION.md").read_text(encoding="utf-8")
    lines = (ROOT / "corrections.jsonl").read_text(encoding="utf-8").splitlines()
    assert all(json.loads(line)["id"] in guide for line in lines)
    assert HEAD in (ROOT / "README.md").read_text(encoding="utf-8")


def test_correction_preserves_first_entry(case, tmp_path):
    q, packet = case
    path = tmp_path / "audit.jsonl"
    first = append(path, q, load(ROOT / "edge/disagreement.json"), "bad transcription")
    assert first["result"]["status"] == "AMBIGUOUS_CANCEL"
    saved = path.read_bytes()
    second = append(path, q, packet, "rechecked cell", first["id"])
    assert path.read_bytes().startswith(saved)
    assert verify(path, second["id"])["result"]["status"] == "NO"
    assert second["previous"] == first["id"]
    assert second["kind"] == "correction"
    with pytest.raises(ValueError, match="unexpected journal head"):
        append(path, q, packet, "stale writer", first["id"])


@pytest.mark.parametrize(
    "damage",
    [
        "cut",
        "partial",
        "delete-first",
        "reorder",
        "result",
        "reason",
        "empty",
        "extra",
        "missing",
        "hash-again",
    ],
)
def test_tampering(tmp_path, damage):
    path = tmp_path / "bad.jsonl"
    lines = (ROOT / "corrections.jsonl").read_text().splitlines(keepends=True)
    if damage == "cut":
        lines.pop()
    if damage == "partial":
        lines[-1] = lines[-1].rstrip()
    if damage == "delete-first":
        lines.pop(0)
    if damage == "reorder":
        lines.reverse()
    if damage == "empty":
        lines.clear()
    if damage in ("result", "reason", "extra", "missing", "hash-again"):
        item = json.loads(lines[1])
        if damage in ("result", "hash-again"):
            item["result"]["status"] = "YES"
        if damage == "reason":
            item["reason"] = "rewritten reason"
        if damage == "extra":
            item["hidden"] = "surprise"
        if damage == "missing":
            item.pop("packet")
        if damage == "hash-again":
            item.pop("id")
            item["id"] = digest(item)
        lines[1] = canonical(item) + "\n"
    path.write_text("".join(lines))
    with pytest.raises(ValueError):
        verify(path, HEAD if damage == "cut" else None)


def test_log_is_create_only(case, tmp_path):
    q, packet = case
    path = tmp_path / "audit.jsonl"
    append(path, q, packet, "initial")
    with pytest.raises(FileExistsError):
        append(path, q, packet, "replace")
    assert verify(path)["reason"] == "initial"


@pytest.mark.parametrize(
    "change,message",
    [
        ("question", "goalposts"),
        ("same", "beyond the run date"),
        ("reason", "nonempty"),
        ("backdated", "backdated"),
    ],
)
def test_correction_limits(case, tmp_path, change, message):
    q, packet = case
    path = tmp_path / "audit.jsonl"
    initial = append(path, q, dict(packet, as_of="2026-12-30T00:00:00Z"), "initial")
    if change == "question":
        q["decision"] += " Reworded after the first ruling."
        packet.update(question_sha256=digest(q), as_of=initial["packet"]["as_of"])
    if change == "same":
        packet = initial["packet"]
    with pytest.raises(ValueError, match=message):
        append(path, q, packet, "" if change == "reason" else "attempt", initial["id"])
    assert verify(path)["id"] == initial["id"]


def test_pending_cannot_be_logged(case, tmp_path):
    q, packet = case
    packet["as_of"] = "2026-12-28T18:00:00Z"
    with pytest.raises(ValueError, match="early"):
        append(tmp_path / "early", q, packet, "not yet")
    assert not (tmp_path / "early").exists()


def cli(*args, success=True):
    result = subprocess.run(
        [sys.executable, "-W", "error", "-m", "eval_qspec", *args],
        cwd=ROOT.parent,
        text=True,
        capture_output=True,
        check=False,
    )
    if success:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode == 2
    assert not result.stdout and "Traceback" not in result.stderr
    return result.stderr


def test_cli_roundtrip(tmp_path):
    folder = ROOT / "history/gpt-6-3-emergent"
    path = tmp_path / "record"
    q = folder / "question.json"
    assert cli("validate", q)["replay-gpt-6-3-emergent"] == digest(load(q))
    first = cli(
        "resolve", q, ROOT / "edge/disagreement.json", "--log", path, "--reason", "initial"
    )
    second = cli(
        "resolve",
        q,
        folder / "evidence.json",
        "--log",
        path,
        "--corrects",
        first["head"],
        "--reason",
        "fixed",
    )
    assert cli("verify", path, "--head", second["head"]) == second
    assert cli("resolve", q, folder / "evidence.json") == second["result"]


def test_cli_schema_error():
    q = ROOT / "history/gpt-6-3-emergent/question.json"
    assert "expected fields" in cli("resolve", q, q, success=False)
    assert "duplicate question" in cli("validate", q, q, success=False)


def test_cli_validate_reads_the_whole_question(tmp_path):
    q = load(ROOT.parent / "questions/emergent.json")
    path = tmp_path / "drifted.json"
    path.write_text(json.dumps(dict(q, threshold="54.0")), encoding="utf-8")
    assert "predicate disagree" in cli("validate", path, success=False)


@pytest.mark.parametrize(
    "extra,message",
    [
        (["--log", "journal.jsonl"], "requires --reason"),
        (["--reason", "why"], "supply --log"),
        (["--corrects", "0" * 64], "supply --log"),
    ],
)
def test_cli_never_drops_a_journal_option(tmp_path, extra, message):
    folder = ROOT / "history/gpt-6-3-emergent"
    extra = [str(tmp_path / x) if x.endswith(".jsonl") else x for x in extra]
    files = (folder / "question.json", folder / "evidence.json")
    assert message in cli("resolve", *files, *extra, success=False)
    assert not list(tmp_path.iterdir())


def test_cli_rejects_deep_nesting_without_a_traceback(tmp_path):
    path = tmp_path / "deep.json"
    path.write_text("[" * 200_000, encoding="utf-8")
    # Python 3.14 reports a stack overflow, earlier versions a recursion limit.
    assert "while decoding a JSON array" in cli("validate", path, success=False)


def test_run_date_alone_is_no_correction(case, tmp_path):
    q, p = case
    path = tmp_path / "audit.jsonl"
    first = append(path, q, p, "initial")
    with pytest.raises(ValueError, match="beyond the run date"):
        append(path, q, dict(p, as_of="2026-12-31T00:00:00Z"), "rerun", first["id"])
