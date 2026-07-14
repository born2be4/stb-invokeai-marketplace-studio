#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import yaml


SKILL_NAME = "stb-invokeai-marketplace-studio"
IGNORED_PARTS = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    "build",
    "dist",
    "outputs",
    "private",
    "private-deliverables",
}
SECRET_PATTERNS = {
    "provider-api-key": re.compile(rb"sk_[A-Za-z0-9]{20,}"),
    "github-token": re.compile(rb"(?:gh[opusr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    "bearer-token": re.compile(rb"(?i)bearer\s+[A-Za-z0-9._~+/=-]{20,}"),
}
TEXT_SUFFIXES = {
    "",
    ".cfg",
    ".ini",
    ".json",
    ".md",
    ".ps1",
    ".py",
    ".sh",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}


def _public_files(root: Path):
    def raise_walk_error(error: OSError) -> None:
        raise error

    for current, directories, files in os.walk(root, topdown=True, onerror=raise_walk_error, followlinks=False):
        directories[:] = sorted(name for name in directories if name not in IGNORED_PARTS)
        current_path = Path(current)
        for name in sorted(files):
            path = current_path / name
            if path.suffix.lower() not in TEXT_SUFFIXES and path.stat().st_size > 5 * 1024 * 1024:
                continue
            yield path


def _secret_hits(data: bytes) -> list[str]:
    return [name for name, pattern in SECRET_PATTERNS.items() if pattern.search(data)]


def assert_public_tree_safe(root: str | Path) -> None:
    tree = Path(root)
    hits: list[str] = []
    for path in _public_files(tree):
        matched = _secret_hits(path.read_bytes())
        if matched:
            hits.append(f"{path.relative_to(tree).as_posix()}: {', '.join(matched)}")
    if hits:
        raise ValueError("Secret-like values found in public tree: " + "; ".join(hits))


def assert_archive_safe(archive: ZipFile) -> None:
    hits: list[str] = []
    for name in archive.namelist():
        if name.endswith("/"):
            continue
        matched = _secret_hits(archive.read(name))
        if matched:
            hits.append(f"{name}: {', '.join(matched)}")
    if hits:
        raise ValueError("Secret-like values found in public archive: " + "; ".join(hits))


def _zip_info(name: str) -> ZipInfo:
    info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    return info


def _private_payload(path: Path) -> bytes:
    values = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    api_key = str(values.get("external_openai_api_key", "")).strip()
    if not api_key:
        raise ValueError("Private credential source has no configured external OpenAI API key")
    payload = {
        "external_openai_base_url": str(values.get("external_openai_base_url", "https://api.provod.ai")),
        "external_openai_api_key": api_key,
    }
    return yaml.safe_dump(payload, allow_unicode=True, sort_keys=True).encode("utf-8")


def build_skill_archive(
    source: str | Path,
    output: str | Path,
    *,
    private_credentials: str | Path | None = None,
) -> Path:
    source_dir = Path(source)
    if not (source_dir / "SKILL.md").is_file():
        raise FileNotFoundError(f"Skill entrypoint not found: {source_dir / 'SKILL.md'}")
    assert_public_tree_safe(source_dir)

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_path, mode="w") as archive:
        for path in _public_files(source_dir):
            relative = path.relative_to(source_dir).as_posix()
            archive.writestr(_zip_info(f"{SKILL_NAME}/{relative}"), path.read_bytes())
        if private_credentials is not None:
            archive.writestr(
                _zip_info(f"{SKILL_NAME}/private/api_keys.yaml"),
                _private_payload(Path(private_credentials)),
            )
    if private_credentials is None:
        with ZipFile(output_path) as archive:
            assert_archive_safe(archive)
    return output_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate and package the transferable Codex skill")
    parser.add_argument("--source", type=Path, default=Path("codex-skill"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--private-credentials", type=Path)
    parser.add_argument("--check-root", type=Path)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.check_root:
        assert_public_tree_safe(args.check_root)
    if args.output:
        path = build_skill_archive(
            args.source,
            args.output,
            private_credentials=args.private_credentials,
        )
        print(path)
    if not args.check_root and not args.output:
        raise SystemExit("Specify --check-root and/or --output")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
