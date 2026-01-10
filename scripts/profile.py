#!/usr/bin/env python3
"""
Profile Vessel browser for performance analysis.

This script helps launch Chromium with various profiling options.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from datetime import datetime

VESSEL_ROOT = Path(__file__).parent.parent.resolve()
DEFAULT_CHROMIUM_SRC = Path.home() / "chromium" / "src"
DEFAULT_BUILD_DIR = "out/Default"


def get_chromium_binary(chromium_src: Path, build_dir: str) -> Path:
    """Get path to Chromium binary."""
    if sys.platform == "darwin":
        return chromium_src / build_dir / "Chromium.app" / "Contents" / "MacOS" / "Chromium"
    elif sys.platform == "win32":
        return chromium_src / build_dir / "chrome.exe"
    else:  # Linux
        return chromium_src / build_dir / "chrome"


def run_with_tracing(binary: Path, output_dir: Path, duration: int = 0):
    """Run Chromium with startup tracing enabled."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    trace_file = output_dir / f"trace_{timestamp}.json"

    cmd = [
        str(binary),
        f"--trace-startup-file={trace_file}",
        "--trace-startup-duration=10",  # 10 seconds of startup
        "--trace-startup=disabled-by-default-toplevel.flow,"
        "disabled-by-default-ipc.flow,"
        "navigation,loading,latencyInfo,browser",
        "--user-data-dir=" + str(output_dir / "profile"),
    ]

    print(f"Starting Chromium with tracing...")
    print(f"Trace will be saved to: {trace_file}")
    print(f"Open chrome://tracing and load the file to analyze.")
    print()

    subprocess.run(cmd)

    if trace_file.exists():
        print(f"\n✓ Trace saved to: {trace_file}")
        print(f"  Size: {trace_file.stat().st_size / 1024:.1f} KB")
    else:
        print(f"\n✗ Trace file not created")


def run_with_memory_profiling(binary: Path, output_dir: Path):
    """Run Chromium with memory profiling hints."""
    cmd = [
        str(binary),
        "--enable-features=MemoryPressureBasedSourceBufferGC",
        "--user-data-dir=" + str(output_dir / "profile"),
    ]

    print("Starting Chromium for memory profiling...")
    print()
    print("To capture memory snapshots:")
    print("  1. Navigate to chrome://memory-internals")
    print("  2. Click 'Enable heap profiling' for processes of interest")
    print("  3. Use the browser, then click 'Save dump'")
    print("  4. Load dumps in chrome://tracing for analysis")
    print()

    subprocess.run(cmd)


def run_benchmark(chromium_src: Path, binary: Path, benchmark: str):
    """Run a Telemetry benchmark."""
    benchmark_script = chromium_src / "tools" / "perf" / "run_benchmark"

    if not benchmark_script.exists():
        print(f"Error: Benchmark script not found at {benchmark_script}")
        return

    cmd = [
        sys.executable,
        str(benchmark_script),
        "run",
        benchmark,
        "--browser=exact",
        f"--browser-executable={binary}",
        "--pageset-repeat=1",  # Quick run
    ]

    print(f"Running benchmark: {benchmark}")
    print("This may take several minutes...")
    print()

    subprocess.run(cmd, cwd=chromium_src)


def main():
    parser = argparse.ArgumentParser(description="Profile Vessel browser")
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
        "--output-dir",
        type=Path,
        default=None,
        help="Output directory for traces (default: temp dir)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Profiling command")

    # Tracing
    trace_parser = subparsers.add_parser("trace", help="Record startup trace")
    trace_parser.add_argument(
        "--duration",
        type=int,
        default=10,
        help="Trace duration in seconds",
    )

    # Memory
    subparsers.add_parser("memory", help="Launch for memory profiling")

    # Benchmark
    bench_parser = subparsers.add_parser("benchmark", help="Run performance benchmark")
    bench_parser.add_argument(
        "name",
        nargs="?",
        default="speedometer2",
        help="Benchmark name (default: speedometer2)",
    )

    # Info
    subparsers.add_parser("info", help="Show available profiling options")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Setup
    binary = get_chromium_binary(args.chromium_src, args.build_dir)
    if not binary.exists():
        print(f"Error: Chromium binary not found at {binary}")
        print(f"Build with: autoninja -C {args.build_dir} chrome")
        return 1

    output_dir = args.output_dir or Path(tempfile.mkdtemp(prefix="vessel_profile_"))
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Vessel Browser - Profiler")
    print("=" * 40)
    print(f"Binary: {binary}")
    print(f"Output: {output_dir}")
    print()

    # Execute command
    if args.command == "trace":
        run_with_tracing(binary, output_dir, args.duration)
    elif args.command == "memory":
        run_with_memory_profiling(binary, output_dir)
    elif args.command == "benchmark":
        run_benchmark(args.chromium_src, binary, args.name)
    elif args.command == "info":
        print("Available profiling options:")
        print()
        print("  trace    - Record startup trace (chrome://tracing)")
        print("  memory   - Launch with memory profiling hints")
        print("  benchmark - Run Telemetry benchmark")
        print()
        print("Common benchmarks:")
        print("  speedometer2                 - JavaScript performance")
        print("  system_health.common_desktop - Real-world browsing")
        print("  loading.desktop              - Page load times")
        print()
        print("For memory leak detection, build with ASan:")
        print("  gn gen out/asan --args='import(\"gn_args/asan.gn\")'")
        print("  autoninja -C out/asan chrome")

    return 0


if __name__ == "__main__":
    sys.exit(main())
