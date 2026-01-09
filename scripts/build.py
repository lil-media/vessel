#!/usr/bin/env python3
"""
Build Vessel browser from patched Chromium source.

This script runs GN to generate build files and then builds using ninja.
"""

import os
import subprocess
import sys
from pathlib import Path

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
GN_ARGS_DIR = VESSEL_ROOT / "gn_args"

# Default location for Chromium source
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"

# Default build configuration
DEFAULT_CONFIG = "release"


def run_command(cmd, cwd=None, check=True):
    """Run a command."""
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=check)


def get_gn_args(config: str):
    """Get GN args for the specified configuration."""
    args_file = GN_ARGS_DIR / f"{config}.gn"

    if args_file.exists():
        with open(args_file) as f:
            return f.read()

    # Default args if no config file exists
    if config == "release":
        return """
is_debug = false
is_component_build = false
symbol_level = 0
enable_nacl = false
blink_symbol_level = 0
"""
    elif config == "debug":
        return """
is_debug = true
is_component_build = true
symbol_level = 2
enable_nacl = false
"""
    else:
        raise ValueError(f"Unknown configuration: {config}")


def setup_gn(chromium_src: Path, out_dir: str, config: str):
    """Generate build files with GN."""
    out_path = chromium_src / out_dir

    print(f"\nGenerating build files in {out_dir}...")

    # Get GN args
    gn_args = get_gn_args(config)
    print(f"GN args:\n{gn_args}")

    # Create args.gn file
    out_path.mkdir(parents=True, exist_ok=True)
    args_file = out_path / "args.gn"
    with open(args_file, "w") as f:
        f.write(gn_args)

    # Run gn gen
    run_command(["gn", "gen", out_dir], cwd=chromium_src)


def build(chromium_src: Path, out_dir: str, target: str = "chrome", jobs: int = None):
    """Build using ninja."""
    print(f"\nBuilding {target}...")

    cmd = ["autoninja", "-C", out_dir, target]
    if jobs:
        cmd.extend(["-j", str(jobs)])

    run_command(cmd, cwd=chromium_src)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Build Vessel browser")
    parser.add_argument("--chromium-src", type=Path,
                        default=Path(os.environ.get("CHROMIUM_SRC", DEFAULT_CHROMIUM_SRC)),
                        help="Path to Chromium source")
    parser.add_argument("--config", choices=["release", "debug"],
                        default=DEFAULT_CONFIG,
                        help="Build configuration (default: release)")
    parser.add_argument("--out-dir", type=str, default=None,
                        help="Output directory (default: out/<config>)")
    parser.add_argument("--target", type=str, default="chrome",
                        help="Build target (default: chrome)")
    parser.add_argument("-j", "--jobs", type=int, default=None,
                        help="Number of parallel jobs")
    parser.add_argument("--gn-only", action="store_true",
                        help="Only run GN, don't build")
    args = parser.parse_args()

    chromium_src = args.chromium_src
    out_dir = args.out_dir or f"out/{args.config.capitalize()}"

    print(f"Vessel Browser - Builder")
    print(f"=" * 40)
    print(f"Chromium source: {chromium_src}")
    print(f"Configuration: {args.config}")
    print(f"Output directory: {out_dir}")
    print(f"Target: {args.target}")

    # Verify Chromium source exists
    if not chromium_src.exists():
        print(f"\nError: Chromium source not found at {chromium_src}")
        return 1

    # Check for GN
    try:
        subprocess.run(["gn", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("\nError: 'gn' not found in PATH")
        print("Make sure depot_tools is in your PATH")
        return 1

    # Setup GN
    try:
        setup_gn(chromium_src, out_dir, args.config)
    except Exception as e:
        print(f"Error setting up GN: {e}")
        return 1

    if args.gn_only:
        print("\nGN setup complete (--gn-only specified)")
        return 0

    # Build
    try:
        build(chromium_src, out_dir, args.target, args.jobs)
    except subprocess.CalledProcessError:
        print("\nBuild failed!")
        return 1

    print("\n" + "=" * 40)
    print("Build complete!")

    # Print location of built binary
    if sys.platform == "darwin":
        app_path = chromium_src / out_dir / "Chromium.app"
        if app_path.exists():
            print(f"\nBuilt app: {app_path}")
            print(f"Run with: open {app_path}")
    else:
        chrome_path = chromium_src / out_dir / "chrome"
        if chrome_path.exists():
            print(f"\nBuilt binary: {chrome_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
