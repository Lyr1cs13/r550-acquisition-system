"""Cross-component health and read-only comparison with an independent index."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from .model import Readiness, Summary, combine
from .ports import Gate


@dataclass(frozen=True, slots=True)
class HealthGate:
    """Combine required resource checks without inferring readiness from absence."""

    probes: tuple[Gate, ...]

    def check(self) -> Readiness:
        decisions = []
        for probe in self.probes:
            try:
                decisions.append(probe.check())
            except Exception:
                decisions.append(Readiness.UNKNOWN)
        return combine(*decisions)


@dataclass(frozen=True, slots=True)
class Totals:
    """Decision totals for the same closed scope as the verified trace."""

    accepted: int
    rejected: int
    missing: int

    def __post_init__(self) -> None:
        for value in (self.accepted, self.rejected, self.missing):
            if type(value) is not int or value < 0:
                raise ValueError("Expected non-negative integer counts")


class IndexView(Protocol):
    def totals(self) -> Totals | None:
        """Return a complete independent view or None when unavailable."""
        ...


class Consistency(StrEnum):
    AGREES = "agrees"
    MISMATCH = "mismatch"
    UNKNOWN = "unknown"


def compare_index(state: Summary, view: IndexView) -> Consistency:
    """Check accounting only. The original phase and application verdict stay separate."""
    if not state.terminal:
        return Consistency.UNKNOWN
    try:
        observed = view.totals()
    except Exception:
        return Consistency.UNKNOWN
    if type(observed) is not Totals:
        return Consistency.UNKNOWN
    expected = Totals(state.accepted, state.rejected, state.missing)
    return Consistency.AGREES if observed == expected else Consistency.MISMATCH
