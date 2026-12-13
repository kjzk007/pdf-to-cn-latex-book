#!/usr/bin/env python3
"""扫描件 / 图片型 PDF 的可选本地 OCR 回退脚本。

注意：本 Skill 的主流程对扫描/混合来源优先使用 MinerU API VLM。
只有用户明确同意本地 Tesseract 回退时才运行本脚本。

    python3 ocr_pages.py --pdf scan.pdf --out scan_ocr.pdf --pages 0-39 --dpi 300 --lang eng
    python3 ocr_pages.py --pdf scan.pdf --pages 0-39 --txt work/ocr.txt

依赖：系统 tesseract 及对应语言包；可用 --no-osd 跳过方向检测。
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import shutil
import subprocess
import sys
import tempfile

import pymupdf


def parse_pages(spec, total):
    if not spec:
        return list(range(total))
    pages = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return sorted({p for p in pages if 0 <= p < total})


def osd_rotate(png_path, enabled=True):
    if not enabled:
        return 0
    try:
        result = subprocess.run(
            ["tesseract", png_path, "-", "--psm", "0", "-l", "osd"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        for line in result.stdout.splitlines():
            if "Rotate:" in line:
                return int(line.split(":", 1)[1].strip())
    except Exception:
        pass
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", default="", help="输出带文字层的 PDF")
    ap.add_argument("--txt", default="", help="输出逐行文本")
    ap.add_argument("--pages", default="")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--lang", default="eng")
    ap.add_argument("--psm", default="3")
    ap.add_argument("--min-conf", type=float, default=40)
    ap.add_argument("--no-osd", action="store_true")
    args = ap.parse_args(argv)

    if not args.out and not args.txt:
        ap.error("至少指定 --out 或 --txt 之一")
    if shutil.which("tesseract") is None:
        print("缺少系统依赖 tesseract；请先完成环境预检并由用户决定是否安装。", file=sys.stderr)
        return 1

    doc = pymupdf.open(args.pdf)
    pages = parse_pages(args.pages, doc.page_count)
    texts = []
    for pno in pages:
        page = doc[pno]
        pix = page.get_pixmap(dpi=args.dpi, alpha=False)
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
        try:
            pix.save(tmp)
            rotation = osd_rotate(tmp, enabled=not args.no_osd)
            if rotation:
                page.set_rotation((page.rotation + rotation) % 360)
                pix = page.get_pixmap(dpi=args.dpi, alpha=False)
                pix.save(tmp)

            result = subprocess.run(
                ["tesseract", tmp, "stdout", "-l", args.lang, "--psm", args.psm, "tsv"],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                print(f"p{pno}: tesseract 失败：{result.stderr[-500:]}", file=sys.stderr)
                return 1
            rows = list(csv.DictReader(io.StringIO(result.stdout), delimiter="\t"))

            scale = 72.0 / args.dpi
            lines, current = [], []
            last_line = None
            for row in rows:
                if row.get("level") != "5":
                    continue
                try:
                    confidence = float(row.get("conf", "-1"))
                except ValueError:
                    continue
                if confidence < args.min_conf:
                    continue
                text = row.get("text", "")
                if not text.strip():
                    continue
                x = float(row["left"]) * scale
                y = float(row["top"]) * scale
                w = float(row["width"]) * scale
                h = float(row["height"]) * scale
                try:
                    page.insert_text((x, y + h * 0.8), text, fontsize=max(h * 0.8, 4), render_mode=3, overlay=True)
                except Exception:
                    pass
                if last_line is not None and row.get("line_num") != last_line:
                    lines.append(" ".join(current))
                    current = []
                current.append(text)
                last_line = row.get("line_num")
            if current:
                lines.append(" ".join(current))
            texts.append(f"===== PAGE {pno} =====\n" + "\n".join(lines))
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        if pno % 10 == 0:
            print(f"ocr p{pno} ...", flush=True)

    if args.out:
        doc.save(args.out, deflate=True)
        print("saved", args.out)
    if args.txt:
        os.makedirs(os.path.dirname(args.txt) or ".", exist_ok=True)
        with open(args.txt, "w", encoding="utf-8") as f:
            f.write("\n\n".join(texts))
        print("text ->", args.txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
