"""Closed-vocabulary JSON Lines. The digest covers public events only."""

import hashlib
import json
from pathlib import Path
from typing import BinaryIO, Iterable

from .model import Event, InvalidTransition, Summary, advance

SCHEMA = "r550.events/1"
_LIMIT = 256


class TraceError(ValueError):
    """Malformed or incomplete trace. Errors never include untrusted input."""


def _line(**fields: str | int) -> bytes:
    return (json.dumps(fields, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


_HEADER = _line(schema=SCHEMA)
_EVENTS = {event.value: event for event in Event}


def encode(events: Iterable[Event]) -> bytes:
    """Require a closed session before publishing an audit file."""
    body = bytearray(_HEADER)
    state = Summary()
    for event in events:
        state = advance(state, event)
        body.extend(_line(seq=state.events, event=event.value))
    if not state.terminal:
        raise TraceError("Trace requires a terminal event")
    body.extend(_line(count=state.events, sha256=hashlib.sha256(body).hexdigest()))
    return bytes(body)


def save(path: Path, events: Iterable[Event]) -> None:
    """Create a new file only. A failed or interrupted write cannot verify."""
    content = encode(events)
    with path.open("xb") as stream:
        stream.write(content)


def verify(stream: BinaryIO) -> Summary:
    """Verify framing, canonical bytes, transition order and the closing digest."""
    if stream.readline(_LIMIT) != _HEADER:
        raise TraceError("Invalid schema header")
    digest = hashlib.sha256(_HEADER)
    state = Summary()
    while not state.terminal:
        line = stream.readline(_LIMIT)
        if not line.endswith(b"\n"):
            raise TraceError("Incomplete or oversized event")
        try:
            row = json.loads(line.decode("ascii"))
            event = _EVENTS[row["event"]]
        except (ValueError, KeyError, TypeError):
            raise TraceError("Unknown event record") from None
        if line != _line(seq=state.events + 1, event=event.value):
            raise TraceError("Invalid sequence or noncanonical record")
        try:
            state = advance(state, event)
        except InvalidTransition:
            raise TraceError("Illegal lifecycle transition") from None
        digest.update(line)
    footer = _line(count=state.events, sha256=digest.hexdigest())
    if stream.readline(_LIMIT) != footer or stream.read(1):
        raise TraceError("Invalid footer or trailing data")
    return state
