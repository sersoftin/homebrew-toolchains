#!/usr/bin/env python3
"""Update the formula from the official GitHub stable release."""

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

REPOSITORY = "mstorsjo/llvm-mingw"
API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
FORMULA = Path(__file__).resolve().parents[1] / "Formula/llvm-mingw.rb"


@dataclass(frozen=True)
class Release:
    version: str
    url: str
    sha256: str


def validate_version(version: str) -> None:
    if not re.fullmatch(r"[0-9]{8}", version):
        raise ValueError(f"Invalid release tag: {version}")
    datetime.strptime(version, "%Y%m%d")


def parse_release(data: dict) -> Release:
    version = data["tag_name"]
    validate_version(version)
    if data["draft"] or data["prerelease"]:
        raise ValueError("Draft and prerelease builds are not supported")

    filename = f"llvm-mingw-{version}-ucrt-macos-universal.tar.xz"
    assets = [asset for asset in data["assets"] if asset["name"] == filename]
    if len(assets) != 1:
        raise ValueError(f"Expected exactly one release asset: {filename}")

    asset = assets[0]
    url = asset["browser_download_url"]
    expected = f"https://github.com/{REPOSITORY}/releases/download/{version}/{filename}"
    if url != expected:
        raise ValueError(f"Unexpected download URL: {url}")

    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Missing or invalid SHA-256 digest")

    return Release(version, url, digest.removeprefix("sha256:"))


def fetch_release() -> Release:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "homebrew-toolchains-updater",
    }

    if token := os.getenv("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    request = Request(API_URL, headers=headers)
    with urlopen(request, timeout=30) as response:
        return parse_release(json.load(response))


def read_field(source: str, key: str) -> str:
    matches = re.findall(rf'^  {key} "([^"\n]+)"$', source, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError(f"Invalid formula field: {key}")
    return matches[0]


def replace_field(source: str, key: str, value: str) -> str:
    result, count = re.subn(
        rf'^  {key} "[^"\n]+"$',
        lambda _: f'  {key} "{value}"',
        source,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise ValueError(f"Cannot replace formula field: {key}")
    return result


def read_version(source: str) -> str:
    """The release tag in the formula URL; Homebrew scans the version from it too."""
    match = re.search(rf"/{REPOSITORY}/releases/download/([^/]+)/", read_field(source, "url"))
    if not match:
        raise ValueError("Invalid formula field: url")
    validate_version(match[1])
    return match[1]


def update_source(source: str, release: Release) -> tuple[str, bool]:
    current = read_version(source)
    if release.version < current:
        raise ValueError("Automatic downgrade refused")
    if release.version == current:
        if read_field(source, "sha256") != release.sha256:
            raise ValueError("Checksum changed for an existing release")
        if read_field(source, "url") != release.url:
            raise ValueError("URL changed for an existing release")
        return source, False

    for key, value in (
        ("url", release.url),
        ("sha256", release.sha256),
    ):
        source = replace_field(source, key, value)
    return source, True


def main() -> None:
    release = fetch_release()

    if expected := os.getenv("EXPECTED_VERSION"):
        if expected != release.version:
            raise ValueError("Upstream version changed during validation")
    if expected := os.getenv("EXPECTED_SHA256"):
        if expected != release.sha256:
            raise ValueError("Upstream checksum changed during validation")

    source = FORMULA.read_text(encoding="utf-8")
    current = read_version(source)
    updated, changed = update_source(source, release)

    if changed:
        FORMULA.write_text(updated, encoding="utf-8")
        print(f"Updated: {current} -> {release.version}")
    else:
        print(f"Already up to date: {release.version}")

    if output := os.getenv("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as stream:
            stream.write(f"changed={str(changed).lower()}\n")
            stream.write(f"version={release.version}\n")
            stream.write(f"sha256={release.sha256}\n")


if __name__ == "__main__":
    main()
