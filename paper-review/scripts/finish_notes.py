"""Verify a draft and create a new, optionally page-linked Markdown file."""

import argparse
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlsplit

MANIFEST = Path(__file__).resolve().parents[1] / "SKILL.md"
PAGE = re.compile(r"PDF\s*第\s*(\d+(?:\s*[-–—、]\s*\d+)*)\s*页")
CHECK = re.compile(r"^- \[([ xX])\] (.+)$", re.MULTILINE)
REASON = re.compile(r"^(原文未载|材料不足|不适用|证据冲突|尚未核对)[｜|].+")
VALUE = re.compile(r"[+−-]?\d+(?:\.\d+)?%?(?:±\d+(?:\.\d+)?%?)?")
LABEL = re.compile(
    r"^(Figure|Fig\.?|Table|图|表)\s*([A-Za-z]?\d+(?:\.\d+)*[a-zA-Z]?|[IVXLCDM]+)$",
    re.IGNORECASE,
)
COLUMN_MAP = re.compile(r"^<!--\s*pdf-x:\s*(.*?)\s*-->\s*$")
X_TOLERANCE = 8.0  # PDF points; also bounded by the nearest mapped column.
DASHES = {"-", "–", "—"}

def check_structure(text):
    spec = MANIFEST.read_text(encoding="utf-8")
    titles = re.findall(r"^### (\d+\. .+)$", spec, re.MULTILINE)
    topics = re.findall(r"^\d+\. (.+)$", spec.split("### 10. ")[-1], re.M)
    headings = re.findall(r"^## (.+)$", text, re.M)
    if len(titles) != 11 or headings != titles:
        raise ValueError("Use the eleven original ## headings in order")
    checks = CHECK.findall(text.split("## 10. ")[-1])
    if len(checks) != 20 or len(topics) != 20:
        raise ValueError("Expected twenty checklist items")
    for topic, (mark, item) in zip(topics, checks):
        if not item.startswith(topic):
            raise ValueError(f"Wrong checklist order: expected {topic}")
        detail = item[len(topic):].lstrip(" ：:")
        if mark == " " and not REASON.match(detail):
            raise ValueError(f"Missing reason or detail: {topic}")
        if mark != " " and not re.search(r"\d", detail):
            raise ValueError(f"Missing section pointer: {topic}")
    open_count = sum(mark == " " for mark, _ in checks)
    print("Sections: 11; checklist: 20; open:", open_count)

def page_numbers(locator, page_count):
    numbers = set()
    for group in locator.split("、"):
        bounds = [int(n) for n in re.split("[-–—]", group)]
        if len(bounds) > 2 or not 1 <= bounds[0] <= bounds[-1] <= page_count:
            raise ValueError(f"Invalid PDF locator: {locator}")
        numbers.update(range(bounds[0], bounds[-1] + 1))
    return numbers

def get_target(pdf, output, url):
    if url:
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname or "@" in parts.netloc:
            raise ValueError("Use the known public HTTPS PDF URL only")
        if parts.query or parts.fragment or re.search(r"[\s()<>\\]", url):
            raise ValueError("Use a public PDF URL without query or fragment")
        return url
    relative = os.path.relpath(pdf.resolve(), output.parent.resolve())
    return quote(Path(relative).as_posix(), safe="/")

def legacy_values(text):
    text = re.sub(r"(?<=\d)\s*\.\s*(?=\d)", ".", text)
    text = re.sub(r"\s*±\s*", "±", text)
    return VALUE.findall(text.replace("−", "-"))

def parse_map(text):
    tokens = text.split()
    if not tokens or not all(re.fullmatch(r"\d+(?:\.\d+)?", x) for x in tokens):
        raise ValueError("pdf-x requires one numeric center per metric")
    centers = [float(x) for x in tokens]
    if len(set(centers)) != len(centers):
        raise ValueError("Repeated column in pdf-x")
    return centers

def in_order(values, source):
    remaining = iter(source)
    return all(value in remaining for value in values)

def check_order(values, pages, line_no):
    needed = Counter(values)
    unordered = False
    for page in pages:
        if "numeric_rows" in page:
            sources = ([v for _, v in row["cells"]] for row in page["numeric_rows"])
        else:
            sources = (legacy_values(row["text"]) for row in page["rows"])
        for source in sources:
            if needed <= Counter(source):
                if not in_order(values, source):
                    unordered = True
                    continue
                return len(values)
    if unordered:
        raise ValueError(
            f"Line {line_no}: column order differs from PDF; "
            "check for swapped metrics or supply a verified pdf-x map"
        )
    print(f"REVIEW line {line_no}: values not together on one indexed row")
    return 0

def read_column(row, center, centers):
    # Do not let one wide tolerance window borrow its neighbour's number.
    other = [abs(center - x) for x in centers if x != center]
    radius = min([X_TOLERANCE] + [distance * 0.49 for distance in other])
    hits = [v for x, v in row["cells"] if abs(x - center) <= radius]
    return hits[0] if len(hits) == 1 else None

def check_columns(values, centers, headers, pages, line_no):
    if not (len(values) == len(centers) == len(headers)):
        raise ValueError(f"Line {line_no}: metric/header/pdf-x widths differ")
    if len(pages) != 1 or "numeric_rows" not in pages[0]:
        raise ValueError(f"Line {line_no}: use one page and a fresh PDF index")
    if any(not VALUE.fullmatch(v) and v not in DASHES for v in values):
        raise ValueError(f"Line {line_no}: expected a number or printed dash per metric")
    best = list(headers)
    matches = 0
    for row in pages[0]["numeric_rows"]:
        differences = []
        for header, x, value in zip(headers, centers, values):
            source = read_column(row, x, centers)
            if value != source and not (value in DASHES and source in DASHES):
                differences.append(header)
        if not differences:
            matches += 1
        if len(differences) < len(best):
            best = differences
    if not matches:
        raise ValueError(
            f"Line {line_no}: column mismatch near {', '.join(best)}; "
            "inspect original page, order and column map"
        )
    if matches > 1:
        print(f"REVIEW line {line_no}: {matches} rows agree; verify condition")
    return sum(v not in DASHES for v in values)

def check_tables(text, index, strict=False):
    pages = index["pages"]
    captions = {(c["id"], c["page"]) for c in index["captions"]}
    ordered = positioned = 0
    section = None
    centers = headers = None
    for line_no, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if line.startswith("## "):
            section = int(line.split(".")[0][3:])
        if mapping := COLUMN_MAP.fullmatch(line):
            if section != 5 or (centers and headers is None):
                raise ValueError(f"Line {line_no}: misplaced pdf-x")
            centers, headers = parse_map(mapping[1]), None
            continue
        if strict and section == 5 and "|" in line and not line.startswith("|"):
            if line.count("|") >= 2 and re.search(r"\|\s*\d", line):
                raise ValueError(f"Line {line_no}: use leading and trailing pipes")
        if not line.startswith("|") or section not in {5, 7}:
            if centers and headers is None and line.strip():
                raise ValueError(f"Line {line_no}: pdf-x must precede a table")
            if headers is not None:
                centers = headers = None
            continue
        cells = [cell.strip() for cell in line.removeprefix("|").removesuffix("|").split("|")]
        if headers is None:
            headers = cells[1:-1]
            if centers and len(centers) != len(headers):
                raise ValueError(f"Line {line_no}: wrong number of pdf-x columns")
            if section == 5:
                continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        locations = set()
        for locator in PAGE.findall(line):
            locations.update(page_numbers(locator, len(pages)))
        if section == 5:
            sources = [pages[p - 1] for p in sorted(locations)]
            clean = [re.sub(r"[\s*]", "", c).replace("−", "-") for c in cells[1:-1]]
            numbers = [v for v in clean if VALUE.fullmatch(v)]
            if centers:
                positioned += check_columns(clean, centers, headers, sources, line_no)
            elif strict and (numbers or VALUE.fullmatch(cells[-1].strip(" *"))):
                raise ValueError(f"Line {line_no}: missing pdf-x column map")
            elif numbers:
                ordered += check_order(numbers, sources, line_no)
        elif label := LABEL.fullmatch(cells[0].strip("*")):
            kind = "Table" if label[1].lower() in {"表", "table"} else "Figure"
            name = f"{kind} {label[2]}"
            if not any((name, p) in captions for p in locations):
                print(f"REVIEW line {line_no}: confirm {name} on original page")
    if centers and headers is None:
        raise ValueError("Unused pdf-x column map")
    print("Numeric cells checked by PDF x:", positioned, "; order only:", ordered)
    if ordered:
        print("Order alone cannot verify metric identity; use --strict-columns")

def link_pages(draft, args):
    index = json.loads(args.index.read_bytes())
    with args.pdf.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != index["source_sha256"]:
            raise ValueError("PDF and index do not match")
    if re.search(r"\[[^\]\n]*PDF\s*第[^\]\n]*\]\(", draft):
        raise ValueError("Start from the draft without page hyperlinks")
    target = get_target(args.pdf, args.output, args.url)
    page_count = len(index["pages"])
    check_tables(draft, index, args.strict_columns)
    draft = "".join(line for line in draft.splitlines(keepends=True)
                    if not COLUMN_MAP.fullmatch(line.strip()))

    def make_link(match):
        page_numbers(match[1], page_count)
        first = int(re.match(r"\d+", match[1])[0])
        return f"[{match[0]}]({target}#page={first})"

    result, count = PAGE.subn(make_link, draft)
    print("Linked page groups:", count)
    if not count:
        print("REVIEW: no PDF page locators; keep structural anchors if needed")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--url")
    parser.add_argument("--strict-columns", action="store_true",
                        help="Require PDF x coordinates for numeric result tables")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (bool(args.index) != bool(args.pdf)
            or ((args.url or args.strict_columns) and not args.pdf)):
        parser.error("Supply --pdf and --index together, or omit both")
    try:
        text = args.draft.read_text(encoding="utf-8-sig")
        check_structure(text)
        if args.pdf:
            text = link_pages(text, args)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(text.rstrip() + "\n")
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
