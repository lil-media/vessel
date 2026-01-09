#!/usr/bin/env python3
"""
Fetch Chromium source code for Vessel browser.

This script clones/updates the Chromium source and checks out the specific
commit that Vessel patches are based on.
"""

import os
import subprocess
import sys
from pathlib import Path

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
CHROMIUM_VERSION_FILE = VESSEL_ROOT / "CHROMIUM_VERSION"

# Default location for Chromium source (can be overridden with CHROMIUM_SRC env var)
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"


def get_chromium_commit():
    """Read the target Chromium commit from CHROMIUM_VERSION file."""
    with open(CHROMIUM_VERSION_FILE) as f:
        for line in f:
            line = line.strip()
            if line.startswith("CHROMIUM_COMMIT="):
                return line.split("=")[1].strip()
    raise ValueError("CHROMIUM_COMMIT not found in CHROMIUM_VERSION file")


def run_command(cmd, cwd=None, check=True):
    """Run a command and print output."""
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, check=check)
    return result.returncode == 0


def check_depot_tools():
    """Check if depot_tools is available."""
    try:
        subprocess.run(["gclient", "--version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def fetch_chromium(chromium_src: Path):
    """Fetch or update Chromium source."""
    chromium_root = chromium_src.parent

    if not chromium_src.exists():
        print(f"Chromium source not found at {chromium_src}")
        print("Please follow Chromium's official setup instructions:")
        print("  https://chromium.googlesource.com/chromium/src/+/main/docs/get_the_code.md")
        print("")
        print("Quick start:")
        print(f"  mkdir -p {chromium_root}")
        print(f"  cd {chromium_root}")
        print("  fetch chromium")
        print("")
        print("After setup, re-run this script.")
        return False

    return True


def checkout_commit(chromium_src: Path, commit: str):
    """Checkout the specific Chromium commit."""
    print(f"\nChecking out Chromium commit: {commit}")

    # Fetch latest
    if not run_command(["git", "fetch", "origin"], cwd=chromium_src, check=False):
        print("Warning: git fetch failed, continuing anyway...")

    # Checkout the commit
    if not run_command(["git", "checkout", commit], cwd=chromium_src):
        print(f"Error: Failed to checkout commit {commit}")
        return False

    return True


def sync_dependencies(chromium_src: Path):
    """Run gclient sync to update dependencies."""
    print("\nSyncing dependencies with gclient...")
    chromium_root = chromium_src.parent

    if not run_command(["gclient", "sync", "--with_branch_heads", "--with_tags"],
                       cwd=chromium_root, check=False):
        print("Warning: gclient sync had issues, you may need to run it manually")
        return False

    return True


def main():
    # Get Chromium source location
    chromium_src = Path(os.environ.get("CHROMIUM_SRC", DEFAULT_CHROMIUM_SRC))

    print(f"Vessel Browser - Chromium Fetcher")
    print(f"=" * 40)
    print(f"Vessel root: {VESSEL_ROOT}")
    print(f"Chromium source: {chromium_src}")

    # Check depot_tools
    if not check_depot_tools():
        print("\nError: depot_tools not found in PATH")
        print("Please install depot_tools:")
        print("  https://commondatastorage.googleapis.com/chrome-infra-docs/flat/depot_tools/docs/html/depot_tools_tutorial.html#_setting_up")
        return 1

    # Get target commit
    try:
        commit = get_chromium_commit()
        print(f"Target commit: {commit}")
    except ValueError as e:
        print(f"Error: {e}")
        return 1

    # Fetch/verify Chromium source
    if not fetch_chromium(chromium_src):
        return 1

    # Checkout specific commit
    if not checkout_commit(chromium_src, commit):
        return 1

    # Sync dependencies
    sync_dependencies(chromium_src)

    print("\n" + "=" * 40)
    print("Chromium source is ready!")
    print(f"Next step: Run scripts/apply_patches.py")

    return 0


if __name__ == "__main__":
    sys.exit(main())
