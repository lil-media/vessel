# Vessel Browser

A Chromium-based browser with enhanced features and privacy improvements.

## Features

- **Arc-style Tab Switcher**: Press Ctrl+Tab to see a visual MRU (Most Recently Used) tab switcher. Keep holding Ctrl and press Tab to cycle through tabs. Release Ctrl to switch to the selected tab.

- **uBlock Origin Pre-installed**: uBlock Origin is automatically installed on first run, providing ad blocking out of the box.

- **macOS 15.5 SDK Compatibility**: Includes fixes for building on the latest macOS SDK.

## Building Vessel

Vessel is distributed as a set of patches on top of Chromium. You'll need to:
1. Set up a Chromium build environment
2. Apply Vessel's patches
3. Build

### Prerequisites

- A working [Chromium build environment](https://chromium.googlesource.com/chromium/src/+/main/docs/get_the_code.md)
- Python 3.8+
- About 100GB free disk space

### Quick Start

```bash
# Clone this repository
git clone https://github.com/user/vessel-browser.git
cd vessel-browser

# Fetch Chromium source (or point to existing checkout)
export CHROMIUM_SRC=~/chromium/src
python3 scripts/fetch_chromium.py

# Apply Vessel patches
python3 scripts/apply_patches.py

# Build
python3 scripts/build.py --config release
```

### Detailed Build Instructions

#### 1. Set up Chromium

If you don't have a Chromium checkout, follow [Chromium's official guide](https://chromium.googlesource.com/chromium/src/+/main/docs/get_the_code.md).

If you already have Chromium checked out, set the `CHROMIUM_SRC` environment variable:

```bash
export CHROMIUM_SRC=/path/to/chromium/src
```

#### 2. Fetch the correct Chromium version

```bash
python3 scripts/fetch_chromium.py
```

This will checkout the Chromium commit that Vessel patches are based on.

#### 3. Apply patches

```bash
# Test patches first (dry run)
python3 scripts/apply_patches.py --dry-run

# Apply patches
python3 scripts/apply_patches.py
```

#### 4. Build

```bash
# Release build (recommended)
python3 scripts/build.py --config release

# Debug build (for development)
python3 scripts/build.py --config debug

# Specify output directory
python3 scripts/build.py --out-dir out/Vessel
```

### Running Vessel

After building, run the browser:

**macOS:**
```bash
open $CHROMIUM_SRC/out/Release/Chromium.app
```

**Linux:**
```bash
$CHROMIUM_SRC/out/Release/chrome
```

## Patches

| Patch | Description |
|-------|-------------|
| `0001-macos-sdk-compat.patch` | Fixes for macOS 15.5 SDK compatibility |
| `0002-tab-switcher-mru.patch` | Arc-style MRU tab switcher |
| `0003-ublock-origin-autoinstall.patch` | Auto-install uBlock Origin on first run |

## Contributing

Contributions are welcome! To add a new feature:

1. Make changes in the Chromium source tree
2. Create a commit with a descriptive message
3. Export as a patch: `git format-patch -1 HEAD --stdout > patches/NNNN-feature-name.patch`
4. Add to `patches/series`
5. Submit a pull request

## License

Vessel patches are provided under the BSD 3-Clause License, same as Chromium.

See [Chromium's license](https://chromium.googlesource.com/chromium/src/+/main/LICENSE) for the underlying browser code.

## Acknowledgments

- The [Chromium](https://www.chromium.org/) project
- [uBlock Origin](https://github.com/gorhill/uBlock) for the excellent ad blocker
- [Arc Browser](https://arc.net/) for UI inspiration
