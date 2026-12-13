#!/usr/bin/env python3
"""MinerU 精准解析 API（VLM 模式）批量提交、轮询和下载。

Key 只从环境变量读取，不写入文件或日志。
"""
import argparse
import json
import os
import time
import zipfile
from pathlib import Path

import pymupdf
import requests

API = "https://mineru.net/api/v4"
MAX_PAGES = 200
MAX_BYTES = 200 * 1024 * 1024


def get_token(token_env):
    token = os.environ.get(token_env, "").strip()
    if not token:
        raise SystemExit(f"环境变量 {token_env} 未设置；请向用户索取 MinerU API Token。")
    return token


def headers(token):
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def validate_pdf(path):
    doc = pymupdf.open(path)
    pages = doc.page_count
    size = path.stat().st_size
    if pages > MAX_PAGES:
        raise SystemExit(f"PDF 共 {pages} 页，超过 {MAX_PAGES} 页上限；请先合并为多个批次。")
    if size > MAX_BYTES:
        raise SystemExit(f"PDF 大小 {size} 字节，超过 {MAX_BYTES} 字节上限；请先拆分批次。")


def request_json(method, url, token, **kwargs):
    response = requests.request(method, url, headers=headers(token), timeout=90, **kwargs)
    response.raise_for_status()
    return response.json()


def submit(token, pdf, data_id):
    payload = {
        "files": [{"name": pdf.name, "data_id": data_id}],
        "model_version": "vlm",
        "enable_formula": True,
        "enable_table": True,
        "language": "en",
        "is_ocr": False,
        "extra_formats": ["latex"],
    }
    data = request_json("POST", f"{API}/file-urls/batch", token, json=payload)
    if data.get("code") != 0:
        raise RuntimeError(f"MinerU 提交失败：{data.get('msg', data)}")
    return data["data"]["batch_id"], data["data"]["file_urls"][0]


def upload(upload_url, pdf):
    with open(pdf, "rb") as handle:
        response = requests.put(upload_url, data=handle, timeout=300)
    response.raise_for_status()


def poll(token, batch_id, timeout=1800, interval=5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        data = request_json("GET", f"{API}/extract-results/batch/{batch_id}", token)
        if data.get("code") != 0:
            raise RuntimeError(f"MinerU 查询失败：{data.get('msg', data)}")
        item = data["data"]["extract_result"][0]
        state = item.get("state")
        print(f"state={state} progress={item.get('extract_progress', '')}", flush=True)
        if state == "done":
            return item
        if state == "failed":
            raise RuntimeError(f"MinerU 解析失败：{item.get('err_msg', item)}")
        time.sleep(interval)
    raise TimeoutError(f"MinerU 批次 {batch_id} 轮询超时")


def download_and_extract(item, out_dir):
    zip_url = item["full_zip_url"]
    response = requests.get(zip_url, timeout=300)
    response.raise_for_status()
    zip_path = out_dir / "mineru_result.zip"
    zip_path.write_bytes(response.content)
    extract_dir = out_dir / "result"
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(extract_dir)
    return zip_path, extract_dir


def run(args):
    token = get_token(args.token_env)
    pdf = Path(args.pdf)
    if not pdf.exists():
        raise SystemExit(f"PDF 不存在：{pdf}")
    validate_pdf(pdf)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    batch_id, upload_url = submit(token, pdf, args.data_id)
    (out_dir / "batch_id.txt").write_text(batch_id, encoding="utf-8")
    upload(upload_url, pdf)
    print(f"uploaded batch_id={batch_id}", flush=True)
    item = poll(token, batch_id, timeout=args.timeout, interval=args.interval)
    zip_path, extract_dir = download_and_extract(item, out_dir)
    manifest = {
        "batch_id": batch_id,
        "source_pdf": str(pdf),
        "pages": pymupdf.open(pdf).page_count,
        "model_version": "vlm",
        "result_zip": str(zip_path),
        "result_dir": str(extract_dir),
    }
    (out_dir / "mineru_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"done: {extract_dir}")


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--pdf", required=True)
    run_parser.add_argument("--out-dir", required=True)
    run_parser.add_argument("--data-id", default="pdf_to_cn_latex")
    run_parser.add_argument("--token-env", default="MINERU_API_TOKEN")
    run_parser.add_argument("--timeout", type=int, default=1800)
    run_parser.add_argument("--interval", type=int, default=5)
    run_parser.set_defaults(func=run)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
