"""Index original passages from a local nature-reader map, not its translations."""

import argparse
import json
from collections import Counter
from pathlib import Path

def get_text(value):
    return value.strip() if isinstance(value, str) else ""

def get_page(value):
    if type(value) is int and value > 0:
        return value
    digits = get_text(value)
    if digits.isascii() and digits.isdigit() and int(digits) > 0:
        return int(digits)
    return None

def read_blocks(source):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    blocks = data.get("blocks") if isinstance(data, dict) else None
    if not isinstance(blocks, list):
        raise ValueError("Expected a nature-reader object with a blocks array")
    if not all(isinstance(block, dict) for block in blocks):
        raise ValueError("Each block must be a JSON object")
    return blocks

def extract_passages(blocks):
    identifiers = Counter(get_text(block.get("id")) for block in blocks)
    for index, block in enumerate(blocks, start=1):
        text = get_text(block.get("original_text"))
        kind = get_text(block.get("type"))
        if not text or kind.lower() == "note":
            continue

        # A repeated anchor cannot identify a passage unambiguously.
        identifier = get_text(block.get("id"))
        has_anchor = bool(identifier) and identifiers[identifier] == 1
        yield {
            "index": index,
            "id": identifier if has_anchor else None,
            "page": get_page(block.get("page")),
            "type": kind or None,
            "confidence": get_text(block.get("confidence")) or None,
            "original_text": text,
        }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args()

    try:
        blocks = read_blocks(arguments.source)
        passages = list(extract_passages(blocks))
        if not passages:
            raise ValueError("No original_text passages; check the input")

        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        with arguments.output.open("x", encoding="utf-8", newline="\n") as file:
            for passage in passages:
                file.write(json.dumps(passage, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as error:
        parser.error(str(error))

    unpaged = sum(item["page"] is None for item in passages)
    print(
        f"Originals: {len(passages)}; skipped: {len(blocks) - len(passages)}; "
        f"without a valid page: {unpaged}"
    )

if __name__ == "__main__":
    main()
