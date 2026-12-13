#!/usr/bin/env python3
"""按已批准 Canonical G 块分流最终图片素材。

asset_source=mineru：复制 MinerU 图片资源。
asset_source=bbox：写入供 render_crops.py 使用的 CSV。
本脚本不分类、不定界、不评估图片质量；只执行批准后的确定性素材分流。

输入 CSV 必需字段：
page_index,block_id,x0,y0,x1,y1,file,crop_approved,asset_source,asset_approved
可选字段：mineru_image_path,mineru_image_sha256,merge_group,merge_order
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

from PIL import Image

TRUE_VALUES = {"true", "1", "yes"}
BBOX_FIELDS = [
    "page_index", "block_id", "x0", "y0", "x1", "y1", "file",
    "crop_approved", "merge_group", "merge_order",
]
MANIFEST_FIELDS = [
    "page_index", "block_id", "asset_source", "file", "source_path",
    "sha256", "merge_group", "merge_order",
]


def read_rows(path: Path) -> list[dict]:
    required = {
        "page_index", "block_id", "x0", "y0", "x1", "y1", "file",
        "crop_approved", "asset_source", "asset_approved",
    }
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"输入 CSV 缺列：{', '.join(sorted(missing))}")
        return list(reader)


def is_true(value: str | None) -> bool:
    return (value or "").strip().lower() in TRUE_VALUES


def safe_target(outdir: Path, name: str) -> Path:
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"非法输出路径：{name}")
    target = outdir / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def resolve_mineru_image(root: Path, value: str) -> Path:
    if not value.strip():
        raise ValueError("asset_source=mineru 但 mineru_image_path 为空")
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve()
    root_resolved = root.resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise ValueError(f"MinerU 图片路径越界：{value}")
    if not candidate.is_file():
        raise FileNotFoundError(f"MinerU 图片不存在：{candidate}")
    return candidate


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_image(path: Path) -> None:
    with Image.open(path) as image:
        image.verify()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blocks", required=True, help="已批准 G 块 CSV")
    ap.add_argument("--mineru-root", default=".", help="MinerU 解压结果根目录")
    ap.add_argument("--out-assets", default="figs", help="最终图片输出目录")
    ap.add_argument("--bbox-csv", default="bbox_figures.csv", help="bbox 回退渲染 CSV")
    ap.add_argument("--manifest", default="asset_manifest.csv", help="最终素材清单")
    args = ap.parse_args(argv)

    rows = read_rows(Path(args.blocks))
    outdir = Path(args.out_assets)
    outdir.mkdir(parents=True, exist_ok=True)
    bbox_rows = []
    manifest_rows = []

    for row in rows:
        block_id = row["block_id"].strip()
        if not is_true(row.get("crop_approved")):
            raise ValueError(f"块未批准语义图区：{block_id}")
        if not is_true(row.get("asset_approved")):
            raise ValueError(f"块未批准最终素材：{block_id}")
        source = row["asset_source"].strip().lower()
        if source not in {"mineru", "bbox"}:
            raise ValueError(f"非法 asset_source：{block_id} {source}")

        target = safe_target(outdir, row["file"].strip())
        if source == "mineru":
            src = resolve_mineru_image(Path(args.mineru_root), row.get("mineru_image_path", ""))
            expected_hash = row.get("mineru_image_sha256", "").strip().lower()
            actual_hash = sha256(src)
            if expected_hash and actual_hash != expected_hash:
                raise ValueError(f"MinerU 图片哈希不符：{block_id}")
            verify_image(src)
            shutil.copy2(src, target)
            source_path = str(src)
        else:
            bbox_rows.append({field: row.get(field, "") for field in BBOX_FIELDS})
            source_path = ""

        manifest_rows.append({
            "page_index": row["page_index"],
            "block_id": block_id,
            "asset_source": source,
            "file": str(target),
            "source_path": source_path,
            "sha256": sha256(target) if source == "mineru" else "",
            "merge_group": row.get("merge_group", ""),
            "merge_order": row.get("merge_order", ""),
        })
        print(f"{block_id}: {source} -> {target}")

    bbox_path = Path(args.bbox_csv)
    bbox_path.parent.mkdir(parents=True, exist_ok=True)
    with bbox_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=BBOX_FIELDS)
        writer.writeheader()
        writer.writerows(bbox_rows)

    manifest_path = Path(args.manifest)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(manifest_rows)

    mineru_count = sum(1 for row in rows if row["asset_source"].strip().lower() == "mineru")
    print(f"MinerU 素材 {mineru_count} 个；bbox 回退 {len(bbox_rows)} 个；清单 {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
