import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from r550_acquisition import Event, TraceError, encode, save, verify
from r550_acquisition.cli import main
from r550_acquisition.synthetic import demo


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.session = demo("pause")
        self.data = encode(self.session.events)

    def reject(self, data):
        with self.assertRaises(TraceError):
            verify(io.BytesIO(data))

    def test_deterministic_bytes_and_replay(self):
        self.assertEqual(self.data, encode(demo("pause").events))
        self.assertEqual(verify(io.BytesIO(self.data)), self.session.state)
        self.assertIn(Event.UNCERTAIN, self.session.events)

    def test_exact_record_vocabulary(self):
        header, *rows, footer = map(json.loads, self.data.splitlines())
        self.assertEqual(header, {"schema": "r550.events/1"})
        self.assertEqual(set(footer), {"count", "sha256"})
        self.assertEqual(footer["count"], len(rows))
        for index, row in enumerate(rows, 1):
            self.assertEqual(row, {"event": self.session.events[index-1].value, "seq": index})

    def test_cannot_export_a_live_run(self):
        for events in ([], [Event.START], [Event.START, Event.PAUSE]):
            with self.assertRaises(TraceError):
                encode(events)

    def test_all_proper_prefixes_are_incomplete(self):
        for length in range(len(self.data)):
            self.reject(self.data[:length])

    def test_unknown_fields_duplicate_keys_and_wrong_types(self):
        for value in (b'"seq":true', b'"seq":1,"note":"violet"', b'"seq":1,"seq":1'):
            self.reject(self.data.replace(b'"seq":1', value))
        for raw in (b"[]", b"null", b"{}", b'{"event":[]}', b"\xff", b"x"*512):
            self.reject(self.data.splitlines(keepends=True)[0]+raw+b"\n")

    def test_transition_and_sequence_validation(self):
        self.reject(self.data.replace(b'"resume"', b'"accept"'))
        self.reject(self.data.replace(b'"seq":2', b'"seq":3'))
        self.reject(self.data.replace(b'events/1', b'events/2'))

    def test_valid_transition_with_stale_digest(self):
        self.reject(self.data.replace(b'"accept"', b'"reject"'))
        self.reject(self.data + b"\n")

    def test_existing_files_are_preserved(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example.jsonl"
            save(path, self.session.events)
            with self.assertRaises(FileExistsError):
                save(path, demo("fault").events)
            self.assertEqual(path.read_bytes(), self.data)

    def test_cli_reports_the_same_projection(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "example.jsonl"
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(main(["demo", "--out", str(path)]), 0)
                self.assertEqual(main(["verify", str(path)]), 0)
            first, second = out.getvalue().splitlines()
            self.assertEqual(first, second)
            self.assertEqual(json.loads(first)["phase"], "complete")

    def test_cli_does_not_print_a_bad_path_or_record(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "violet.jsonl"
            path.write_bytes(b"violet")
            for args in (["verify", str(path)], ["demo", "--out", str(path)]):
                err = io.StringIO()
                with redirect_stderr(err), self.assertRaises(SystemExit) as error:
                    main(args)
                self.assertEqual(error.exception.code, 2)
                self.assertNotIn("violet", err.getvalue())
