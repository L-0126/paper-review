"""Build an additional evidence matrix from checked notes and explicit AI judgments."""

import argparse
import hashlib
import html
import json
import re
import runpy
import unicodedata
from pathlib import Path
from urllib.parse import quote

CHECK = runpy.run_path(str(Path(__file__).with_name("finish_notes.py")))

def plain(value):
    # Do not propagate embedded links to private PDF paths, HTML or images.
    value = re.sub(r"!?\[([^]\n]*)\]\([^)\n]*\)", r"\1", value)
    value = html.escape(" ".join(value.split()), quote=False)
    value = value.replace("[", "&#91;").replace("]", "&#93;").replace("|", "｜")
    if not value:
        raise ValueError("Empty evidence or missing locator")
    return value

def field(section, key):
    hits = []
    for line in section.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0].strip("* ") == key:
            if len(cells) != 3:
                raise ValueError(f"Expected three cells for {key}")
            hits.append((plain(cells[1]), plain(cells[2])))
    if len(hits) != 1:
        raise ValueError(f"Missing or duplicate source row: {key}")
    return hits[0]

def read_paper(folder, record):
    name = record["note"]
    if not re.fullmatch(r"(?:[\w-]+/)?[\w.-]+\.md", name, re.IGNORECASE):
        raise ValueError("Supply a relative Markdown name within the output folder")
    path = (folder / name).resolve(strict=True)
    if not path.is_relative_to(folder) or not path.is_file():
        raise ValueError("Note outside output folder")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"Note changed or misassigned: {name}")
    text = data.decode("utf-8-sig").replace("\r\n", "\n")
    CHECK["check_structure"](text)
    summary, metadata, _ = re.split(r"^## [12]\. ", text, maxsplit=2, flags=re.M)
    title, _ = field(metadata, "论文标题")
    evidence, location = field(summary, "关键证据（原文）")
    boundary, _ = field(summary, "引用边界（AI评价）")
    gaps = [item.split("：")[0] for mark, item in CHECK["CHECK"].findall(
        text.split("## 10. ")[-1]) if mark == " "]
    return title, evidence, location, boundary, gaps

def build_matrix(folder, plan):
    if len(plan["papers"]) < 2:
        raise ValueError("Provide at least two papers")
    lines = ["# 横向证据矩阵", "", "**综述问题**：" + plain(plan["question"]), "",
             "原文证据与定位取自各篇第 0 节。点击篇名代号查看原始条件及第 10 节未勾选原因。", "",
             "| 论文 | 对照与可比性（AI评价） | 关键证据（原文转述） | 定位 | 引用边界（AI评价） |",
             "|---|---|---|---|---|"]
    sources, titles, links = [], set(), {}
    for record in plan["papers"]:
        key = record["id"]
        if not re.fullmatch(r"[\w-]+", key) or key in links:
            raise ValueError("Use unique short IDs")
        title, evidence, location, boundary, gaps = read_paper(folder, record)
        identity = re.sub(r"\W+", "", unicodedata.normalize("NFKC", title)).casefold()
        if not identity or identity in titles or title in {"未报告", "无法判断"}:
            raise ValueError("Missing or duplicate paper title; check versions")
        titles.add(identity)
        links[key] = f"[{key}]({quote(record['note'])})"
        lines.append(f"| {links[key]} | {plain(record['design'])} | {evidence} "
                     f"| {location} | {boundary} |")
        status = plain("、".join(gaps)) if gaps else "无"
        sources.append(f"- {links[key]} · {title}。自检留空：{status}。")
    lines.extend(["", "## 横向解读（AI评价）", ""])
    if not plan["comparisons"]:
        raise ValueError("Provide an explicit comparison or explain why not comparable")
    for comparison in plan["comparisons"]:
        ids = comparison["sources"]
        if (not isinstance(ids, list) or len(set(ids)) < 2
                or len(set(ids)) != len(ids) or not set(ids) <= links.keys()):
            raise ValueError("Each comparison needs at least two distinct known papers")
        refs = "、".join(links[key] for key in ids)
        lines.append(f"- {plain(comparison['text'])}（{refs}）")
    return "\n".join(lines + ["", "## 论文索引与自检缺口", "", *sources, ""])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        result = build_matrix(args.output.parent.resolve(), plan)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(result)
        print("Papers:", len(plan["papers"]), "comparisons:", len(plan["comparisons"]))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
