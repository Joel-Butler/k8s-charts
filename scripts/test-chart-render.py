#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Run registered offline Helm render contracts against source and package."""

import argparse
import runpy
import subprocess
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class ChartRender:
    """A chart source or archive and its synthetic render-only values."""

    chart: Path
    values: Path
    release: str
    namespace: str

    def helm_template(self, overrides, fixture=True):
        command = [
            "helm", "template", self.release, str(self.chart),
            "--namespace", self.namespace,
        ]
        if fixture:
            command += ["--values", str(self.values)]
        for override in overrides:
            command += ["--set", override]
        return subprocess.run(command, capture_output=True, text=True)

    def manifests(self, *overrides, fixture=True):
        """Return parsed YAML documents from a successful Helm render."""
        result = self.helm_template(overrides, fixture)
        assert result.returncode == 0, result.stderr
        return [document for document in yaml.safe_load_all(result.stdout) if document]

    def reject(self, *overrides, fixture=True, expected):
        """Require a render failure with the expected diagnostic."""
        result = self.helm_template(overrides, fixture)
        assert result.returncode != 0, "Helm accepted invalid render inputs"
        assert expected in result.stderr, result.stderr


def check_chart(chart, root=ROOT):
    source = root / chart
    metadata = yaml.safe_load((source / "Chart.yaml").read_text())
    if metadata["name"] != chart:
        raise ValueError("chart directory and Chart.yaml name differ")
    archive = root / "docs" / f"{chart}-{metadata['version']}.tgz"
    if not archive.is_file():
        raise ValueError(f"package {archive.name} before running its render contract")

    suite = root / "tests" / chart
    values = suite / "values.yaml"
    if not values.is_file():
        raise ValueError("missing tests/<chart>/values.yaml")
    contract = runpy.run_path(str(suite / "test_render.py"))

    source_render = ChartRender(source, values, contract["RELEASE_NAME"], contract["NAMESPACE"])
    package_render = ChartRender(archive, values, contract["RELEASE_NAME"], contract["NAMESPACE"])
    for render in (source_render, package_render):
        contract["check"](render)
    if source_render.manifests() != package_render.manifests():
        raise AssertionError("source and packaged chart render different manifests")
    print(f"PASS: {chart} source and package render contract")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "charts", nargs="*", metavar="CHART",
        help="chart directory names (defaults to every registered render contract)",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("render contract assertions must be enabled")
    charts = args.charts or sorted(
        test.parent.name for test in (ROOT / "tests").glob("*/test_render.py")
    )
    if not charts:
        parser.error("no registered chart render contracts")
    failed = False
    for chart in charts:
        if Path(chart).name != chart or chart in {".", "..", "docs", "tests"}:
            parser.error(f"expected a chart directory name, got {chart!r}")
        try:
            check_chart(chart)
        except AssertionError:
            print(f"FAIL: {chart}: render assertion", file=sys.stderr)
            traceback.print_exc()
            failed = True
        except (OSError, KeyError, ValueError, yaml.YAMLError) as error:
            print(f"FAIL: {chart}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
