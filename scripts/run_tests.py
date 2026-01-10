#!/usr/bin/env python3
"""
Run Vessel-specific tests.

This script builds and runs unit tests and browser tests for Vessel's
custom features (tab switcher, uBlock Origin auto-install).
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"
DEFAULT_BUILD_DIR = "out/Default"


def run_command(cmd, cwd=None, check=True):
    """Run a command and print output."""
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if check and result.returncode != 0:
        sys.exit(result.returncode)
    return result.returncode == 0


def build_tests(chromium_src: Path, build_dir: str, test_type: str):
    """Build test targets."""
    targets = {
        "unit": ["unit_tests"],
        "browser": ["browser_tests"],
        "all": ["unit_tests", "browser_tests"],
    }

    target_list = targets.get(test_type, ["unit_tests"])
    cmd = ["autoninja", "-C", build_dir] + target_list
    return run_command(cmd, cwd=chromium_src)


def run_tests(chromium_src: Path, build_dir: str, test_type: str, filter_pattern: str):
    """Run tests with optional filter."""
    test_binaries = {
        "unit": "unit_tests",
        "browser": "browser_tests",
    }

    # Default filter for Vessel tests
    if not filter_pattern:
        filter_pattern = "TabSwitcher*:UBlockOrigin*:MruProvider*"

    for ttype in (["unit", "browser"] if test_type == "all" else [test_type]):
        binary = test_binaries.get(ttype)
        if not binary:
            continue

        binary_path = chromium_src / build_dir / binary
        if sys.platform == "darwin":
            # macOS: binary is in the same location
            pass
        elif sys.platform == "win32":
            binary_path = binary_path.with_suffix(".exe")

        if not binary_path.exists():
            print(f"Warning: {binary_path} not found, skipping {ttype} tests")
            continue

        cmd = [str(binary_path), f"--gtest_filter={filter_pattern}"]
        print(f"\n{'='*60}")
        print(f"Running {ttype} tests")
        print(f"{'='*60}\n")
        run_command(cmd, check=False)


def main():
    parser = argparse.ArgumentParser(description="Run Vessel tests")
    parser.add_argument(
        "--chromium-src",
        type=Path,
        default=Path(os.environ.get("CHROMIUM_SRC", DEFAULT_CHROMIUM_SRC)),
        help="Path to Chromium source",
    )
    parser.add_argument(
        "--build-dir",
        default=os.environ.get("BUILD_DIR", DEFAULT_BUILD_DIR),
        help="Build directory (relative to chromium src)",
    )
    parser.add_argument(
        "--type",
        choices=["unit", "browser", "all"],
        default="unit",
        help="Type of tests to run",
    )
    parser.add_argument(
        "--filter",
        default="",
        help="gtest filter pattern (default: Vessel tests)",
    )
    parser.add_argument(
        "--build-only",
        action="store_true",
        help="Only build tests, don't run them",
    )
    parser.add_argument(
        "--no-build",
        action="store_true",
        help="Skip building, just run tests",
    )

    args = parser.parse_args()

    print("Vessel Browser - Test Runner")
    print("=" * 40)
    print(f"Chromium source: {args.chromium_src}")
    print(f"Build directory: {args.build_dir}")
    print(f"Test type: {args.type}")
    print()

    if not args.chromium_src.exists():
        print(f"Error: Chromium source not found at {args.chromium_src}")
        return 1

    # Build
    if not args.no_build:
        print("Building tests...")
        if not build_tests(args.chromium_src, args.build_dir, args.type):
            return 1

    # Run
    if not args.build_only:
        run_tests(args.chromium_src, args.build_dir, args.type, args.filter)

    return 0


if __name__ == "__main__":
    sys.exit(main())
