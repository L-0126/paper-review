"""Index local PDF text, table continuations and numbered equation candidates."""

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import pdfplumber

NUMBER = r"[A-Za-z]?\d+(?:\.\d+)*[a-zA-Z]?|[IVXLCDM]+"
CAPTION = re.compile(
    rf"^(Figure|Fig\.?|Table|图|表)\s*({NUMBER})"
    r"(?:\s*[:：]|\.(?=\s|$)|[、。]|\s+(?=[\u3400-\u9fff])|$)\s*(.*)",
    re.I,
)
CONTINUED = re.compile(
    rf"^(?:(?:Table|表)\s*({NUMBER})\s*[:.()\s–—-]*(?:cont(?:inued|\.)|续)"
    rf"|续表\s*({NUMBER}))", re.I,
)
NEXT = re.compile(r"(?:continued\s+on\s+(?:the\s+)?next\s+page|续下页|下页续)", re.I)
EQUATION = re.compile(r"[(（](\d{1,3}(?:\.\d+)*[a-z]?)[)）][.,]?$")
MATH = re.compile(r"[=∑∫≈±≤≥∈∥∏≔√]|\\(?:sum|frac)|\b(?:max|log|softmax)\(")
MARKER = re.compile(r"[\x00-\x08\x0b-\x1f\u2713-\u2718☐☑☒●○✗✘�]|\(cid:\d+\)")
VALUE = re.compile(r"[+-]?\d+(?:\.\d+)?%?(?:±\d+(?:\.\d+)?%?)?")
ROW_HEIGHT = 2.6
MAX_RENDER_PIXELS = 18000000

def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())

def by_y(words):
    line = []
    for word in sorted(words, key=lambda w: (w["y"], w["x0"])):
        if line and word["y"] - line[0]["y"] > ROW_HEIGHT:
            yield sorted(line, key=lambda w: w["x0"])
            line = []
        line.append(word)
    if line:
        yield sorted(line, key=lambda w: w["x0"])

def get_words(page):
    words = page.extract_words(x_tolerance=1.6, y_tolerance=3.9)
    for w in words:
        w["text"] = normalize(w["text"])
        w["y"] = (w["top"] + w["bottom"]) / 2
    return words

def row_cells(line):
    parts = []
    for word in line:
        left, right = word["x0"], word["x1"]
        value = word["text"].replace("−", "-")
        if parts and left - parts[-1][1] <= 5:
            start, _, last = parts[-1]
            # Some embedded fonts expose each digit as its own word.
            adjacent = (-0.4 <= left - parts[-1][1] <= 0.6
                        and re.fullmatch(r"[-+.\d]+", last)
                        and re.fullmatch(r"[.\d]+", value))
            if adjacent or value.startswith(("±", "%")) or last.endswith("±"):
                parts[-1] = (start, right, last + value)
                continue
        parts.append((left, right, value))
    return [[round((left + right) / 2, 1), value]
            for left, right, value in parts
            if VALUE.fullmatch(value) or value in {"-", "—", "–"}]

def line_text(words):
    return " ".join(w["text"] for w in words)

def split_line(line):
    run = []
    for w in line:
        if run and w["x0"] - run[-1]["x1"] > 10:
            yield run
            run = []
        run.append(w)
    if run:
        yield run

def text_runs(lines):
    result = []
    for line in lines:
        for run in split_line(line):
            box = [run[0]["x0"], min(w["top"] for w in run), run[-1]["x1"],
                   max(w["bottom"] for w in run)]
            result.append((line_text(run), [round(p, 1) for p in box]))
    return result

def caption_lines(runs, i, content):
    # A caption can wrap, or the number can occupy its own line.
    original = runs[i][1]
    left, top, right, bottom = original
    tall = bottom - top
    pieces = [content] if content else []
    for text, box in runs[i + 1:]:
        x, y, end, low = box
        if y > bottom + 4.5 or len(pieces) >= 10:
            break
        if y < bottom - 2 or end < left or x > right:
            continue
        if abs(x - left) > 10 and abs(x + end - left - right) > 26:
            continue
        if CAPTION.match(text) or low - y > tall * 1.24 or NEXT.search(text):
            break
        pieces.append(text)
        bottom = low
        left, right = min(x, left), max(end, right)
    return " ".join(pieces), [left, top, right, bottom]

def captions_on_page(runs, number):
    captions, continuations = [], []
    for i, (text, bbox) in enumerate(runs):
        if marker := CONTINUED.match(text):
            key = marker[1] or marker[2]
            continuations.append({"id": f"Table {key}", "bbox": bbox, "marker": text})
            continue
        match = CAPTION.match(text)
        if not match:
            continue
        prefix, key, content = match.groups()
        kind = "Table" if prefix.lower() in {"table", "表"} else "Figure"
        if i and kind == "Figure" and prefix == "Fig.":
            # Other-column text can intervene between two lines of one paragraph.
            prev = next((s for s, b in reversed(runs[max(0, i - 8):i])
                         if abs(b[0] - bbox[0]) < 3 and 0 <= bbox[1] - b[3] < 3), "")
            if len(prev) > 42 and not prev.endswith((".", "。")):
                continue
        title, region = caption_lines(runs, i, content)
        captions.append({"id": f"{kind} {key}", "page": number,
                         "caption": title, "bbox": region})
    return captions, continuations

def locate_equations(page, words, candidates):
    width, height = float(page.width), float(page.height)
    for word in words:
        match = EQUATION.search(word["text"])
        if not match:
            continue
        x, y = word["x1"], word["y"]
        left_half = 0.36 * width <= x <= 0.51 * width
        start = 0
        if x > width * 0.72:
            # Prefer a full-width crop unless a gutter separates two columns.
            gutter = [w for w in words if abs(w["y"] - y) < 34
                      and w["x0"] < width * 0.50 < w["x1"]]
            if not gutter and any(w["x0"] < width * 0.4 and
                                  abs(w["y"] - y) < 15 for w in words):
                start = width * 0.48
        end = width * 0.51 if left_half else width
        close = [w for w in words if start <= w["x0"] < end
                 and abs(w["y"] - y) <= 12]
        rightmost = not any(w["x0"] > x + 1 and abs(w["y"] - y) < 4 for w in close)
        context = " ".join(line_text(row) for row in by_y(close))
        math = bool(MATH.search(context))
        edge = left_half or x > width * 0.69
        if not math and not (edge and rightmost):
            continue
        candidates[match[1]].append({
            "page": page.page_number, "right": round(x, 1), "math": math,
            "eligible": bool(edge and rightmost and math),
            "context": context[:260],
            "bbox": [round(start, 1), max(0, round(y - 36, 1)),
                     round(end, 1), min(height, round(y + 36, 1))],
        })

def resolve_equations(candidates):
    equations, review = [], {}
    for number, hits in candidates.items():
        eligible = [h for h in hits if h["eligible"]]
        if len(eligible) == 1:
            equations.append({"id": f"Equation {number}", **eligible[0]})
        if len(eligible) != 1 or len(hits) > 1:
            review[number] = hits
    return sorted(equations, key=lambda item: (
        item["page"], item["bbox"][0], item["bbox"][1]
    )), review

def header_hint(runs, y, limit):
    return [text for text, box in runs if y - 1 <= box[1] <= limit
            and len(text) > 1 and not NEXT.search(text)][-12:]

def record_segments(info, previous, runs, tables, continued, chains):
    # A continuation is a candidate, never authorization to transfer a row label.
    n = info["page"]
    next_marks = [box for text, box in runs if NEXT.search(text)]
    info["continues_hint"] = bool(next_marks)
    segments = []
    tags = sorted(tables + continued, key=lambda item: item["bbox"][1])
    for i, tag in enumerate(tags):
        start = tag["bbox"][3]
        top = next((r["y"] for r in info["numeric_rows"]
                    if r["y"] > start and len(r["cells"]) >= 2), start + 60)
        header = header_hint(runs, start, min(start + 120, top - 6))
        end = tags[i + 1]["bbox"][1] if i + 1 < len(tags) else float("inf")
        segments.append({"id": tag["id"], "page": n, "header_hint": header,
                         "continuation": "marker" in tag,
                         "next_marker": any(start < b[1] < end for b in next_marks)})
    info["table_segments"] = segments
    for current in segments:
        if not current["continuation"]:
            continue
        prior = [s for s in previous if s["id"] == current["id"] and s["next_marker"]]
        link = {"id": current["id"], "from": n - 1, "to": n,
                "paired": len(prior) == 1, "review_required": True}
        if len(prior) == 1:
            link["repeated_labels"] = sorted(set(prior[0]["header_hint"]) &
                                              set(current["header_hint"]))
        chains.append(link)
    return segments

def ensure_size(page, dpi):
    if page.width * page.height * (dpi / 72) ** 2 > MAX_RENDER_PIXELS:
        raise ValueError("Page too large to render safely at this resolution")

def crop_equations(document, equations, directory):
    directory.mkdir(parents=True, exist_ok=False)
    for eq in equations:
        page = document.pages[eq["page"] - 1]
        ensure_size(page, 180)
        image = page.crop(tuple(eq["bbox"]), strict=False).to_image(
            resolution=180, antialias=True
        ).original
        filename = eq["id"].replace(" ", "-") + f"-p{eq['page']}.png"
        image.save(directory / filename)
        eq["preview"] = filename

def analyze_page(page, candidates):
    words = get_words(page)
    lines = list(by_y(words))
    runs = text_runs(lines)
    captions, continued = captions_on_page(runs, page.page_number)
    locate_equations(page, words, candidates)
    info = {"page": page.page_number, "text_chars": sum(len(w["text"]) for w in words),
            "rows": [], "numeric_rows": []}
    for line in lines:
        y = round(line[0]["y"], 1)
        text = line_text(line)
        marks = [round((w["x0"] + w["x1"]) / 2, 1) for w in line if MARKER.search(w["text"])]
        if marks or re.search(r"\d", text):
            row = {"y": y, "text": text}
            if marks:
                row["symbol_x"] = marks
            info["rows"].append(row)
        if cells := row_cells(line):
            info["numeric_rows"].append({"y": y, "cells": cells})
    return info, runs, captions, continued

def build_index(source, previews=None):
    captions, pages, chains, prior = [], [], [], []
    candidates = defaultdict(list)
    with pdfplumber.open(source) as document:
        for page in document.pages:
            info, runs, found, continued = analyze_page(page, candidates)
            tables = [c for c in found if c["id"].startswith("Table ")]
            prior = record_segments(info, prior, runs, tables, continued, chains)
            pages.append(info)
            captions.extend(found)
            page.close()
        equations, review = resolve_equations(candidates)
        if previews:
            crop_equations(document, equations, previews)
    counts = Counter(item["id"] for item in captions)
    paired = {link["from"] for link in chains if link["paired"]}
    unpaired = [{"from": p["page"], "to": p["page"] + 1 if p != pages[-1] else None,
                 "status": "verify adjacent pages manually; no automatic assignment"}
                for p in pages if p["continues_hint"] and p["page"] not in paired]
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "source_sha256": digest, "pages": pages, "captions": captions,
        "duplicate_captions": [k for k, count in counts.items() if count > 1],
        "equations": equations, "review_equations": review, "table_links": chains,
        "unpaired_table_hints": unpaired,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--previews", type=Path, help="New directory for equation crops")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise FileExistsError(args.output)
        index = build_index(args.pdf, args.previews)
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(index, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    pages = index["pages"]
    print("Pages:", len(pages), "captions:", len(index["captions"]))
    print("Duplicate captions:", index["duplicate_captions"])
    print("Equation candidates:", [(e["id"], e["page"]) for e in index["equations"]])
    print("Review numbers:", list(index["review_equations"]))
    print("Continuation candidates:", index["table_links"])
    print("Unpaired next-page hints:", index["unpaired_table_hints"])
    print("No text layer:", [p["page"] for p in pages if not p["text_chars"]])

if __name__ == "__main__":
    main()
