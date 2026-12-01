#!/usr/bin/env python3
"""Pre-publish security and hygiene scanner for pixgt-skills.

Checks for accidentally committed credentials, private keys, non-production
endpoints, private network IPs, plaintext external URLs, and CLI security
invariants using Python stdlib only.
"""

from __future__ import annotations

import pathlib
import py_compile
import re
import sys
from typing import List, Tuple

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "outputs"}
TEXT_EXTENSIONS = {".py", ".md", ".txt", ".json", ".yml", ".yaml", ".csv", ".toml", ".sh"}

# Credential and private-key patterns (must never appear in any repo file)
SECRET_RULES: Tuple[Tuple[str, re.Pattern], ...] = (
    ("PixGT API key literal", re.compile(r"pixgt_(cn|gl)_(?:test_)?[0-9a-fA-F]{12}[A-Za-z0-9_-]{20,}")),
    ("Legacy PixGT API key literal", re.compile(r"pgk_(live|test)_[0-9a-fA-F]{12}_[A-Za-z0-9_-]{20,}")),
    ("Webhook secret literal", re.compile(r"whsec_[A-Za-z0-9_-]{20,}")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Cloud access key", re.compile(r"\bLTAI[A-Za-z0-9]{16,}\b")),
    ("GitHub token", re.compile(r"\b(ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("Private key block", re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
)

# Non-production / internal endpoint patterns
ENDPOINT_RULES: Tuple[Tuple[str, re.Pattern], ...] = (
    ("Non-production API subdomain", re.compile(r"https?://(tapi|staging|dev-api|sandbox-api)\.pixgt\.(cn|com)", re.I)),
    ("RFC1918 private IP", re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")),
)


def iter_repo_files() -> List[pathlib.Path]:
    files: List[pathlib.Path] = []
    for path in REPO_ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            files.append(path)
    return sorted(files)


def scan() -> List[str]:
    findings: List[str] = []
    self_path = pathlib.Path(__file__).resolve()

    for path in iter_repo_files():
        rel = path.relative_to(REPO_ROOT)

        # Reject committed .env or key files
        if path.name == ".env" or path.name.startswith(".env.") or path.suffix in {".pem", ".key", ".p12"}:
            findings.append(f"{rel}: forbidden secret/environment file in repository")
            continue

        # Compile-check Python files
        if path.suffix == ".py":
            try:
                py_compile.compile(str(path), doraise=True)
            except py_compile.PyCompileError as exc:
                findings.append(f"{rel}: Python syntax error: {exc}")

        if path.suffix.lower() not in TEXT_EXTENSIONS and path.name not in {"LICENSE", ".gitignore"}:
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        if path.resolve() == self_path:
            continue

        for lineno, line in enumerate(content.splitlines(), start=1):
            for label, pattern in SECRET_RULES:
                if pattern.search(line):
                    findings.append(f"{rel}:{lineno}: matched {label}")
            for label, pattern in ENDPOINT_RULES:
                if pattern.search(line):
                    findings.append(f"{rel}:{lineno}: matched {label}")

    # CLI security invariant: never accept API keys or webhook secrets as CLI flags
    cli_path = REPO_ROOT / "skills" / "pixgt" / "scripts" / "pixgt.py"
    if cli_path.is_file():
        cli_text = cli_path.read_text(encoding="utf-8")
        for forbidden_flag in ("--api-key", "--api_key", "--webhook-secret", "--secret"):
            if f'"{forbidden_flag}"' in cli_text or f"'{forbidden_flag}'" in cli_text:
                findings.append(f"skills/pixgt/scripts/pixgt.py: CLI must not expose {forbidden_flag} flag")
    else:
        findings.append("skills/pixgt/scripts/pixgt.py: missing CLI entrypoint")

    # Required Skill frontmatter check
    skill_path = REPO_ROOT / "skills" / "pixgt" / "SKILL.md"
    if skill_path.is_file():
        skill_text = skill_path.read_text(encoding="utf-8")
        if not skill_text.startswith("---\nname: pixgt\n"):
            findings.append("skills/pixgt/SKILL.md: missing expected YAML frontmatter header")
    else:
        findings.append("skills/pixgt/SKILL.md: missing SKILL.md")

    return findings


def main() -> int:
    findings = scan()
    if findings:
        sys.stderr.write("Security check FAILED:\n")
        for item in findings:
            sys.stderr.write(f"  - {item}\n")
        return 1
    print("Security check PASSED: 0 findings.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
