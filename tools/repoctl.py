#!/usr/bin/env python3
"""Build and validate Yumnei package archives and signed repository indexes."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import tempfile

MANIFEST = "YUMNEI-PACKAGE.json"
PKG_FORMAT = "yumnei-ypkg"
INDEX_FORMAT = "yumnei-repository"


def die(message: str) -> None:
    raise SystemExit(f"repoctl: error: {message}")


def relative_path(value: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or any(p in ("", ".", "..") for p in path.parts):
        die(f"unsafe package path: {value!r}")
    if "\\" in value or "\0" in value:
        die(f"invalid package path: {value!r}")
    return path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_recipe(directory: Path) -> tuple[dict, dict[str, tuple[bytes, int]]]:
    recipe_path = directory / "package.json"
    try:
        recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        die(f"cannot read {recipe_path}: {exc}")
    for key in ("name", "version", "files"):
        if key not in recipe:
            die(f"{recipe_path} is missing {key}")
    name = recipe["name"]
    if not isinstance(name, str) or not name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789+._-" for c in name):
        die(f"invalid package name: {name!r}")
    if not isinstance(recipe["files"], list) or not recipe["files"]:
        die(f"{recipe_path}: files must be a non-empty list")
    payload = {}
    for item in recipe["files"]:
        rel = str(relative_path(item))
        if rel in payload:
            die(f"{recipe_path}: duplicate path {rel}")
        source = directory.joinpath(*PurePosixPath(rel).parts)
        if source.is_symlink() or not source.is_file():
            die(f"package payload must be a regular file: {source}")
        data = source.read_bytes()
        mode = 0o755 if (source.stat().st_mode & 0o111) or rel.startswith("exf/") else 0o644
        payload[rel] = (data, mode)
    manifest = {
        "format": PKG_FORMAT,
        "format_version": 1,
        "name": name,
        "version": str(recipe["version"]),
        "architecture": recipe.get("architecture", "x86_64"),
        "description": recipe.get("description", ""),
        "dependencies": sorted(set(recipe.get("dependencies", []))),
        "files": [
            {"path": path, "sha256": digest(data), "mode": mode}
            for path, (data, mode) in sorted(payload.items())
        ],
    }
    if manifest["architecture"] not in ("x86_64", "any"):
        die(f"unsupported architecture: {manifest['architecture']}")
    return manifest, payload


def write_package(directory: Path, output: Path) -> dict:
    manifest, payload = load_recipe(directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    with tarfile.open(output, "w:gz", format=tarfile.PAX_FORMAT) as archive:
        info = tarfile.TarInfo(MANIFEST)
        info.size = len(encoded)
        info.mode = 0o644
        info.mtime = 0
        archive.addfile(info, io.BytesIO(encoded))
        for path, (data, mode) in sorted(payload.items()):
            info = tarfile.TarInfo("payload/" + path)
            info.size = len(data)
            info.mode = mode
            info.mtime = 0
            archive.addfile(info, io.BytesIO(data))
    return manifest


def inspect_package(path: Path) -> dict:
    try:
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            by_name = {}
            for member in members:
                if member.name in by_name:
                    die(f"{path}: duplicate archive member {member.name}")
                by_name[member.name] = member
                if not member.isfile():
                    die(f"{path}: unsupported archive member type: {member.name}")
            manifest_member = by_name.get(MANIFEST)
            if manifest_member is None:
                die(f"{path}: missing {MANIFEST}")
            stream = archive.extractfile(manifest_member)
            assert stream is not None
            manifest = json.loads(stream.read())
            if manifest.get("format") != PKG_FORMAT or manifest.get("format_version") != 1:
                die(f"{path}: unsupported package format")
            expected = {}
            for entry in manifest.get("files", []):
                rel = str(relative_path(entry["path"]))
                if rel in expected:
                    die(f"{path}: duplicate manifest path {rel}")
                expected[rel] = entry["sha256"]
            if set(by_name) != {MANIFEST} | {"payload/" + x for x in expected}:
                die(f"{path}: archive entries do not match manifest")
            for rel, expected_hash in expected.items():
                member = by_name["payload/" + rel]
                stream = archive.extractfile(member)
                assert stream is not None
                if digest(stream.read()) != expected_hash:
                    die(f"{path}: payload checksum mismatch: {rel}")
            return manifest
    except (OSError, tarfile.TarError, json.JSONDecodeError, KeyError, TypeError) as exc:
        die(f"cannot validate {path}: {exc}")


def run_openssl(args: list[str]) -> None:
    executable = shutil.which("openssl")
    if not executable:
        die("OpenSSL is required for Ed25519 signing/verification")
    result = subprocess.run([executable, *args], text=True, capture_output=True)
    if result.returncode:
        die((result.stderr or result.stdout or "OpenSSL operation failed").strip())


def build(args: argparse.Namespace) -> None:
    root = args.root.resolve()
    package_root = root / "packages"
    output_dir = root / "repository" / args.channel / args.arch
    package_dir = output_dir / "packages"
    package_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    seen = set()
    for recipe_path in sorted(package_root.glob("*/*/package.json")):
        source = recipe_path.parent
        manifest, _ = load_recipe(source)
        if manifest["architecture"] not in (args.arch, "any"):
            continue
        key = (manifest["name"], manifest["version"], manifest["architecture"])
        if key in seen:
            die(f"duplicate package version: {key}")
        seen.add(key)
        archive_name = f'{manifest["name"]}-{manifest["version"]}.ypkg'
        archive_path = package_dir / archive_name
        write_package(source, archive_path)
        raw = archive_path.read_bytes()
        entries.append({
            "name": manifest["name"],
            "version": manifest["version"],
            "architecture": manifest["architecture"],
            "description": manifest["description"],
            "dependencies": manifest["dependencies"],
            "archive": "packages/" + archive_name,
            "sha256": digest(raw),
            "size": len(raw),
        })
    if not entries:
        die(f"no packages found for {args.channel}/{args.arch}")
    index = {
        "format": INDEX_FORMAT,
        "format_version": 1,
        "channel": args.channel,
        "architecture": args.arch,
        "generated": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "packages": sorted(entries, key=lambda x: (x["name"], x["version"], x["architecture"])),
    }
    index_path = output_dir / "index.json"
    index_path.write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"built {len(entries)} package(s): {index_path}")


def sign(args: argparse.Namespace) -> None:
    output = Path(args.signature) if args.signature else Path(str(args.index) + ".sig")
    output.parent.mkdir(parents=True, exist_ok=True)
    run_openssl(["pkeyutl", "-sign", "-inkey", str(args.private_key),
                 "-rawin", "-in", str(args.index), "-out", str(output)])
    print(f"signed {args.index} -> {output}")


def verify(args: argparse.Namespace) -> None:
    index_path = args.index
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        die(f"cannot read index: {exc}")
    if index.get("format") != INDEX_FORMAT or index.get("format_version") != 1:
        die("unsupported repository index format")
    signature = Path(args.signature) if args.signature else Path(str(index_path) + ".sig")
    run_openssl(["pkeyutl", "-verify", "-pubin", "-inkey", str(args.public_key),
                 "-sigfile", str(signature), "-rawin", "-in", str(index_path)])
    base = index_path.parent
    for entry in index.get("packages", []):
        rel = relative_path(entry["archive"])
        archive = base.joinpath(*rel.parts)
        if not archive.is_file():
            die(f"missing package archive: {archive}")
        raw = archive.read_bytes()
        if len(raw) != entry["size"] or digest(raw) != entry["sha256"]:
            die(f"repository archive integrity check failed: {archive}")
        manifest = inspect_package(archive)
        for key in ("name", "version", "architecture"):
            if manifest.get(key) != entry.get(key):
                die(f"index/manifest mismatch for {archive}: {key}")
    print(f"verified signature and {len(index.get('packages', []))} package(s)")


def main() -> None:
    parser = argparse.ArgumentParser(prog="repoctl", description="YumneiPKG repository publisher")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    commands = parser.add_subparsers(dest="command", required=True)
    build_parser = commands.add_parser("build", help="build package archives and repository index")
    build_parser.add_argument("--channel", choices=("stable", "testing"), default="stable")
    build_parser.add_argument("--arch", choices=("x86_64",), default="x86_64")
    build_parser.set_defaults(func=build)
    sign_parser = commands.add_parser("sign", help="sign an index with an Ed25519 private key")
    sign_parser.add_argument("index", type=Path)
    sign_parser.add_argument("--private-key", type=Path, required=True)
    sign_parser.add_argument("--signature")
    sign_parser.set_defaults(func=sign)
    verify_parser = commands.add_parser("verify", help="verify signature and every package archive")
    verify_parser.add_argument("index", type=Path)
    verify_parser.add_argument("--public-key", type=Path, required=True)
    verify_parser.add_argument("--signature")
    verify_parser.set_defaults(func=verify)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
