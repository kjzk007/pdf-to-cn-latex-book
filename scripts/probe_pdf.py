#!/usr/bin/env python3
"""PDF 基础探测：来源轴、文字层、整页栅格、栏数、代码与题注。"""
import argparse
import json
import re
import statistics
from pathlib import Path

import pymupdf

MONO_HINTS = (
    "mono", "courier", "consol", "lettergothic", "typewriter", "inconsolata",
    "menlo", "code", "fixed", "lucidaconsole", "dejavusansmono",
)


def is_mono(span):
    if span.get("flags", 0) & 8:
        return True
    font = span.get("font", "").lower().replace("-", "").replace(" ", "")
    return any(h in font for h in MONO_HINTS)


def page_profile(page):
    text = page.get_text("text", sort=True)
    chars = len("".join(text.split()))
    spans = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            spans.extend(line.get("spans", []))

    fonts = {}
    for span in spans:
        key = (span.get("font", ""), round(span.get("size", 0), 1))
        fonts[key] = fonts.get(key, 0) + len(span.get("text", ""))
    mono_chars = sum(len(s.get("text", "")) for s in spans if is_mono(s))
    mono_ratio = min(1.0, mono_chars / chars) if chars else 0.0

    image_info = page.get_image_info()
    page_area = max(page.rect.get_area(), 1)
    image_area = sum(pymupdf.Rect(i["bbox"]).get_area() for i in image_info) / page_area
    full_page_images = 0
    for info in image_info:
        rect = pymupdf.Rect(info["bbox"])
        if rect.get_area() / page_area >= 0.85:
            full_page_images += 1
    full_page_image_ratio = 1.0 if full_page_images else image_area

    blocks = [
        pymupdf.Rect(b["bbox"])
        for b in page.get_text("dict")["blocks"]
        if b.get("type") == 0 and b["bbox"][3] > 60 and b["bbox"][1] < page.rect.height - 50
    ]
    width = page.rect.width
    wide = [b for b in blocks if b.width > 0.5 * width]
    right = [b for b in blocks if b.x0 > 0.45 * width and b.width < 0.5 * width]
    cols = 2 if len(right) >= 0.3 * max(len(blocks), 1) and len(wide) <= 0.2 * max(len(blocks), 1) else 1

    if full_page_images:
        kind = "scanned"
    elif chars > 200 and image_area < 0.55:
        kind = "native"
    elif chars < 50 and image_info:
        kind = "scanned"
    elif chars > 200:
        kind = "mixed"
    else:
        kind = "unknown"

    return {
        "chars": chars,
        "fonts": sorted(((f[0], f[1], n) for f, n in fonts.items()), key=lambda t: -t[2])[:6],
        "mono_ratio": round(mono_ratio, 3),
        "image_area_ratio": round(image_area, 3),
        "full_page_image": bool(full_page_images),
        "full_page_image_ratio": round(full_page_image_ratio, 3),
        "drawings": len(page.get_drawings()),
        "kind": kind,
        "cols": cols,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--sample", type=int, default=12)
    parser.add_argument("--json", default="preflight.json")
    args = parser.parse_args()

    doc = pymupdf.open(args.pdf)
    if doc.needs_pass:
        raise SystemExit("PDF 已加密，请先向用户索取密码或未加密副本。")
    page_count = doc.page_count
    step = max(1, page_count // args.sample)
    indices = list(range(0, page_count, step))[: args.sample]
    profiles = {i: page_profile(doc[i]) for i in indices}

    kinds = [p["kind"] for p in profiles.values()]
    native_ratio = kinds.count("native") / max(len(kinds), 1)
    scanned_ratio = kinds.count("scanned") / max(len(kinds), 1)
    if scanned_ratio >= 0.5:
        source_axis = "scanned"
    elif native_ratio >= 0.8:
        source_axis = "native"
    else:
        source_axis = "mixed_source"

    caption_patterns = {"Figure N.M": 0, "Fig. N": 0, "Table N.M": 0, "表 N": 0, "图 N": 0}
    for index in indices:
        for block in doc[index].get_text("dict")["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                text = "".join(s.get("text", "") for s in line.get("spans", [])).strip()
                if re.match(r"Figure\s+\d", text):
                    caption_patterns["Figure N.M"] += 1
                elif re.match(r"Fig\.\s*\d", text):
                    caption_patterns["Fig. N"] += 1
                elif re.match(r"Table\s+\d", text):
                    caption_patterns["Table N.M"] += 1
                elif re.match(r"表\s*\d", text):
                    caption_patterns["表 N"] += 1
                elif re.match(r"图\s*\d", text):
                    caption_patterns["图 N"] += 1

    summary = {
        "pages": page_count,
        "source_axis": source_axis,
        "native_ratio": round(native_ratio, 3),
        "scanned_ratio": round(scanned_ratio, 3),
        "median_chars": int(statistics.median([p["chars"] for p in profiles.values()])),
        "mono_pages": sum(1 for p in profiles.values() if p["mono_ratio"] > 0.15),
        "cols_2": sum(1 for p in profiles.values() if p["cols"] == 2),
        "captions": {k: v for k, v in caption_patterns.items() if v},
        "toc_entries": len(doc.get_toc(simple=True)),
        "page_size": [round(doc[0].rect.width, 2), round(doc[0].rect.height, 2)],
        "pages_profile": {str(i): profiles[i] for i in indices},
    }
    Path(args.json).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\n来源轴：{source_axis}")


if __name__ == "__main__":
    main()
