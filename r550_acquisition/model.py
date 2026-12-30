"""Typed public events and their deterministic lifecycle projection."""

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Iterable


class Readiness(StrEnum):
    READY = "ready"
    UNKNOWN = "unknown"
    BLOCKED = "blocked"


def combine(*checks: Readiness) -> Readiness:
    """A missing check never grants permission. A known block takes priority."""
    if any(check is Readiness.BLOCKED for check in checks):
        return Readiness.BLOCKED
    if not checks or any(check is not Readiness.READY for check in checks):
        return Readiness.UNKNOWN
    return Readiness.READY


class Disposition(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    MISSING = "missing"


class Phase(StrEnum):
    NEW = "new"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETE = "complete"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Event(StrEnum):
    START = "start"
    ACCEPT = "accept"
    REJECT = "reject"
    GAP = "gap"
    PAUSE = "pause"
    BLOCK = "block"
    UNCERTAIN = "uncertain"
    RESUME = "resume"
    END = "end"
    CANCEL = "cancel"
    FAIL = "fail"


class InvalidTransition(ValueError):
    """The requested event is not legal in the current phase."""


@dataclass(frozen=True, slots=True)
class Summary:
    phase: Phase = Phase.NEW
    accepted: int = 0
    rejected: int = 0
    missing: int = 0
    events: int = 0
    last: Event | None = None

    @property
    def terminal(self) -> bool:
        return self.phase in (Phase.COMPLETE, Phase.CANCELLED, Phase.FAILED)

    @property
    def items(self) -> int:
        return self.accepted + self.rejected + self.missing


_EDGES = {
    Phase.NEW: {Event.START: Phase.ACTIVE},
    Phase.ACTIVE: {
        Event.ACCEPT: Phase.ACTIVE,
        Event.REJECT: Phase.ACTIVE,
        Event.GAP: Phase.ACTIVE,
        Event.PAUSE: Phase.PAUSED,
        Event.BLOCK: Phase.PAUSED,
        Event.UNCERTAIN: Phase.PAUSED,
        Event.END: Phase.COMPLETE,
        Event.CANCEL: Phase.CANCELLED,
        Event.FAIL: Phase.FAILED,
    },
    Phase.PAUSED: {Event.RESUME: Phase.ACTIVE, Event.CANCEL: Phase.CANCELLED},
}


def advance(state: Summary, event: Event) -> Summary:
    """One reducer governs live operation and independent replay."""
    if type(event) is not Event:
        raise InvalidTransition("Expected a typed event")
    next_phase = _EDGES.get(state.phase, {}).get(event)
    if next_phase is None:
        raise InvalidTransition(f"Cannot apply {event.value} in {state.phase.value}")
    return replace(
        state,
        phase=next_phase,
        events=state.events + 1,
        last=event,
        accepted=state.accepted + int(event is Event.ACCEPT),
        rejected=state.rejected + int(event is Event.REJECT),
        missing=state.missing + int(event is Event.GAP),
    )


def project(events: Iterable[Event]) -> Summary:
    state = Summary()
    for event in events:
        state = advance(state, event)
    return state
