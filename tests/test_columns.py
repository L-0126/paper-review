"""Small local tests with invented data. No network or paper files required."""

import io
import runpy
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "paper-review-notes" / "scripts"
FINISH = runpy.run_path(str(SCRIPTS / "finish_notes.py"))
SAMPLE = {
    "captions": [],
    "pages": [{
        "page": 1,
        "numeric_rows": [
            {"y": 70, "cells": [[120, "1.6"], [160, "2.3"], [200, "0.7±0.1"],
                                [400, "1.6"], [440, "9.1"]]},
            {"y": 85, "cells": [[120, "2.7"], [160, "4.5"], [200, "0.1±0.1"]]},
        ],
    }],
}

def example(centers="120 160 200", row="1.6 | 2.3 | 0.7±0.1"):
    marker = f"<!-- pdf-x: {centers} -->\n" if centers else ""
    return (
        "## 5. 结果与结论\n\n" + marker
        + "| 方法 | 指标甲 | 指标乙 | 指标丙 | 定位 |\n"
        + "|---|---|---|---|---|\n"
        + f"| A | {row} | PDF 第 1 页，Table I |\n"
    )

class ColumnTests(unittest.TestCase):
    def check(self, text, strict=True):
        log = io.StringIO()
        with redirect_stdout(log):
            FINISH["check_tables"](text, SAMPLE, strict)
        return log.getvalue()

    def test_original(self):
        self.assertIn("PDF x: 3", self.check(example()))

    def test_swap(self):
        with self.assertRaisesRegex(ValueError, "column mismatch"):
            self.check(example(row="2.3 | 1.6 | 0.7±0.1"))

    def test_reordered_metrics(self):
        text = example("160 120 200", "2.3 | 1.6 | 0.7±0.1")
        text = text.replace("指标甲 | 指标乙", "指标乙 | 指标甲")
        self.assertIn("PDF x: 3", self.check(text))

    def test_same_height_other_table(self):
        with self.assertRaisesRegex(ValueError, "column mismatch"):
            self.check(example(row="1.6 | 9.1 | 0.7±0.1"))

    def test_different_row(self):
        with self.assertRaisesRegex(ValueError, "column mismatch"):
            self.check(example(row="2.7 | 2.3 | 0.7±0.1"))

    def test_changed_deviation(self):
        with self.assertRaisesRegex(ValueError, "column mismatch"):
            self.check(example(row="1.6 | 2.3 | 0.7±0.2"))

    def test_coordinate_required(self):
        with self.assertRaisesRegex(ValueError, "missing pdf-x"):
            self.check(example(centers=""))

    def test_repeated_coordinate(self):
        with self.assertRaisesRegex(ValueError, "Repeated column"):
            self.check(example(centers="120 120 200"))

    def test_legacy_order_only(self):
        with self.assertRaisesRegex(ValueError, "column order"):
            self.check(example("", "2.3 | 1.6 | 0.7±0.1"), strict=False)

if __name__ == "__main__":
    unittest.main()
