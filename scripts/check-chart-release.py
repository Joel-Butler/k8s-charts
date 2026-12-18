#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Check that each selected chart's source, archive, and Pages index agree."""

import argparse
import hashlib
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def contents(path):
    """Compare Helm package contents without relying on gzip/tar timestamps."""
    with tarfile.open(path, "r:gz") as archive:
        files = {}
        for member in archive:
            if member.isdir():
                continue
            if not member.isfile() or member.name in files:
                raise ValueError(f"unexpected or duplicate member in {path.name}")
            with archive.extractfile(member) as stream:
                files[member.name] = hashlib.sha256(stream.read()).hexdigest()
        return files


def check_chart(chart, index):
    source = ROOT / chart
    metadata = yaml.safe_load((source / "Chart.yaml").read_text())
    name, version = metadata["name"], str(metadata["version"])
    if name != chart:
        raise ValueError("chart directory and Chart.yaml name differ")
    filename = f"{name}-{version}.tgz"
    archive = ROOT / "docs" / filename
    if not archive.is_file():
        raise ValueError(f"missing docs/{filename}")
    entries = [
        entry for entry in index.get("entries", {}).get(name, [])
        if str(entry.get("version")) == version
    ]
    if len(entries) != 1:
        raise ValueError(f"expected one index entry for version {version}")
    entry = entries[0]
    if entry.get("name") != name or entry.get("urls") != [filename]:
        raise ValueError("index entry name or URL does not match the archive")
    if entry.get("digest") != hashlib.sha256(archive.read_bytes()).hexdigest():
        raise ValueError("index digest does not match the archive")
    if str(entry.get("appVersion", "")) != str(metadata.get("appVersion", "")):
        raise ValueError("index appVersion does not match the source")
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(
            ["helm", "package", str(source), "--destination", temp],
            check=True, capture_output=True,
        )
        if contents(Path(temp) / filename) != contents(archive):
            raise ValueError("archived file contents differ from a fresh package of source")
    print(f"PASS: {filename} (source, archive, index digest and URL)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("charts", nargs="+", help="chart directory names to check")
    args = parser.parse_args()
    index = yaml.safe_load((ROOT / "docs/index.yaml").read_text())
    failed = False
    for chart in args.charts:
        if Path(chart).name != chart or chart in {".", "..", "docs"}:
            parser.error(f"expected a chart directory name, got {chart!r}")
        try:
            check_chart(chart, index)
        except (OSError, KeyError, ValueError, subprocess.CalledProcessError,
                tarfile.TarError, yaml.YAMLError) as error:
            # Suppress Helm stderr because chart values may include sensitive data.
            if isinstance(error, subprocess.CalledProcessError):
                detail = "helm package failed"
            elif isinstance(error, yaml.YAMLError):
                detail = "invalid YAML"
            else:
                detail = str(error)
            print(f"FAIL: {chart}: {detail}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
