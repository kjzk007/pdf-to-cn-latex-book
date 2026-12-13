#!/usr/bin/env python3
"""Detect the host platform and pdf-to-cn-latex-book dependencies.

This script is read-only. It does not install packages or modify the environment.
It records actual versions and commands so the agent can apply the platform
matrix in references/os-environment.md without guessing.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

EXPECTED = {
    "PyMuPDF": "2.2",
    "Pillow": "10.4.0",
    "requests": "2.34.2",
    "Pygments": "2.21.0",
    "doclayout-yolo": "0.0.4",
    "pymupdf-layout": "2.2",
    "pymupdf4llm": "2.2",
    "transformers": "5.27.0",
    "torch": "2.15.0+cpu",
    "safetensors": "0.8.0",
    "huggingface-hub": "2.6.0",
}

COMMANDS = {
    "linux": ["python3", "xelatex", "lualatex", "kpsewhich", "pygmentize", "fc-list"],
    "darwin": ["python3", "xelatex", "lualatex", "kpsewhich", "pygmentize", "fc-list"],
    "windows": ["python", "py", "xelatex", "lualatex", "miktex", "pygmentize", "where"],
}

FONT_CANDIDATES = [
    "TeX Gyre Termes",
    "TeX Gyre Heros",
    "TeX Gyre Termes Math",
    "Noto Serif CJK SC",
    "Noto Sans CJK SC",
    "Noto Sans Mono CJK SC",
    "DejaVu Sans Mono",
]


def os_family() -> str:
    system = platform.system().lower()
    if system.startswith("linux"):
        return "linux"
    if system.startswith("windows"):
        return "windows"
    if system in {"darwin", "macos"}:
        return "darwin"
    return system or "unknown"


def package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def command_path(name: str) -> str | None:
    return shutil.which(name)


def run_command(args: list[str], max_chars: int = 4000) -> str | None:
    try:
        proc = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (proc.stdout or proc.stderr or "").strip()
    return output[:max_chars] if output else None


def detect_fonts(family: str) -> dict:
    if family in {"linux", "darwin"}:
        listing = run_command(["fc-list", ":", "family"], max_chars=200000) or ""
    else:
        listing = run_command(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-ChildItem -Path $env:WINDIR\Fonts -File | Select-Object -ExpandProperty Name",
            ]
        ) or ""
    lowered = listing.lower()
    return {
        "found": {name: name.lower() in lowered for name in FONT_CANDIDATES},
        "listing_available": bool(listing),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", dest="json_path", help="write full report to this path")
    parser.add_argument("--pretty", action="store_true", help="pretty-print JSON")
    args = parser.parse_args(argv)

    family = os_family()
    expected_versions = dict(EXPECTED)
    if family == "darwin":
        expected_versions["torch"] = "2.15.0"

    packages = {}
    for name, expected in expected_versions.items():
        actual = package_version(name)
        packages[name] = {
            "expected": expected,
            "actual": actual,
            "matches": actual == expected,
        }

    commands = {}
    for name in COMMANDS.get(family, ["python3", "xelatex", "lualatex"]):
        commands[name] = command_path(name)

    font_report = detect_fonts(family)
    fonts = font_report["found"]
    font_listing_available = font_report["listing_available"]
    missing_packages = [name for name, row in packages.items() if row["actual"] is None]
    mismatched_packages = [
        name for name, row in packages.items()
        if row["actual"] is not None and not row["matches"]
    ]
    missing_commands = [name for name, path in commands.items() if path is None]
    missing_fonts = [name for name, found in fonts.items() if not found]

    report = {
        "os_family": family,
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": {
            "version": platform.python_version(),
            "executable": sys.executable,
            "validated_baseline": "3.12.11",
            "matches_validated_baseline": platform.python_version() == "3.12.11",
            "in_virtualenv": sys.prefix != getattr(sys, "base_prefix", sys.prefix),
        },
        "packages": packages,
        "commands": commands,
        "fonts": {
            "found": fonts,
            "listing_available": font_listing_available,
            "missing": missing_fonts,
        },
        "summary": {
            "missing_packages": missing_packages,
            "mismatched_packages": mismatched_packages,
            "missing_commands": missing_commands,
            "missing_fonts": missing_fonts,
            "ready_for_native_text_three_tool_route": not missing_packages
            and not mismatched_packages
            and not missing_fonts
            and all(commands.get(name) for name in ("xelatex", "pygmentize")),
            "platform_validation": {
                "linux": "validated",
                "windows": "requires_smoke_test",
                "darwin": "requires_smoke_test",
            }.get(family, "unknown"),
        },
        "notes": [
            "Read references/os-environment.md before installing or changing versions.",
            "Do not silently upgrade, downgrade, or substitute packages.",
            "Windows and macOS require their own smoke tests; Linux success is not proof of cross-platform validity.",
        ],
    }

    text = json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None)
    if args.json_path:
        path = Path(args.json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
