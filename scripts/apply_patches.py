#!/usr/bin/env python3
"""
Apply Vessel patches to Chromium source.

This script reads the patches/series file and applies each patch in order
to the Chromium source tree.
"""

import os
import subprocess
import sys
from pathlib import Path

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
PATCHES_DIR = VESSEL_ROOT / "patches"
SERIES_FILE = PATCHES_DIR / "series"

# Default location for Chromium source
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"


def run_command(cmd, cwd=None, check=True, capture_output=False):
    """Run a command and optionally capture output."""
    print(f"$ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd, check=check, capture_output=capture_output, text=True)
    return result


def get_patches():
    """Read patch list from series file."""
    if not SERIES_FILE.exists():
        raise FileNotFoundError(f"Series file not found: {SERIES_FILE}")

    patches = []
    with open(SERIES_FILE) as f:
        for line in f:
            line = line.strip()
            # Skip empty lines and comments
            if line and not line.startswith("#"):
                patch_path = PATCHES_DIR / line
                if not patch_path.exists():
                    raise FileNotFoundError(f"Patch not found: {patch_path}")
                patches.append(patch_path)

    return patches


def check_clean_tree(chromium_src: Path):
    """Check if the Chromium tree has uncommitted changes."""
    result = run_command(
        ["git", "status", "--porcelain"],
        cwd=chromium_src,
        capture_output=True
    )
    if result.stdout.strip():
        return False
    return True


def apply_patch(patch_path: Path, chromium_src: Path, dry_run=False):
    """Apply a single patch using git am."""
    patch_name = patch_path.name
    print(f"\nApplying: {patch_name}")

    cmd = ["git", "am", "--3way"]
    if dry_run:
        cmd.append("--dry-run")
    cmd.append(str(patch_path))

    try:
        run_command(cmd, cwd=chromium_src)
        return True
    except subprocess.CalledProcessError:
        print(f"Error: Failed to apply {patch_name}")
        print("You may need to resolve conflicts manually.")
        print("Commands to help:")
        print(f"  cd {chromium_src}")
        print("  git am --abort  # to abort and start over")
        print("  git am --skip   # to skip this patch")
        return False


def create_vessel_branch(chromium_src: Path):
    """Create a vessel branch for the patches."""
    branch_name = "vessel"

    # Check if branch exists
    result = run_command(
        ["git", "branch", "--list", branch_name],
        cwd=chromium_src,
        capture_output=True
    )

    if result.stdout.strip():
        print(f"Branch '{branch_name}' already exists.")
        print("Switching to it...")
        run_command(["git", "checkout", branch_name], cwd=chromium_src)
    else:
        print(f"Creating branch '{branch_name}'...")
        run_command(["git", "checkout", "-b", branch_name], cwd=chromium_src)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Apply Vessel patches to Chromium")
    parser.add_argument("--dry-run", action="store_true",
                        help="Test patches without applying them")
    parser.add_argument("--chromium-src", type=Path,
                        default=Path(os.environ.get("CHROMIUM_SRC", DEFAULT_CHROMIUM_SRC)),
                        help="Path to Chromium source")
    args = parser.parse_args()

    chromium_src = args.chromium_src

    print(f"Vessel Browser - Patch Applier")
    print(f"=" * 40)
    print(f"Vessel root: {VESSEL_ROOT}")
    print(f"Chromium source: {chromium_src}")
    print(f"Dry run: {args.dry_run}")

    # Verify Chromium source exists
    if not chromium_src.exists():
        print(f"\nError: Chromium source not found at {chromium_src}")
        print("Run scripts/fetch_chromium.py first.")
        return 1

    # Get patches
    try:
        patches = get_patches()
        print(f"\nFound {len(patches)} patches to apply:")
        for p in patches:
            print(f"  - {p.name}")
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return 1

    if not patches:
        print("No patches to apply.")
        return 0

    # Check for clean tree (only warn, don't block)
    if not check_clean_tree(chromium_src):
        print("\nWarning: Chromium tree has uncommitted changes.")
        print("Consider committing or stashing them first.")
        response = input("Continue anyway? [y/N] ")
        if response.lower() != "y":
            return 1

    # Create vessel branch
    if not args.dry_run:
        create_vessel_branch(chromium_src)

    # Apply patches
    print("\n" + "=" * 40)
    failed = []
    for patch in patches:
        if not apply_patch(patch, chromium_src, dry_run=args.dry_run):
            failed.append(patch.name)
            if not args.dry_run:
                print("\nStopping due to patch failure.")
                break

    # Summary
    print("\n" + "=" * 40)
    if failed:
        print(f"Failed patches: {', '.join(failed)}")
        return 1
    else:
        action = "would be applied" if args.dry_run else "applied"
        print(f"All {len(patches)} patches {action} successfully!")
        if not args.dry_run:
            print(f"\nNext step: Run scripts/build.py")
        return 0


if __name__ == "__main__":
    sys.exit(main())
