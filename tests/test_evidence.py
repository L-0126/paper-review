"""Reproducible local checks with invented layouts and notes; no OCR weights."""

import hashlib
import re
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SKILL = Path(__file__).resolve().parents[1] / "paper-review-notes"
SCRIPTS = SKILL / "scripts"
PDF = runpy.run_path(str(SCRIPTS / "pdf_evidence.py"))
OCR = runpy.run_path(str(SCRIPTS / "ocr_pages.py"))
STITCH = runpy.run_path(str(SCRIPTS / "stitch_table.py"))["stitch"]
MATRIX = runpy.run_path(str(SCRIPTS / "evidence_matrix.py"))["build_matrix"]

class LayoutTest(unittest.TestCase):
    def test_sparse_page_selection(self):
        doc = SimpleNamespace(pages=[
            SimpleNamespace(page_number=n, chars="x" * length)
            for n, length in enumerate([0, 500, 5], 1)
        ])
        self.assertEqual(OCR["select_pages"](doc, "auto"), [1, 3])
        self.assertEqual(OCR["select_pages"](doc, "2,2"), [2])
        with self.assertRaises(ValueError):
            OCR["select_pages"](doc, "0,2")

    def test_high_score_formula_still_needs_review(self):
        self.assertTrue(OCR["CRITICAL"].search("f(x) = 0.6"))

    def test_split_digits_keep_columns(self):
        line = [{"text": text, "x0": x, "x1": x + 4}
                for text, x in [("1", 10), (".", 14), ("5", 18), ("6", 30)]]
        self.assertEqual(PDF["row_cells"](line), [[16.0, "1.5"], [32.0, "6"]])

    def test_caption_and_body_in_adjacent_columns(self):
        line = [{"text": t, "x0": x, "x1": end, "top": 20, "bottom": 29}
                for t, x, end in [("paragraph", 50, 199), ("Fig.", 210, 222),
                                  ("7.", 224, 231), ("Sketch", 235, 262)]]
        captions, _ = PDF["captions_on_page"](PDF["text_runs"]([line]), 3)
        self.assertEqual(captions[0]["caption"], "Sketch")

    def test_inline_reference_not_an_equation(self):
        page = SimpleNamespace(page_number=5, width=600, height=800)
        words = [{"text": text, "x0": x, "x1": x + 20, "y": y}
                 for text, x, y in [("Eq.", 68, 100), ("(3)", 90, 100),
                                    ("x=y", 140, 144), ("(3)", 260, 144)]]
        hits = {"3": []}
        PDF["locate_equations"](page, words, hits)
        equations, _ = PDF["resolve_equations"](hits)
        self.assertEqual(equations[0]["right"], 280)

    def test_duplicate_number_requires_review(self):
        hits = {"1": [{"eligible": True, "page": p} for p in [1, 2]]}
        equations, review = PDF["resolve_equations"](hits)
        self.assertEqual(equations, [])
        self.assertEqual(len(review["1"]), 2)

class ContinuationTest(unittest.TestCase):
    def setUp(self):
        table = "Table 7"
        self.plan = {
            "table": table, "source_sha256": "sample", "unit": "cm",
            "headers_and_units_checked": True, "header_tokens": ["A", "B"],
            "columns": ["A", "B"], "segments": [
                {"page": p, "rows": 1, "x": [60, 95], "y": [10, 30]}
                for p in (1, 2)
            ],
        }
        self.index = {
            "source_sha256": "sample",
            "table_links": [{"from": 1, "to": 2, "id": table, "paired": True}],
            "pages": [{
                "page": p,
                "table_segments": [{"id": table, "continuation": p == 2,
                                    "next_marker": p == 1, "header_hint": ["A", "B"]}],
                "numeric_rows": [{"y": 20, "cells": [[60, str(p)], [95, "-"]]}],
                "rows": [{"y": 20, "text": "Group 1 -" if p == 1 else "2 -"}],
            } for p in (1, 2)],
        }

    def test_keep_page_origin_and_blank_group(self):
        rows = STITCH(self.index, self.plan)["rows"]
        self.assertEqual([r["page"] for r in rows], [1, 2])
        self.assertEqual(rows[1]["source_row"], "2 -")

    def test_changed_header_order(self):
        self.index["pages"][1]["table_segments"][0]["header_hint"].reverse()
        with self.assertRaisesRegex(ValueError, "header tokens"):
            STITCH(self.index, self.plan)

    def test_missing_continuation(self):
        self.index["table_links"].clear()
        with self.assertRaisesRegex(ValueError, "unpaired"):
            STITCH(self.index, self.plan)

    def test_shifted_column(self):
        self.plan["segments"][1]["x"][1] += 14
        with self.assertRaisesRegex(ValueError, "drift"):
            STITCH(self.index, self.plan)

    def test_unconfirmed_units(self):
        self.plan["headers_and_units_checked"] = False
        with self.assertRaisesRegex(ValueError, "units"):
            STITCH(self.index, self.plan)

    def test_missing_page(self):
        self.plan["segments"][1]["page"] = 3
        with self.assertRaisesRegex(ValueError, "consecutive"):
            STITCH(self.index, self.plan)

def make_note(folder, key):
    spec = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    parts = ["## " + title for title in re.findall(r"^### (.+)$", spec, re.M)]
    parts[0] += (f"\n| 关键证据（原文） | result-{key} | [PDF 第 1 页](private.pdf) |"
                 "\n| 引用边界（AI评价） | scope | 第 1 页 |")
    parts[1] += f"\n| 论文标题 | title-{key} | 第 1 页 |"
    for item in re.findall(r"^\d+\. (.+)$", spec.split("### 10. ")[1], re.M):
        parts.append(f"- [ ] {item}：材料不足｜示例")
    path = folder / f"{key}.md"
    path.write_text("\n".join(parts), encoding="utf-8")
    return {"id": key, "note": path.name, "design": "example",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

class MatrixTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = {"question": "Compare", "papers": [
            make_note(self.root, key) for key in ("A", "B")],
            "comparisons": [{"text": "No ranking", "sources": ["A", "B"]}]}

    def test_no_private_links(self):
        result = MATRIX(self.root, self.plan)
        self.assertNotIn("private.pdf", result)
        self.assertIn("result-A", result)
        self.assertIn("[B](B.md)", result)

    def test_swapped_file(self):
        self.plan["papers"][0]["note"] = "B.md"
        with self.assertRaisesRegex(ValueError, "misassigned"):
            MATRIX(self.root, self.plan)

    def test_duplicate_paper(self):
        self.plan["papers"][1] = {**self.plan["papers"][0], "id": "B"}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            MATRIX(self.root, self.plan)

    def test_unknown_source(self):
        self.plan["comparisons"][0]["sources"][1] = "C"
        with self.assertRaisesRegex(ValueError, "known papers"):
            MATRIX(self.root, self.plan)

    def test_parent_traversal(self):
        self.plan["papers"][0]["note"] = "../B.md"
        with self.assertRaisesRegex(ValueError, "relative"):
            MATRIX(self.root, self.plan)

    def test_incomplete_checklist(self):
        record = self.plan["papers"][0]
        path = self.root / record["note"]
        path.write_bytes(path.read_bytes().rsplit(b"\n", 1)[0])
        record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "twenty"):
            MATRIX(self.root, self.plan)

if __name__ == "__main__":
    unittest.main()
