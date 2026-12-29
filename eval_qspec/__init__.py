"""Version 1 of the offline AI evaluation question contract."""

from .resolver import resolve
from .spec import check_question, digest, load

__all__ = ["check_question", "digest", "load", "resolve"]
