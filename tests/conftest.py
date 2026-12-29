import pytest

from eval_qspec import load
from examples.replay import ROOT


@pytest.fixture
def case():
    path = ROOT / "history/gpt-6-3-emergent"
    return load(path / "question.json"), load(path / "evidence.json")
