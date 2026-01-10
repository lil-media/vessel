# Vessel Browser - Testing & Profiling Guide

## Overview

This guide covers testing and profiling strategies for Vessel browser development.

## Quick Start

### Run Unit Tests
```bash
cd ~/chromium/src
autoninja -C out/Default unit_tests
./out/Default/unit_tests --gtest_filter="UBlockOriginInstallerTest*"
```

### Run Browser Tests
```bash
autoninja -C out/Default browser_tests
./out/Default/browser_tests --gtest_filter="TabSwitcherBrowserTest*"
```

### Run All Vessel Tests
```bash
# Unit tests (5 tests)
./out/Default/unit_tests --gtest_filter="UBlockOriginInstallerTest*"

# Browser tests (7 tests)
./out/Default/browser_tests --gtest_filter="TabSwitcherBrowserTest*"
```

### Using the Test Runner Script
```bash
cd ~/vessel-browser
./scripts/run_tests.py --type unit
./scripts/run_tests.py --type browser
./scripts/run_tests.py --type all
```

---

## Testing Strategy

### Tier 1: Patch Validation (CI)
Automated via GitHub Actions - validates patches apply cleanly.

Triggered on:
- Push to main
- Pull requests
- Weekly schedule (tests against Chromium HEAD)

### Tier 2: Unit Tests
Fast, isolated tests for custom logic.

**Vessel test files:**
- `chrome/browser/first_run/ublock_origin_installer_unittest.cc` (5 tests)

**UBlockOriginInstallerTest tests:**
- `AddsUBlockOriginWhenFeaturesEnabled` - Verifies uBlock added when features enabled
- `DoesNotAddWhenUBlockFeatureDisabled` - Verifies uBlock NOT added when feature disabled
- `DoesNotAddWhenInitialExternalExtensionsDisabled` - Verifies dependency on external extensions
- `DoesNotDuplicateIfAlreadyPresent` - Verifies no duplicate entries
- `PreservesOtherExtensions` - Verifies other extensions preserved

**Run:**
```bash
./out/Default/unit_tests --gtest_filter="UBlockOriginInstallerTest*"
```

### Tier 3: Browser Tests
Integration tests with full browser instance.

**Vessel test files:**
- `chrome/browser/ui/views/tab_switcher/tab_switcher_browsertest.cc` (7 tests)

**TabSwitcherBrowserTest tests:**
- `MruProviderReturnsActiveFirst` - Active tab is first in MRU list
- `MruProviderTabCount` - Correct tab count from provider
- `ControllerStartsAndCompletes` - Cycling lifecycle works
- `ControllerSingleTab` - Single tab handled gracefully
- `ControllerCycleWraps` - Wrap-around behavior works
- `ControllerCancelRestores` - Cancel restores original tab
- `MruOrderingAfterActivation` - MRU ordering after tab changes

**Run:**
```bash
./out/Default/browser_tests --gtest_filter="TabSwitcherBrowserTest*"
```

### Tier 4: Manual Smoke Tests
Pre-release checklist:
- [ ] Browser launches without crash
- [ ] Ctrl+Tab shows MRU switcher (centered)
- [ ] Tab cycling works forward/backward
- [ ] Ctrl release commits selection
- [ ] Fresh profile: uBlock Origin auto-installs
- [ ] uBlock Origin blocks ads
- [ ] Normal browsing works

---

## Profiling

### Startup Tracing
```bash
./scripts/profile.py trace

# Or manually:
./out/Default/Chromium.app/Contents/MacOS/Chromium \
  --trace-startup \
  --trace-startup-file=trace.json \
  --user-data-dir=/tmp/vessel-profile
```

Open `chrome://tracing` and load the trace file.

### Memory Profiling
```bash
./scripts/profile.py memory
```

Then in the browser:
1. Go to `chrome://memory-internals`
2. Enable heap profiling
3. Use the browser
4. Save dump
5. Analyze in `chrome://tracing`

### Performance Benchmarks
```bash
# Quick JavaScript benchmark
./scripts/profile.py benchmark speedometer2

# Full system health benchmark
./scripts/profile.py benchmark system_health.common_desktop
```

---

## ASan Build (Memory Error Detection)

AddressSanitizer detects memory errors like use-after-free and buffer overflows.

### Build
```bash
cd ~/chromium/src
gn gen out/asan --args='import("~/vessel-browser/gn_args/asan.gn")'
autoninja -C out/asan chrome
```

### Run
```bash
./out/asan/Chromium.app/Contents/MacOS/Chromium --no-sandbox
```

Use the browser normally - ASan will report any memory errors to stderr.

---

## Writing Tests

### Unit Test Template
```cpp
#include "testing/gtest/include/gtest/gtest.h"

namespace tab_switcher {

class MyFeatureTest : public testing::Test {
 protected:
  void SetUp() override {
    // Setup
  }
};

TEST_F(MyFeatureTest, DoesTheThing) {
  // Arrange
  // Act
  // Assert
  EXPECT_EQ(expected, actual);
}

}  // namespace tab_switcher
```

### Browser Test Template
```cpp
#include "chrome/test/base/in_process_browser_test.h"
#include "content/public/test/browser_test.h"

class MyFeatureBrowserTest : public InProcessBrowserTest {
 public:
  MyFeatureBrowserTest() = default;
};

IN_PROC_BROWSER_TEST_F(MyFeatureBrowserTest, WorksInRealBrowser) {
  // Full browser is available via browser()
  EXPECT_TRUE(browser()->tab_strip_model()->count() > 0);
}
```

### Adding Tests to BUILD.gn
```gn
source_set("unit_tests") {
  testonly = true
  sources = [
    "my_feature_unittest.cc",
  ]
  deps = [
    "//testing/gtest",
  ]
}
```

---

## Useful Commands

```bash
# List available test targets
gn ls out/Default | grep test

# Run tests with verbose output
./out/Default/unit_tests --gtest_filter="*" -v

# Run tests single-threaded (for debugging)
./out/Default/browser_tests --test-launcher-jobs=1

# Run specific test multiple times
./out/Default/unit_tests --gtest_filter="MyTest*" --gtest_repeat=10

# Run disabled tests
./out/Default/unit_tests --gtest_also_run_disabled_tests
```

---

## CI/CD

GitHub Actions workflow (`.github/workflows/patch-check.yml`):
- Validates patches apply to pinned Chromium version
- Weekly check against Chromium HEAD
- Manual trigger available

To run locally:
```bash
cd ~/chromium/src
git checkout $(grep CHROMIUM_COMMIT ~/vessel-browser/CHROMIUM_VERSION | cut -d= -f2)
for patch in $(cat ~/vessel-browser/patches/series); do
  git apply ~/vessel-browser/patches/$patch
done
```
