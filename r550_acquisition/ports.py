"""Implement these ports in the caller. Payloads stay outside the event model."""

from typing import Protocol, TypeVar

from .model import Disposition, Readiness

T_co = TypeVar("T_co", covariant=True)
T_contra = TypeVar("T_contra", contravariant=True)


class Gate(Protocol):
    def check(self) -> Readiness:
        """Return a fresh admission decision for the next operation."""
        ...


class Source(Protocol[T_co]):
    def read(self) -> T_co | None:
        """Return one item, or None only for a clean end of input."""
        ...


class Receiver(Protocol[T_contra]):
    def commit(self, item: T_contra) -> Disposition:
        """Report a decision after handling an item. Raise on ambiguous failure."""
        ...
