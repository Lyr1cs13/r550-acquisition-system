import io
import unittest
from dataclasses import FrozenInstanceError
from unittest.mock import Mock

from r550_acquisition import (
    Disposition, Event, InvalidTransition, Lease, Phase, Readiness, Session,
    Summary, Unavailable, advance, combine, encode, project, verify,
)
from r550_acquisition.synthetic import CASES, Classifier, Switch, Symbol, Symbols, demo


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.lease = Lease()
        self.gate = Switch()
        self.source = Mock(spec=["read"])
        self.source.read.side_effect = [Symbol.CIRCLE, None]
        self.run = Session(self.gate, self.source, Classifier(), self.lease)

    def peer(self):
        return Session(Switch(), Symbols(), Classifier(), self.lease)

    def test_empty_and_uncertain_checks_deny(self):
        self.assertIs(combine(), Readiness.UNKNOWN)
        self.assertIs(combine(Readiness.READY, Readiness.UNKNOWN), Readiness.UNKNOWN)
        self.assertIs(combine(Readiness.BLOCKED, Readiness.UNKNOWN), Readiness.BLOCKED)
        self.assertIs(combine(Readiness.READY, Readiness.READY), Readiness.READY)

    def test_invalid_admission_has_no_side_effect(self):
        for value in (Readiness.UNKNOWN, Readiness.BLOCKED, "ready", None):
            self.gate.decision = value
            with self.assertRaises(Unavailable):
                self.run.start()
            self.assertEqual(self.run.events, ())
            with self.peer() as other:
                self.assertIs(other.state.phase, Phase.ACTIVE)
        self.source.read.assert_not_called()

    def test_exception_in_gate_does_not_grant_a_lease(self):
        self.gate.check = Mock(side_effect=RuntimeError("violet"))
        with self.assertRaisesRegex(Unavailable, "^unknown$"):
            self.run.start()
        with self.peer() as other:
            other.step()
        self.source.read.assert_not_called()

    def test_pause_allows_other_owner_and_requires_readmission(self):
        self.run.start()
        peer = self.peer()
        with self.assertRaises(Unavailable):
            peer.start()
        self.run.pause()
        peer.start()
        with self.assertRaises(Unavailable):
            self.run.resume()
        self.run.cancel()
        with self.assertRaises(Unavailable):
            self.peer().start()
        peer.step()
        self.assertIs(peer.state.phase, Phase.COMPLETE)
        with self.peer():
            pass

    def test_readiness_drop_consumes_nothing(self):
        self.run.start()
        self.gate.decision = Readiness.BLOCKED
        self.assertIs(self.run.step().last, Event.BLOCK)
        self.source.read.assert_not_called()
        with self.assertRaises(Unavailable):
            self.run.resume()
        self.gate.decision = Readiness.READY
        self.run.resume()
        self.assertEqual(self.run.step().accepted, 1)
        self.assertIs(self.run.step().phase, Phase.COMPLETE)
        self.assertEqual(self.source.read.call_count, 2)

    def test_adapter_failure_never_retries_or_exports_payload(self):
        source = Mock(spec=["read"])
        source.read.return_value = {"symbol": "violet"}
        sink = Mock(spec=["commit"])
        sink.commit.side_effect = RuntimeError("violet")
        with Session(Switch(), source, sink, self.lease) as run:
            self.assertIs(run.step().phase, Phase.FAILED)
            with self.assertRaises(InvalidTransition):
                run.step()
        sink.commit.assert_called_once()
        self.assertNotIn(b"violet", encode(run.events))
        self.assertEqual(run.state.items, 0)
        with self.peer():
            pass

    def test_source_failure_releases_lease(self):
        self.source.read.side_effect = OSError("violet")
        with self.run as run:
            self.assertIs(run.step().last, Event.FAIL)
        with self.peer():
            pass
        self.assertNotIn(b"violet", encode(self.run.events))

    def test_interrupt_propagates_after_cleanup(self):
        self.source.read.side_effect = KeyboardInterrupt
        self.run.start()
        with self.assertRaises(KeyboardInterrupt):
            self.run.step()
        self.assertIs(self.run.state.phase, Phase.FAILED)
        with self.peer():
            pass

    def test_unknown_receiver_value_fails_closed(self):
        sink = Mock(spec=["commit"])
        sink.commit.return_value = Disposition.ACCEPTED.value
        with Session(Switch(), self.source, sink, self.lease) as run:
            self.assertIs(run.step().phase, Phase.FAILED)
            self.assertEqual(run.state.accepted, 0)

    def test_callback_cannot_reenter_active_step(self):
        self.source.read.side_effect = self.run.cancel
        with self.run:
            self.assertIs(self.run.step().phase, Phase.FAILED)
        self.assertEqual(self.run.events, (Event.START, Event.FAIL))

    def test_early_exit_releases_without_success(self):
        with self.assertRaisesRegex(ValueError, "example"):
            with self.run:
                raise ValueError("example")
        self.assertIs(self.run.state.phase, Phase.CANCELLED)
        with self.peer():
            pass

    def test_terminal_state_is_final(self):
        for case in CASES:
            run = demo(case)
            with self.subTest(case=case):
                for operation in (run.start, run.step, run.pause, run.cancel, run.resume):
                    with self.assertRaises(InvalidTransition):
                        operation()
                self.assertEqual(project(run.events), run.state)
                self.assertEqual(verify(io.BytesIO(encode(run.events))), run.state)

    def test_projection_is_an_immutable_snapshot(self):
        with self.run:
            before = self.run.state
            events = self.run.events
            self.run.step()
            self.assertEqual(before.accepted, 0)
            self.assertEqual(events, (Event.START,))
            with self.assertRaises(FrozenInstanceError):
                before.accepted = 4

    def test_missing_rejected_and_end_are_distinct(self):
        state = demo().state
        self.assertEqual((state.accepted, state.missing, state.rejected), (1, 1, 1))
        self.assertIs(state.last, Event.END)
        self.assertEqual(state.items, 3)

    def test_raw_strings_cannot_bypass_event_validation(self):
        with self.assertRaises(InvalidTransition):
            advance(Summary(), "start")
        with self.assertRaises(InvalidTransition):
            project([Event.START, Event.PAUSE, Event.ACCEPT])
