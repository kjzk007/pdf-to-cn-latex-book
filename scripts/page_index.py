#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""杂志分类 PDF：可配置分栏、幅面与 DPI，每页标注类别与处理建议。"""
from __future__ import annotations

import argparse
import io
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont

DEFAULT_SHEET = (1191, 842)  # A3 横向，单位 pt
DEFAULT_DPI = 150
DEFAULT_COLS = 3
DEFAULT_PAD = 24
DEFAULT_GAP = 18
DEFAULT_THUMB_W = 360
DEFAULT_LABEL_H = 118


def load_font(size, bold=False, explicit=""):
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(
        [
            # Linux
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            # Windows
            "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf" if bold else "C:/Windows/Fonts/simsun.ttc",
            # macOS
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/Library/Fonts/Arial Unicode.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    raise RuntimeError("找不到支持中文的字体；请用 --font / --font-bold 显式指定字体文件。")


def read_labels(path):
    labels = {}
    with open(path, encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3:
                raise ValueError(f"labels 第 {lineno} 行少于 3 列")
            page = int(parts[0])
            labels[page] = {
                "class": parts[1].strip(),
                "action": parts[2].strip(),
                "evidence": parts[3].strip() if len(parts) > 3 else "",
                "reason": parts[4].strip() if len(parts) > 4 else "",
            }
    return labels


def wrap_text(text, font, max_width, draw):
    lines, current = [], ""
    for char in text:
        candidate = current + char
        if draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--chars-below", type=int, default=600)
    parser.add_argument("--labels")
    parser.add_argument("--out", default="杂志分类PDF.pdf")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dpi", type=int, default=DEFAULT_DPI)
    parser.add_argument("--sheet-width", type=float, default=DEFAULT_SHEET[0], help="分类页宽度，单位 pt")
    parser.add_argument("--sheet-height", type=float, default=DEFAULT_SHEET[1], help="分类页高度，单位 pt")
    parser.add_argument("--columns", type=int, default=DEFAULT_COLS)
    parser.add_argument("--pad", type=float, default=DEFAULT_PAD)
    parser.add_argument("--gap", type=float, default=DEFAULT_GAP)
    parser.add_argument("--thumb-width", type=float, default=DEFAULT_THUMB_W)
    parser.add_argument("--label-height", type=float, default=DEFAULT_LABEL_H)
    parser.add_argument("--font", default="", help="常规字体文件路径；不传则自动查找 Noto/DejaVu")
    parser.add_argument("--font-bold", default="", help="粗体字体文件路径")
    args = parser.parse_args(argv)

    if args.dpi <= 0 or args.columns <= 0 or args.sheet_width <= 0 or args.sheet_height <= 0:
        parser.error("dpi、columns、sheet-width、sheet-height 必须为正数")

    doc = pymupdf.open(args.pdf)
    chars = [len(page.get_text("text", sort=True).strip()) for page in doc]
    if args.list:
        for page_number, count in enumerate(chars, 1):
            if count < args.chars_below:
                print(f"{page_number}\t{count}\t\t\t")
        return 0

    labels = read_labels(args.labels) if args.labels else {}
    items = []
    for page_number, count in enumerate(chars, 1):
        if args.labels:
            if page_number not in labels:
                continue
            item = {"page": page_number, "chars": count, **labels[page_number]}
        elif count == 0:
            item = {"page": page_number, "chars": count, "class": "纯图页", "action": "不翻译", "evidence": "高", "reason": "整页图片，文字极少"}
        elif count < args.chars_below:
            item = {"page": page_number, "chars": count, "class": "待分拣", "action": "待用户决定", "evidence": "低", "reason": "低文字页，需要确认"}
        else:
            continue
        items.append(item)

    if not items:
        raise SystemExit("没有需要进入分类 PDF 的页面。")

    scale = args.dpi / 72.0
    width_px = int(args.sheet_width * scale)
    height_px = int(args.sheet_height * scale)
    font_scale = args.dpi / DEFAULT_DPI
    title_font = load_font(max(12, int(28 * font_scale)), bold=True, explicit=args.font_bold)
    label_font = load_font(max(10, int(22 * font_scale)), bold=True, explicit=args.font_bold)
    body_font = load_font(max(9, int(18 * font_scale)), explicit=args.font)
    small_font = load_font(max(8, int(16 * font_scale)), explicit=args.font)
    pages = []

    for start in range(0, len(items), args.columns):
        canvas = Image.new("RGB", (width_px, height_px), "white")
        draw = ImageDraw.Draw(canvas)
        draw.text((args.pad * scale, 18 * scale), f"杂志分类 PDF · {len(items)} 个决策页", font=title_font, fill=(20, 20, 20))
        cell_w = (args.sheet_width - 2 * args.pad - (args.columns - 1) * args.gap) / args.columns
        top = 64
        max_thumb_h = args.sheet_height - top - args.label_height - args.pad
        if max_thumb_h <= 0:
            parser.error("label-height 过大，分类页没有足够空间放原版页面")

        for column, item in enumerate(items[start : start + args.columns]):
            page = doc[item["page"] - 1]
            ratio = page.rect.height / page.rect.width
            thumb_w = min(cell_w, args.thumb_width, max_thumb_h / ratio)
            thumb_h = thumb_w * ratio
            x0 = args.pad + column * (cell_w + args.gap)
            y0 = top
            pix = page.get_pixmap(dpi=args.dpi, alpha=False)
            image = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
            image = image.resize((int(thumb_w * scale), int(thumb_h * scale)), Image.Resampling.LANCZOS)
            canvas.paste(image, (int(x0 * scale), int(y0 * scale)))
            draw.rectangle(
                [x0 * scale, y0 * scale, (x0 + thumb_w) * scale, (y0 + thumb_h) * scale],
                outline=(150, 150, 150),
                width=2,
            )

            label_y = y0 + thumb_h + 10
            draw.text((x0 * scale, label_y * scale), f"p{item['page']} ·【{item['class']}】{item['action']}", font=label_font, fill=(15, 15, 15))
            evidence = f"证据等级：{item['evidence'] or '未标注'}"
            draw.text((x0 * scale, (label_y + 30) * scale), evidence, font=small_font, fill=(90, 90, 90))
            reason_lines = wrap_text(item["reason"], body_font, cell_w * scale, draw)[:3]
            for index, line in enumerate(reason_lines):
                draw.text((x0 * scale, (label_y + 54 + index * 24) * scale), line, font=body_font, fill=(45, 45, 45))

        pages.append(canvas)

    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(output, save_all=True, append_images=pages[1:], resolution=args.dpi)
    print(f"wrote {output} ({len(pages)} 页分类 PDF，{len(items)} 个原版页面，{args.dpi} DPI)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
