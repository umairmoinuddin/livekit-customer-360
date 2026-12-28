import json
import unittest
from pathlib import Path


class Audio(unittest.TestCase):
    def test_recorded_interruptions(self):
        rows = json.loads(Path("audio-probe.json").read_text())
        self.assertEqual(len(rows), 20)
        for r in rows:
            self.assertEqual(r["intent"], "DELIVERY")
            self.assertGreater(r["before_ms"], 0)
            self.assertEqual(r["after_ms"], 0)
            self.assertGreater(r["first_queued_ms"], 0)
