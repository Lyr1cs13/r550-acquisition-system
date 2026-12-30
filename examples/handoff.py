"""Run from the repository root with python -m examples.handoff."""

from dataclasses import dataclass

from r550_acquisition import Disposition, Lease, Readiness, Session
from r550_acquisition.synthetic import Switch


@dataclass
class Tile:
    shape: str


class Tray:
    def __init__(self) -> None:
        self.tiles = iter([Tile("circle"), Tile("square")])

    def read(self) -> Tile | None:
        return next(self.tiles, None)


class Album:
    def __init__(self) -> None:
        self.shapes: list[str] = []

    def commit(self, item: Tile) -> Disposition:
        self.shapes.append(item.shape)
        return Disposition.ACCEPTED


def handoff() -> tuple[list[str], list[str]]:
    """Two independent contexts can take turns without sharing payloads."""
    gate, lease = Switch(), Lease()
    left, right = Album(), Album()
    with Session(gate, Tray(), left, lease) as first:
        first.step()
        gate.decision = Readiness.UNKNOWN
        first.step()
        with Session(Switch(), Tray(), right, lease) as second:
            second.step()
            second.cancel()
        gate.decision = Readiness.READY
        first.resume()
        first.step()
        first.step()
    return left.shapes, right.shapes


if __name__ == "__main__":
    print(handoff())
