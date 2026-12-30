"""Deterministic symbolic fixtures. No access to hardware, networks or settings."""

from dataclasses import dataclass
from enum import Enum, auto

from .model import Disposition, Phase, Readiness
from .runtime import Lease, Session


class Symbol(Enum):
    CIRCLE = auto()
    SQUARE = auto()
    EMPTY = auto()
    FAULT = auto()


@dataclass
class Switch:
    decision: Readiness = Readiness.READY

    def check(self) -> Readiness:
        return self.decision


class Symbols:
    def __init__(self, *items: Symbol):
        self._items = iter(items)

    def read(self) -> Symbol | None:
        return next(self._items, None)


class Classifier:
    def commit(self, item: Symbol) -> Disposition:
        if item is Symbol.FAULT:
            raise RuntimeError("Synthetic interruption")
        return {
            Symbol.CIRCLE: Disposition.ACCEPTED,
            Symbol.SQUARE: Disposition.REJECTED,
            Symbol.EMPTY: Disposition.MISSING,
        }[item]


CASES = ("complete", "pause", "fault", "cancel")


def demo(case: str = "complete") -> Session[Symbol]:
    if case not in CASES:
        raise ValueError("Unknown synthetic case")
    gate = Switch()
    last = Symbol.FAULT if case == "fault" else Symbol.SQUARE
    source = Symbols(Symbol.CIRCLE, Symbol.EMPTY, last)
    with Session(gate, source, Classifier(), Lease()) as run:
        run.step()
        if case == "pause":
            gate.decision = Readiness.UNKNOWN
            run.step()
            gate.decision = Readiness.READY
            run.resume()
        elif case == "cancel":
            run.cancel()
        while run.state.phase is Phase.ACTIVE:
            run.step()
    return run
