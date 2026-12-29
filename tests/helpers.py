"""Shared by the tests and the mutation check. Standard library only."""

from eval_qspec import digest


def restate(q, packet, op, threshold):
    """Move the predicate and its public wording together, as the contract requires."""
    wording = f"Did the score {'below' if op == 'lt' else 'reach'} {threshold}?"
    q.update(comparison=op, threshold=threshold, question=wording)
    packet["question_sha256"] = digest(q)
