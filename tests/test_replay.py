import pytest

from eval_qspec import load, resolve
from examples import replay
from examples.readers import (
    board_score,
    effort_score,
    html_score,
    pdf_score,
    read_protocol,
    vote_a,
    vote_b,
)
from examples.replay import ARCHIVE, CASES, ROOT

LAST = ("GPT-6.3 Astra", "clinical")


@pytest.mark.parametrize("name", list(CASES))
def test_independent_readings(name):
    key, metric, value, verdict = CASES[name]
    q = load(ROOT / "history" / name / "question.json")
    manifest = replay.archive()
    a, b, _ = replay.read_pair(manifest, key, metric)
    assert a == b == value
    assert vote_a(a, q) == vote_b(b, q) == verdict
    actual = replay.packet(q, manifest, key, metric)
    assert actual == load(ROOT / "history" / name / "evidence.json")
    assert resolve(q, actual)["status"] == verdict
    future = load(ROOT.parent / "questions" / (metric + ".json"))
    assert (future["comparison"], future["threshold"]) == (q["comparison"], q["threshold"])


def test_full_replay(capsys):
    replay.replay()
    assert capsys.readouterr().out.count("resolver ") == len(CASES)


def test_archive_integrity(tmp_path, monkeypatch):
    for p in ARCHIVE.iterdir():
        (tmp_path / p.name).write_bytes(p.read_bytes())
    monkeypatch.setattr(replay, "ARCHIVE", tmp_path)
    (tmp_path / "gpt-6-2-pdf.txt").write_text("changed")
    with pytest.raises(ValueError, match="changed extract"):
        replay.archive()


def test_wrong_column_fails():
    text = (ARCHIVE / "gpt-6-2-pdf.txt").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="wrong rightmost"):
        pdf_score(text, "GPT-6.3 Astra", "emergent")


@pytest.mark.parametrize("op,verdicts", [("lt", "YES NO NO"), ("ge", "NO YES YES")])
def test_both_votes_agree_around_the_boundary(op, verdicts):
    q = {"comparison": op, "threshold": "55.0"}
    for vote in (vote_a, vote_b):
        assert " ".join(vote(v, q) for v in ("54.999999", "55", "55.000001")) == verdicts


def test_readers_refuse_a_changed_layout():
    html = load(ARCHIVE / "gpt-6-3-html.json")
    pdf = (ARCHIVE / "gpt-6-3-pdf.txt").read_text(encoding="utf-8")
    detail = load(ARCHIVE / "opus-detail.json")
    board = load(ARCHIVE / "opus-leaderboard.json")
    html["emergent"]["rows"][-1][-1] = "0.58"
    unlabelled = [board[0], ["" if c == "86.6%" else c for c in board[1]]]
    for reader, args in [
        (html_score, (html["emergent"], "GPT-6.3 Astra", "emergent")),
        (pdf_score, (pdf.replace("Table 22: HealthBench Professional", "Table 22:"),) + LAST),
        (pdf_score, (pdf.replace("65.3\n", "    \n"),) + LAST),
        (pdf_score, (pdf.replace("MentalHealthBench\n", "OtherBench\n"), LAST[0], "emergent")),
        (effort_score, (detail[:-1],)),
        (board_score, (board, "2026-12-22")),
        (board_score, (unlabelled, "2026-12-21")),
    ]:
        with pytest.raises(ValueError):
            reader(*args)


def test_missing_pdf_cell():
    text = (ARCHIVE / "gpt-6-3-pdf.txt").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="incomplete"):
        pdf_score(text.replace("58.0% ± 1.8", ""), "GPT-6.3 Astra", "emergent")


def test_historical_recomputation_can_flip_verdict():
    old = load(ARCHIVE / "gpt-6-2-html.json")["clinical"]
    new = load(ARCHIVE / "gpt-6-3-html.json")["clinical"]
    original = html_score(old, "GPT-6.2 Astra", "clinical")
    recomputed = html_score(new, "GPT-6.2 Astra", "clinical")
    assert (original, recomputed) == ("66.3", "66.7")
    q = load(ROOT.parent / "questions/clinical.json")
    assert vote_a(original, q) == "NO"
    assert vote_b(recomputed, q) == "YES"
    path = ROOT / "history/gpt-6-3-clinical"
    q, packet = load(path / "question.json"), load(path / "evidence.json")
    # The new card also prints the earlier model. It is a comparator column.
    for row in packet["releases"][0]["records"]:
        row.update(model="GPT-6.2 Astra", value=recomputed)
    assert resolve(q, packet)["status"] == "SOURCE_MISMATCH"


@pytest.mark.parametrize("name", list(CASES))
def test_protocol_is_read_from_the_publisher(name):
    """Every quoted sentence is needed. Remove any one and the reader refuses the note."""
    key, metric, _, _ = CASES[name]
    note = load(ARCHIVE / "method-notes.json")[f"{key}-{metric}"]["text"]
    q = load(ROOT / "history" / name / "question.json")
    dated = q["protocol"]["edition"][-10:]
    assert read_protocol(note, metric, dated) == q["protocol"]
    sentences = note.split(". ")
    assert len(sentences) >= 3
    for sentence in sentences:
        with pytest.raises(ValueError, match="unclear method"):
            read_protocol(note.replace(sentence, ""), metric, dated)


@pytest.mark.parametrize(
    "name,metric,reason",
    [
        # Same length formula, but the November card counted characters differently.
        ("refused-gpt-6-2-clinical", "clinical", "unclear method"),
        # Same body text as the launch card, but the table says "task-clipped".
        ("refused-gpt-6-2-chatgpt-emergent", "emergent", "two clipping rules"),
    ],
)
def test_real_cards_with_another_method_are_refused(name, metric, reason):
    note = load(ARCHIVE / "method-notes.json")[name]["text"]
    with pytest.raises(ValueError, match=reason):
        read_protocol(note, metric, "2026-12-11")


def test_changed_task_count_changes_the_edition(case):
    q, packet = case
    note = load(ARCHIVE / "method-notes.json")["gpt-6-3-emergent"]["text"]
    changed = read_protocol(
        note.replace("344 emergent", "350 emergent"), "emergent", "2026-12-11"
    )
    assert changed["edition"] == "MentalHealthBench-1215-emergent350-2026-12-11"
    for row in packet["releases"][0]["records"]:
        row["protocol"] = changed
    assert resolve(q, packet)["status"] == "SOURCE_MISMATCH"


def test_one_model_has_three_published_scores():
    cells = [r["cell"].split()[0] for r in load(ARCHIVE / "gpt-6-revision.json")["readings"]]
    assert cells == ["63.4", "64.7", "65.2"]
    november = load(ARCHIVE / "gpt-6-2-html.json")["clinical"]
    december = load(ARCHIVE / "gpt-6-3-html.json")["clinical"]
    assert html_score(november, "GPT-6 Astra", "clinical") == cells[1]
    assert html_score(december, "GPT-6 Astra", "clinical") == cells[2]


def test_adjacent_arc_harness_and_max_effort_are_different():
    rows = load(ARCHIVE / "opus-detail.json")
    summary = load(ARCHIVE / "opus-leaderboard.json")
    assert rows[2][0] == "Max" and rows[2][3].startswith("81.4%")
    assert summary[1][5] == "100.0%"
    assert effort_score(rows) == board_score(summary, "2026-12-21") == "86.6"


def test_evidence_agreement_is_not_imposed_by_the_reader(case):
    q, _ = case
    html = load(ARCHIVE / "gpt-6-3-html.json")["emergent"]
    text = (ARCHIVE / "gpt-6-3-pdf.txt").read_text(encoding="utf-8")
    html["rows"][-1][-1] = "54.9% ± 1.8"
    assert vote_a(html_score(html, "GPT-6.3 Astra", "emergent"), q) == "YES"
    assert vote_b(pdf_score(text, "GPT-6.3 Astra", "emergent"), q) == "NO"
