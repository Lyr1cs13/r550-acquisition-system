"""Single-writer supervisor with cooperative admission and explicit recovery."""

from threading import Lock
from typing import Generic, TypeVar

from .model import (
    Disposition, Event, InvalidTransition, Phase, Readiness, Summary, advance,
)
from .ports import Gate, Receiver, Source

T = TypeVar("T")
_DECISIONS = {
    Disposition.ACCEPTED: Event.ACCEPT,
    Disposition.REJECTED: Event.REJECT,
    Disposition.MISSING: Event.GAP,
}


class Unavailable(RuntimeError):
    """Admission failed. No source item was consumed."""


class Lease:
    """One shared instance arbitrates a resource inside one Python process."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._holder: object | None = None

    def _claim(self, token: object) -> None:
        with self._lock:
            if self._holder is not None:
                raise Unavailable("Resource in use")
            self._holder = token

    def _release(self, token: object) -> None:
        with self._lock:
            if self._holder is not token:
                raise RuntimeError("Lease owner mismatch")
            self._holder = None


class Session(Generic[T]):
    """A caller serializes operations on one session. Peers share a Lease."""

    def __init__(self, gate: Gate, source: Source[T], receiver: Receiver[T], lease: Lease):
        self._gate = gate
        self._source = source
        self._receiver = receiver
        self._lease = lease
        self._token = object()
        self._state = Summary()
        self._events: list[Event] = []
        self._busy = False

    @property
    def state(self) -> Summary:
        return self._state

    @property
    def events(self) -> tuple[Event, ...]:
        return tuple(self._events)

    def _record(self, event: Event) -> Summary:
        previous = self._state.phase
        state = advance(self._state, event)
        self._events.append(event)
        self._state = state
        if previous is Phase.ACTIVE and state.phase is not Phase.ACTIVE:
            self._lease._release(self._token)
        return state

    def _guard(self, *phases: Phase) -> None:
        if self._busy or self._state.phase not in phases:
            raise InvalidTransition("Operation unavailable in this state")

    def _check(self) -> Readiness:
        try:
            reading = self._gate.check()
        except Exception:
            return Readiness.UNKNOWN
        return reading if type(reading) is Readiness else Readiness.UNKNOWN

    def _enter(self, phase: Phase, event: Event) -> Summary:
        self._guard(phase)
        self._lease._claim(self._token)
        self._busy = True
        try:
            decision = self._check()
            if decision is not Readiness.READY:
                raise Unavailable(decision.value)
            return self._record(event)
        finally:
            self._busy = False
            if self._state.phase is not Phase.ACTIVE:
                self._lease._release(self._token)

    def start(self) -> Summary:
        return self._enter(Phase.NEW, Event.START)

    def resume(self) -> Summary:
        return self._enter(Phase.PAUSED, Event.RESUME)

    def pause(self) -> Summary:
        self._guard(Phase.ACTIVE)
        return self._record(Event.PAUSE)

    def cancel(self) -> Summary:
        self._guard(Phase.ACTIVE, Phase.PAUSED)
        return self._record(Event.CANCEL)

    def step(self) -> Summary:
        """Advance at most one item. A failed handoff is never retried implicitly."""
        self._guard(Phase.ACTIVE)
        self._busy = True
        try:
            decision = self._check()
            if decision is not Readiness.READY:
                event = Event.BLOCK if decision is Readiness.BLOCKED else Event.UNCERTAIN
                return self._record(event)
            item = self._source.read()
            if item is None:
                return self._record(Event.END)
            result = self._receiver.commit(item)
            if type(result) is not Disposition:
                return self._record(Event.FAIL)
            return self._record(_DECISIONS[result])
        except Exception:
            # Adapter exceptions may carry private context. Emit only a fixed event.
            return self._record(Event.FAIL)
        except BaseException:
            self._record(Event.FAIL)
            raise
        finally:
            self._busy = False

    def __enter__(self) -> "Session[T]":
        self.start()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if self.state.phase in (Phase.PAUSED, Phase.ACTIVE):
            self.cancel()
