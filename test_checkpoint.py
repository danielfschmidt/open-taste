import json
import tempfile
import unittest
from pathlib import Path

from checkpoint import latest, save
from open_taste import score


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name) / "reader"
        example = Path(__file__).parent / "examples/history.json"
        self.document = json.loads(example.read_text(encoding="utf-8"))
        self.first = save(self.directory, self.document, 0)

    def test_resume_outcome_correction_and_retry(self):
        self.assertEqual(save(self.directory, self.document, 0), self.first)
        self.document["history"]["experiences"].append(
            {"id": "e3", "work": "w1", "recommendation": "r1", "opinion": "liked"}
        )
        second = save(self.directory, self.document, 1)
        self.assertEqual(score(json.loads(self.first.read_text())), score(json.loads(second.read_text())))
        self.document["history"]["recommendations"][0]["responses"].append(
            {"familiarity": "seen", "opinion": "loved", "complete": True}
        )
        with self.assertRaisesRegex(ValueError, "Stale"):
            save(self.directory, self.document, 1)
        self.assertEqual(latest(self.directory), second)
        third = save(self.directory, self.document, 2)
        self.assertEqual(third.stat().st_mode & 0o077, 0)
        counts = score(json.loads(third.read_text()))["sessions"][0]["overall"]["overall"]
        self.assertEqual([counts[k]["hits"] for k in ("discovery", "appeal", "novelty")], [0, 2, 1])

    def test_reject_history_loss_and_invalid_links(self):
        history = self.document["history"]
        history["recommendations"][0]["responses"].clear()
        with self.assertRaisesRegex(ValueError, "Append"):
            save(self.directory, self.document, 1)
        history["experiences"][0]["work"] = "missing"
        with self.assertRaisesRegex(ValueError, "Unknown work"):
            save(self.directory, self.document, 1)
        self.assertEqual(latest(self.directory), self.first)
