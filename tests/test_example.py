"""Check the public note as a matrix input without fetching the source PDF."""

import hashlib
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "paper-review" / "scripts" / "evidence_matrix.py"
READ_PAPER = runpy.run_path(str(SCRIPT))["read_paper"]

class ExampleTest(unittest.TestCase):
    def test_qd_detr_preserves_evidence_and_open_items(self):
        note = ROOT / "examples" / "qd-detr.md"
        record = {
            "note": note.name,
            "sha256": hashlib.sha256(note.read_bytes()).hexdigest(),
        }

        title, evidence, location, boundary, gaps = READ_PAPER(note.parent, record)

        self.assertIn("Query-Dependent Video Representation", title)
        self.assertIn("HIT@1", evidence)
        self.assertIn("mAP", evidence)
        self.assertIn("Table 4", location)
        self.assertIn("显著性", boundary)
        self.assertEqual(gaps, ["元数据", "参考文献"])

if __name__ == "__main__":
    unittest.main()
