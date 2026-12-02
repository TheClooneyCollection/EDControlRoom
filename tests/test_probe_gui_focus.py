import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.probe_gui_focus import JournalTail, probe_lines, read_status_file, run_probe


class ProbeTests(unittest.TestCase):
    def test_walk_records_baseline_changes_and_notes_without_duplicate_focus(self):
        focus, lines = probe_lines(None, {"GuiFocus": 0}, [], None, "start")
        self.assertEqual(
            json.loads(lines[0]),
            {
                "timestamp": "start",
                "kind": "GuiFocus",
                "value": 0,
                "previous": None,
            },
        )
        self.assertEqual(probe_lines(focus, {"GuiFocus": 0}, [], None, "same"), (0, []))
        for status in ({}, {"GuiFocus": None}, {"GuiFocus": True}):
            self.assertEqual(probe_lines(focus, status, [], None, "missing"), (0, []))
        focus, lines = probe_lines(focus, {"GuiFocus": 6}, [], "UI_Down x2\n", "next")
        self.assertEqual(focus, 6)
        self.assertEqual(
            [json.loads(line) for line in lines],
            [
                {"timestamp": "next", "kind": "GuiFocus", "value": 6, "previous": 0},
                {"timestamp": "next", "kind": "note", "text": "UI_Down x2"},
            ],
        )

    def test_every_event_is_recorded_and_carrier_events_keep_full_bodies(self):
        events = [
            {"event": name, "detail": "value"}
            for name in (
                "Music",
                "CarrierStats",
                "CarrierJumpRequest",
                "CarrierJumpCancelled",
                "Music",
            )
        ]
        _, lines = probe_lines(None, {}, events + [{}], "  ", "now")
        records = [json.loads(line) for line in lines]
        self.assertEqual([r["event"] for r in records], [e["event"] for e in events])
        self.assertNotIn("body", records[0])
        self.assertNotIn("body", records[4])
        for index in (1, 2, 3):
            self.assertEqual(records[index]["body"], events[index])

    def test_polling_continues_while_no_note_is_entered(self):
        statuses = iter([{}, {"GuiFocus": 1}, {"GuiFocus": 1}])
        notes = iter([None, None, "right panel"])
        output = []
        ticks = []

        def advance(seconds):
            ticks.append(seconds)
            if len(ticks) == 3:
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            run_probe(
                read_status=lambda: next(statuses),
                read_new_events=lambda: [],
                read_note=lambda: next(notes),
                now=lambda: "now",
                sleep=advance,
                emit=output.append,
                interval=0.2,
            )
        self.assertEqual(
            [json.loads(line)["kind"] for line in output], ["GuiFocus", "note"]
        )
        self.assertEqual(ticks, [0.2] * 3)

    def test_status_recovers_after_missing_or_partially_written_file(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "Status.json"
            self.assertEqual(read_status_file(path), {})
            for content in ('{"GuiFocus":', "[]", '{"GuiFocus": 0}'):
                path.write_text(content, encoding="utf-8")
                self.assertEqual(
                    read_status_file(path),
                    {"GuiFocus": 0} if content.endswith("0}") else {},
                )

    def test_tail_skips_history_waits_for_complete_lines_and_follows_rotation(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / "Journal.01.log"
            path.write_bytes(b'{"event":"History"}\n')
            tail = JournalTail(directory)
            self.assertEqual(tail.poll(), [])
            with path.open("ab") as handle:
                handle.write(b'{"event":"CarrierStats"')
            self.assertEqual(tail.poll(), [])
            with path.open("ab") as handle:
                handle.write(b'}\ninvalid\n[]\n{"event":"Music"}\n')
            self.assertEqual(
                tail.poll(), [{"event": "CarrierStats"}, {"event": "Music"}]
            )
            self.assertEqual(tail.poll(), [])
            path.unlink()
            self.assertEqual(tail.poll(), [])
            (directory / "Journal.02.log").write_bytes(b'{"event":"Fileheader"}\n')
            self.assertEqual(tail.poll(), [{"event": "Fileheader"}])

    def test_tail_handles_first_journal_and_truncation(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            tail = JournalTail(directory)
            self.assertEqual(tail.poll(), [])
            path = directory / "Journal.01.log"
            path.write_bytes(b'{"event":"CarrierJumpCancelled"}\n')
            self.assertEqual(tail.poll(), [{"event": "CarrierJumpCancelled"}])
            path.write_bytes(b'{"event":"Music"}\n')
            self.assertEqual(tail.poll(), [{"event": "Music"}])
