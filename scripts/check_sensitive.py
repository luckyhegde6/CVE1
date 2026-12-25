#!/usr/bin/env python
"""Block secrets, PII and machine-specific paths from being committed.

Usage:
    python scripts/check_sensitive.py <file>...
    python scripts/check_sensitive.py --all
    python scripts/check_sensitive.py --self-test

This is a heuristic net, not a replacement for reviewing the diff. The CI
gitleaks scan is the comprehensive secret check.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(
        r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})\b"
    ),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
    "Stripe key": re.compile(r"\b[rs]k_live_[0-9A-Za-z]{20,}\b"),
    "Hugging Face token": re.compile(r"\bhf_[0-9A-Za-z]{30,}\b"),
    "JWT": re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"
    ),
    "assigned credential": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b"
        r"\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"
    ),
}

PII_PATTERNS = {
    "email address": re.compile(r"(?<![\w.+-])[\w.+-]+@(?:[\w-]+\.)+[A-Za-z]{2,}"),
    "phone number": re.compile(
        r"(?<!\d)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\d)"
    ),
    "home directory path": re.compile(
        r"(?:[A-Za-z]:\\Users\\|/home/|/Users/)[^\\/\s\"']+"
    ),
    "private network address": re.compile(
        r"\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b"
    ),
}

# Public or deliberately fake values that should never block a commit.
ALLOWLIST = re.compile(
    r"users\.noreply\.github\.com|@example\.(?:com|org|net)|localhost|127\.0\.0\.1|0\.0\.0\.0"
)

# Placeholder syntax used in documentation, e.g. C:\Users\... or /home/<user>.
PLACEHOLDER = re.compile(r"\.\.\.|<[^>]*>|your[-_ ]")

# Reviewed false positives can opt out with this marker on the same line.
INLINE_ALLOW = "sensitive-data: allow"

# Keep datasets, model weights and other binaries out of Git history.
MAX_BYTES = 5 * 1024 * 1024

SKIP_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf",
    ".zip", ".gz", ".pt", ".pth", ".onnx", ".engine",
}


def scan_text(text: str) -> list[str]:
    """Return redacted findings for sensitive-looking values."""
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if INLINE_ALLOW in line:
            continue
        for patterns in (SECRET_PATTERNS, PII_PATTERNS):
            for label, pattern in patterns.items():
                for match in pattern.finditer(line):
                    value = match.group(0)
                    if ALLOWLIST.search(value) or PLACEHOLDER.search(value):
                        continue
                    findings.append(f"{number}: {label}: [REDACTED]")
    return findings


def scan_file(path: Path) -> list[str]:
    if not path.is_file():
        return []
    if path.stat().st_size > MAX_BYTES:
        return [f"{path}: larger than 5 MB; keep datasets and weights out of Git"]
    if path.suffix.lower() in SKIP_SUFFIXES:
        return []
    if path.resolve() == Path(__file__).resolve():
        # Patterns and fixtures live here; gitleaks still scans this file in CI.
        return []
    data = path.read_bytes()
    if b"\0" in data:
        return []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return []
    return [f"{path}:{finding}" for finding in scan_text(text)]


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [Path(name) for name in result.stdout.splitlines() if name]


def self_test() -> int:
    # Fixtures are assembled so this file never contains the values it blocks.
    email = "someone" + "@" + "real-domain.dev"
    home = "C:" + "\\Users\\" + "alice"
    phone = "+1 555" + "-123-4567"
    address = "192.168" + ".1.20"
    aws_key = "AKIA" + "IOSFODNN7EXAMPLE"
    private_key = "-----BEGIN " + "PRIVATE KEY-----"
    assert scan_text(f"mail {email}") == ["1: email address: [REDACTED]"]
    assert scan_text(f"path {home}\\project") == [
        "1: home directory path: [REDACTED]"
    ]
    assert scan_text(f"call {phone}") == ["1: phone number: [REDACTED]"]
    assert scan_text(f"host {address}") == [
        "1: private network address: [REDACTED]"
    ]
    assert scan_text(f"key {aws_key}") == ["1: AWS access key: [REDACTED]"]
    assert scan_text(private_key) == ["1: private key: [REDACTED]"]
    assert scan_text("60867180+luckyhegde6@users.noreply.github.com") == []
    assert scan_text(f"documented placeholder {home}...") == []
    assert scan_text(f"keep this {INLINE_ALLOW}") == []
    print("self-test passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", help="files to scan")
    parser.add_argument(
        "--all", action="store_true", help="scan every file tracked by git"
    )
    parser.add_argument(
        "--self-test", action="store_true", help="run built-in assertions"
    )
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    files = tracked_files() if args.all else [Path(name) for name in args.files]
    findings = [finding for path in files for finding in scan_file(path)]
    for finding in findings:
        print(finding)
    if findings:
        print(
            f"\n{len(findings)} possible sensitive value(s) found. Remove them, or add "
            f"'{INLINE_ALLOW}' to a reviewed false-positive line."
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
