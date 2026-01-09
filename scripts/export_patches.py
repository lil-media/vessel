#!/usr/bin/env python3
"""
Export patches from Chromium source for Vessel browser.

This script generates patch files from commits in the Chromium source tree
and updates the Vessel patches directory.
"""

import os
import subprocess
import sys
from pathlib import Path

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
PATCHES_DIR = VESSEL_ROOT / "patches"
SERIES_FILE = PATCHES_DIR / "series"
CHROMIUM_VERSION_FILE = VESSEL_ROOT / "CHROMIUM_VERSION"

# Default location for Chromium source (can be overridden with CHROMIUM_SRC env var)
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"

# Patch definitions: (patch_name, description)
# These map to commits on top of the base Chromium commit
PATCH_CONFIG = [
    ("0001-macos-sdk-compat.patch", "macOS 15.5 SDK compatibility workarounds"),
    ("0002-ublock-origin-autoinstall.patch", "uBlock Origin auto-install on first run"),
    ("0003-tab-switcher-mru.patch", "Arc-style MRU tab switcher for macOS"),
]


def get_chromium_commit():
    """Read the base Chromium commit from CHROMIUM_VERSION file."""
    with open(CHROMIUM_VERSION_FILE) as f:
        for line in f:
            line = line.strip()
            if line.startswith("CHROMIUM_COMMIT="):
                return line.split("=")[1].strip()
    raise ValueError("CHROMIUM_COMMIT not found in CHROMIUM_VERSION file")


def run_command(cmd, cwd=None, capture=False):
    """Run a command and optionally capture output."""
    if capture:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        return result.stdout.strip(), result.returncode == 0
    else:
        print(f"$ {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=cwd)
        return None, result.returncode == 0


def get_vessel_commits(chromium_src: Path, base_commit: str):
    """Get list of commits on top of base Chromium commit."""
    cmd = ["git", "log", "--oneline", "--reverse", f"{base_commit}..HEAD"]
    output, success = run_command(cmd, cwd=chromium_src, capture=True)

    if not success or not output:
        return []

    commits = []
    for line in output.split("\n"):
        if line.strip():
            parts = line.split(" ", 1)
            commit_hash = parts[0]
            message = parts[1] if len(parts) > 1 else ""
            commits.append((commit_hash, message))

    return commits


def export_patch(chromium_src: Path, from_commit: str, to_commit: str, patch_file: Path):
    """Export a single patch using git format-patch."""
    cmd = ["git", "format-patch", f"{from_commit}..{to_commit}", "--stdout"]
    output, success = run_command(cmd, cwd=chromium_src, capture=True)

    if success and output:
        with open(patch_file, "w") as f:
            f.write(output)
        return True
    return False


def update_series_file():
    """Update the series file with patch order."""
    with open(SERIES_FILE, "w") as f:
        for patch_name, _ in PATCH_CONFIG:
            f.write(f"{patch_name}\n")


def main():
    # Get Chromium source location
    chromium_src = Path(os.environ.get("CHROMIUM_SRC", DEFAULT_CHROMIUM_SRC))

    print("Vessel Browser - Patch Exporter")
    print("=" * 40)
    print(f"Vessel root: {VESSEL_ROOT}")
    print(f"Chromium source: {chromium_src}")
    print(f"Patches directory: {PATCHES_DIR}")

    if not chromium_src.exists():
        print(f"\nError: Chromium source not found at {chromium_src}")
        print("Set CHROMIUM_SRC environment variable or use default location.")
        return 1

    # Get base commit
    try:
        base_commit = get_chromium_commit()
        print(f"Base Chromium commit: {base_commit}")
    except ValueError as e:
        print(f"Error: {e}")
        return 1

    # Get commits on top of base
    commits = get_vessel_commits(chromium_src, base_commit)

    if not commits:
        print("\nNo Vessel commits found on top of base Chromium commit.")
        print("Make sure you're on the correct branch with Vessel patches applied.")
        return 1

    print(f"\nFound {len(commits)} Vessel commit(s):")
    for commit_hash, message in commits:
        print(f"  {commit_hash} {message}")

    if len(commits) != len(PATCH_CONFIG):
        print(f"\nWarning: Expected {len(PATCH_CONFIG)} commits but found {len(commits)}")
        print("Patch configuration may need to be updated.")

        response = input("Continue anyway? [y/N] ").strip().lower()
        if response != 'y':
            return 1

    # Export patches
    print("\nExporting patches...")
    PATCHES_DIR.mkdir(exist_ok=True)

    prev_commit = base_commit
    for i, (commit_hash, message) in enumerate(commits):
        if i < len(PATCH_CONFIG):
            patch_name, description = PATCH_CONFIG[i]
        else:
            patch_name = f"{i+1:04d}-custom.patch"
            description = message

        patch_file = PATCHES_DIR / patch_name
        print(f"  {patch_name}: {description}")

        if export_patch(chromium_src, prev_commit, commit_hash, patch_file):
            print(f"    ✓ Exported to {patch_file.name}")
        else:
            print(f"    ✗ Failed to export patch")
            return 1

        prev_commit = commit_hash

    # Update series file
    update_series_file()
    print(f"\n✓ Updated {SERIES_FILE.name}")

    print("\n" + "=" * 40)
    print("Patches exported successfully!")
    print("\nNext steps:")
    print("  cd ~/vessel-browser")
    print("  git add -A && git commit -m 'Update patches'")
    print("  git push origin main")

    return 0


if __name__ == "__main__":
    sys.exit(main())
