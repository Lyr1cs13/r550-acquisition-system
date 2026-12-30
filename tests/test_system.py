import io
import unittest
from unittest.mock import Mock

from examples.handoff import handoff
from examples.review import review
from r550_acquisition import Phase, Readiness, Summary, encode, verify
from r550_acquisition.synthetic import Switch, demo
from r550_acquisition.system import Consistency, HealthGate, Totals, compare_index
from tools.examples import ROOT, fixtures


class BoundaryTests(unittest.TestCase):
    def test_missing_evidence_cannot_grant_access(self):
        broken = Mock(spec=["check"])
        broken.check.side_effect = RuntimeError("violet")
        self.assertIs(HealthGate(()).check(), Readiness.UNKNOWN)
        self.assertIs(HealthGate((broken, Switch())).check(), Readiness.UNKNOWN)
        blocked = Switch(Readiness.BLOCKED)
        self.assertIs(HealthGate((broken, blocked)).check(), Readiness.BLOCKED)

    def test_readiness_is_rechecked(self):
        flag = Switch()
        gate = HealthGate((flag,))
        self.assertIs(gate.check(), Readiness.READY)
        flag.decision = Readiness.UNKNOWN
        self.assertIs(gate.check(), Readiness.UNKNOWN)

    def test_unavailable_index_is_not_an_empty_index(self):
        view = Mock(spec=["totals"])
        state = demo("cancel").state
        view.totals.side_effect = RuntimeError("violet")
        self.assertIs(compare_index(state, view), Consistency.UNKNOWN)
        view.totals.side_effect = None
        view.totals.return_value = None
        self.assertIs(compare_index(state, view), Consistency.UNKNOWN)
        view.totals.return_value = Totals(0, 0, 0)
        self.assertIs(compare_index(state, view), Consistency.MISMATCH)

    def test_live_projection_does_not_query_closed_index(self):
        view = Mock(spec=["totals"])
        self.assertIs(compare_index(Summary(Phase.ACTIVE), view), Consistency.UNKNOWN)
        view.totals.assert_not_called()

    def test_agreement_does_not_imply_success(self):
        state = verify(io.BytesIO(encode(demo("fault").events)))
        view = Mock(spec=["totals"])
        view.totals.return_value = Totals(1, 0, 1)
        self.assertIs(compare_index(state, view), Consistency.AGREES)
        self.assertIs(state.phase, Phase.FAILED)
        view.totals.return_value = Totals(1, 1, 0)
        self.assertIs(compare_index(state, view), Consistency.MISMATCH)

    def test_non_counts_are_invalid(self):
        for bad in (True, -1, 0.5, "1"):
            with self.assertRaises(ValueError):
                Totals(0, bad, 0)

    def test_symbolic_examples(self):
        self.assertEqual(handoff(), (["circle", "square"], ["circle"]))
        self.assertIs(review(), Consistency.AGREES)

    def test_offline_assets_match_the_runtime(self):
        for name, expected in fixtures().items():
            with self.subTest(name=name):
                self.assertEqual((ROOT / name).read_bytes(), expected)
