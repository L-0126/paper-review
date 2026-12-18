"""Read selected image-only PDF pages locally. Output is not verified evidence."""

import argparse
import hashlib
import json
import re
from importlib.metadata import distribution
from pathlib import Path

import pdfplumber

MODELS = {
    "Det": "PP-OCRv6_det_small.onnx",
    "Cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    "Rec": "PP-OCRv6_rec_small.onnx",
}
LOW_SCORE = 0.90
MAX_PIXELS = 18000000
CRITICAL = re.compile(r"[\d=<>≈±∑∏∫≤≥α-ω𝐀-𝟿]|(?:fig\.|table|doi|图|表)", re.I)

def load_engine():
    from rapidocr import RapidOCR

    folder = distribution("rapidocr").locate_file("rapidocr/models")
    params = {
        "EngineConfig.onnxruntime.intra_op_num_threads": 3,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        "Global.log_level": "warning",
    }
    for stage, name in MODELS.items():
        path = folder / name
        if not path.is_file():
            raise ValueError(f"Required local model missing: {name}. No download.")
        params[f"{stage}.model_path"] = str(path)
    return RapidOCR(params=params)

def select_pages(document, selection):
    if selection == "auto":
        return [page.page_number for page in document.pages
                if len(page.chars) < 40]
    if not re.fullmatch(r"\d+(?:,\d+)*", selection):
        raise ValueError("Use auto or comma-separated page numbers, e.g. 1,4")
    pages = [int(part) for part in selection.split(",")]
    if min(pages) < 1 or max(pages) > len(document.pages):
        raise ValueError("Page out of range")
    return sorted(set(pages))

def recognize(page, engine, dpi):
    import numpy as np

    if page.width * page.height * (dpi / 72) ** 2 > MAX_PIXELS:
        raise ValueError("Page too large for selected DPI")
    image = page.to_image(resolution=dpi, antialias=True).original.convert("RGB")
    result = engine(np.asarray(image)[:, :, ::-1].copy(), text_score=0.1)
    lines = []
    if result.txts:
        for text, score, points in zip(result.txts, result.scores, result.boxes,
                                       strict=True):
            lines.append({
                "text": text, "score": round(float(score), 5),
                "low_score": bool(score < LOW_SCORE),
                "priority_review": bool(score < LOW_SCORE or CRITICAL.search(text)),
                "box_px": [[int(x), int(y)] for x, y in points],
            })
    return {"page": page.page_number, "image_px": list(image.size),
            "lines": lines, "status": "review" if lines else "unreadable"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--pages", default="auto")
    parser.add_argument("--dpi", type=int, default=168, choices=range(96, 301),
                        metavar="96..300")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise FileExistsError(args.output)
        with args.pdf.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        with pdfplumber.open(args.pdf) as document:
            pages = select_pages(document, args.pages)
            engine = load_engine() if pages else None
            records = []
            for n in pages:
                page = document.pages[n - 1]
                item = recognize(page, engine, args.dpi)
                records.append(item)
                lines = item["lines"]
                print(n, item["status"], "regions:", len(lines),
                      "low score:", sum(r["low_score"] for r in lines),
                      "priority:", sum(r["priority_review"] for r in lines))
                page.close()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        payload = {"pdf_sha256": digest, "method": "RapidOCR", "dpi": args.dpi,
                   "verified": False, "threshold": LOW_SCORE, "ocr_pages": records}
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        if not pages:
            print("No sparse text pages; use --pages to inspect specific pages.")
    except (ValueError, OSError, ImportError, RuntimeError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()
