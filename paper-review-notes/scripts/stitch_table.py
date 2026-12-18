"""Restore a reviewed chain of numeric table segments without filling blank groups."""

import argparse
import hashlib
import json
import math
from pathlib import Path

def validate_chain(index, plan):
    if plan["source_sha256"] != index["source_sha256"]:
        raise ValueError("Table plan belongs to a different PDF")
    if plan.get("headers_and_units_checked") is not True:
        raise ValueError("Confirm column meanings and units on every original page")
    columns = plan["columns"]
    if not columns or len(set(columns)) != len(columns) or not plan["unit"]:
        raise ValueError("Use unique, fully expanded columns and a unit")
    labels = plan["header_tokens"]
    if len(set(labels)) < 2 or not all(labels):
        raise ValueError("Specify at least two different repeated header tokens")
    parts = plan["segments"]
    pages = [s["page"] for s in parts]
    if len(parts) < 2 or pages != list(range(pages[0], pages[0] + len(parts))):
        raise ValueError("Table pages must be consecutive and in order")
    table = plan["table"]
    for i, n in enumerate(pages):
        if not 1 <= n <= len(index["pages"]):
            raise ValueError("Invalid page")
        page = index["pages"][n - 1]
        tags = [s for s in page["table_segments"] if s["id"] == table]
        if len(tags) != 1 or tags[0]["continuation"] != (i > 0):
            raise ValueError(f"Page {n}: missing or ambiguous table identity")
        hints = iter(tags[0]["header_hint"])
        if not all(label in hints for label in labels):
            raise ValueError(f"Page {n}: header tokens missing or out of order")
        if i:
            links = [link for link in index["table_links"]
                     if link["from"] == n - 1 and link["to"] == n
                     and link["id"] == table and link["paired"]]
            if len(links) != 1:
                raise ValueError(f"Page {n}: unpaired continuation")
        if i == len(parts) - 1 and tags[0]["next_marker"]:
            raise ValueError("Unresolved continuation after final segment")

def segment_rows(page, segment, width):
    centers = segment["x"]
    n = page["page"]
    if (len(centers) != width or not all(math.isfinite(x) and x > 0 for x in centers)
            or centers != sorted(set(centers))):
        raise ValueError(f"Page {n}: invalid column map")
    low, high = segment["y"]
    rows = [r for r in page["numeric_rows"] if low <= r["y"] <= high]
    if not rows or len(rows) != segment["rows"]:
        raise ValueError(f"Page {n}: check row count and page bounds")
    text = {r["y"]: r["text"] for r in page["rows"]}
    for row in rows:
        cells = row["cells"]
        if len(cells) != width:
            raise ValueError(f"Page {n}: ambiguous row; review manually")
        for i, (actual, _) in enumerate(cells):
            nearest = [abs(x - centers[i]) * 0.49 for x in centers if x != centers[i]]
            if not math.isfinite(actual) or abs(actual - centers[i]) > min([8] + nearest):
                raise ValueError(f"Page {n}: column drift at y={row['y']}")
        yield {"page": n, "y": row["y"], "source_row": text[row["y"]],
               "cells": cells}

def stitch(index, plan):
    validate_chain(index, plan)
    rows = []
    for segment in plan["segments"]:
        page = index["pages"][segment["page"] - 1]
        rows.extend(segment_rows(page, segment, len(plan["columns"])))
    return {"plan": plan, "rows": rows, "review_groups_and_footnotes": True}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    for name in ("index", "plan", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        index = json.loads(args.index.read_text(encoding="utf-8-sig"))
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        with args.pdf.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != index["source_sha256"]:
            raise ValueError("Index belongs to a different PDF")
        table = stitch(index, plan)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(table, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        print(plan["table"], "rows:", len(table["rows"]), "per page:",
              [p["rows"] for p in plan["segments"]], "review groups and footnotes")
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
