"""An in-memory index built by the receiver, independently of trace replay."""

from collections import Counter
from io import BytesIO

from r550_acquisition import Disposition, Lease, Phase, Session, encode, verify
from r550_acquisition.synthetic import Classifier, Switch, Symbol, Symbols
from r550_acquisition.system import Consistency, HealthGate, Totals, compare_index


class SymbolIndex:
    def __init__(self) -> None:
        self._decisions: list[Disposition] = []

    def commit(self, item: Symbol) -> Disposition:
        decision = Classifier().commit(item)
        self._decisions.append(decision)
        return decision

    def totals(self) -> Totals:
        counts = Counter(self._decisions)
        return Totals(
            accepted=counts[Disposition.ACCEPTED],
            rejected=counts[Disposition.REJECTED],
            missing=counts[Disposition.MISSING],
        )


def review() -> Consistency:
    gate = HealthGate((Switch(), Switch()))
    index = SymbolIndex()
    source = Symbols(Symbol.SQUARE, Symbol.EMPTY, Symbol.CIRCLE)
    with Session(gate, source, index, Lease()) as run:
        while run.state.phase is Phase.ACTIVE:
            run.step()
    summary = verify(BytesIO(encode(run.events)))
    return compare_index(summary, index)


if __name__ == "__main__":
    print(review().value)
