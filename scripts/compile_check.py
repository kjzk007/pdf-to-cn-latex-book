#!/usr/bin/env python3
"""编译 + 体检：两次 xelatex（目录、交叉引用要跑两遍），报错定位到 .log 的上下文，
统计 overfull（文字冲出边界），给出页数，并把若干页渲染成 PNG 供肉眼验收。

    python3 compile_check.py --dir book --main main.tex --samples 3,17,40 --samples-out qa/pages

默认门禁：0 error、0 missing file、0 overfull hbox。可用 --max-overfull 放宽。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys


def run(cmd, cwd, env=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env)


def parse_samples(spec, total):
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
    return sorted({p for p in pages if 1 <= p <= total})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="book")
    ap.add_argument("--main", default="main.tex")
    ap.add_argument("--engine", default="xelatex")
    ap.add_argument("--samples", default="", help="1-based 页号或区间，如 3,17-20,40")
    ap.add_argument("--samples-out", default="qa/pages", help="样本 PNG 输出目录（相对 --dir）")
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--max-overfull", type=int, default=0, help="允许的 Overfull hbox 数量，默认 0")
    args = ap.parse_args(argv)

    bookdir = os.path.abspath(args.dir)
    env = dict(os.environ, TEXINPUTS="", shell_escape="1")
    for _ in range(2):
        result = run([args.engine, "-shell-escape", "-interaction=nonstopmode", args.main], bookdir, env)
        if result.returncode not in (0, 1):
            print("编译器返回异常：", result.returncode, result.stdout[-800:])
            return 1

    log = os.path.join(bookdir, os.path.splitext(args.main)[0] + ".log")
    if not os.path.exists(log):
        print("找不到 log，编译可能没真正启动")
        return 1
    with open(log, errors="ignore") as f:
        text = f.read()

    errors = [m.start() for m in re.finditer(r"\n! ", text)]
    print(f"错误数：{len(errors)}")
    for pos in errors[:5]:
        print("-" * 60)
        print(text[pos : pos + 400].strip())

    overfull = len(re.findall(r"Overfull \\hbox", text))
    underfull = len(re.findall(r"Underfull \\hbox", text))
    missing = sorted(set(re.findall(r"File `([^']+)' not found", text)))
    print(f"Overfull \\hbox：{overfull}　Underfull：{underfull}")
    if missing:
        print("缺文件：", missing[:10])

    pdf = os.path.join(bookdir, os.path.splitext(args.main)[0] + ".pdf")
    if not os.path.exists(pdf):
        print("找不到生成的 PDF：", pdf)
        return 1
    try:
        import pymupdf

        doc = pymupdf.open(pdf)
        print(f"页数：{doc.page_count}")
        if args.samples:
            requested = []
            for part in args.samples.split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    a, b = part.split("-", 1)
                    requested.extend(range(int(a), int(b) + 1))
                else:
                    requested.append(int(part))
            valid = set(parse_samples(args.samples, doc.page_count))
            invalid = sorted({p for p in requested if p not in valid})
            if invalid:
                print("忽略越界样本页：", invalid)
            outdir = os.path.join(bookdir, args.samples_out)
            os.makedirs(outdir, exist_ok=True)
            for page_no in sorted(valid):
                out = os.path.join(outdir, f"check_{page_no}.png")
                doc[page_no - 1].get_pixmap(dpi=args.dpi, alpha=False).save(out)
                print("渲染", out)
    except Exception as exc:
        print("无法读取 PDF：", exc)
        return 1

    if errors:
        return 2
    if missing or overfull > args.max_overfull:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
