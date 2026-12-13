#!/usr/bin/env python3
"""按 Canonical Block 已批准的 G bbox 渲染裁图。

本脚本只做确定性渲染：不识别图题、不分类正文、不重新计算图区、不输出质量评分。
输入 CSV 必需字段：page_index,block_id,x0,y0,x1,y1,file,crop_approved
可选字段：merge_group,merge_order（跨页图分组与顺序；本脚本只分别渲染，不自动拼接）
页码为 0-based；bbox 为 PDF pt 坐标，原点左上。

示例：
    python3 scripts/render_crops.py --pdf book.pdf --blocks approved_figures.csv \
        --out book/figs --dpi 300 --manifest book/figs/render_manifest.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pymupdf


def read_blocks(path: str) -> list[dict]:
    required = {"page_index", "block_id", "x0", "y0", "x1", "y1", "file", "crop_approved"}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"blocks CSV 缺列：{', '.join(sorted(missing))}")
        return list(reader)


def safe_output_path(outdir: Path, name: str) -> Path:
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"非法输出路径：{name}")
    path = outdir / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--blocks", required=True, help="已批准 G bbox 的 CSV")
    ap.add_argument("--out", default="figs")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--manifest", default="")
    args = ap.parse_args(argv)

    if args.dpi <= 0:
        ap.error("--dpi 必须为正数")

    doc = pymupdf.open(args.pdf)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    rows = read_blocks(args.blocks)
    rendered = []

    for row in rows:
        if row["crop_approved"].strip().lower() not in {"true", "1", "yes"}:
            raise ValueError(f"块未批准裁图：{row['block_id']}")
        page_index = int(row["page_index"])
        if not 0 <= page_index < doc.page_count:
            raise ValueError(f"page_index 越界：{page_index}")
        page = doc[page_index]
        rect = pymupdf.Rect(float(row["x0"]), float(row["y0"]), float(row["x1"]), float(row["y1"]))
        if rect.is_empty or rect.width <= 0 or rect.height <= 0:
            raise ValueError(f"空 bbox：{row['block_id']} {rect}")
        if not (page.rect + (-0.01, -0.01, 0.01, 0.01)).contains(rect):
            raise ValueError(f"bbox 超出页面：{row['block_id']} {rect} page={page.rect}")

        output = safe_output_path(outdir, row["file"].strip())
        page.get_pixmap(clip=rect, dpi=args.dpi, alpha=False).save(output)
        rendered.append(
            {
                "page_index": page_index,
                "block_id": row["block_id"],
                "bbox": f"{rect.x0:.3f},{rect.y0:.3f},{rect.x1:.3f},{rect.y1:.3f}",
                "file": str(output),
                "merge_group": row.get("merge_group", ""),
                "merge_order": row.get("merge_order", ""),
            }
        )
        print(f"p{page_index} {row['block_id']} -> {output}")

    if args.manifest:
        manifest = Path(args.manifest)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        with open(manifest, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["page_index", "block_id", "bbox", "file", "merge_group", "merge_order"])
            writer.writeheader()
            writer.writerows(rendered)

    print(f"渲染 {len(rendered)} 个已批准图区 -> {outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
