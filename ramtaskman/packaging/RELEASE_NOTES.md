# RAM TaskMan 0.1.5

The Windows portable executable and both MSI installers carry a timestamped
Authenticode signature from Certum. Before publishing, GitHub Actions checks
the expected certificate and verifies that both installers contain the same
signed executable as the portable ZIP.

## What's changed

- Choose a terminal theme and access About and Themes from the keyboard.
- Browse for a capture file when opening or saving region samples.
- Keep the RAM value visible on narrow dashboards when `--ram-price` is set.
- Share table navigation between the region list and the comparison view.
- Keep dashboard table preparation, comparison state, measurement scheduling,
  and memory bar rendering in dedicated components.

## Downloads and upgrades

| Use | Windows x64 | Linux x64 |
| --- | --- | --- |
| Standalone RAM TaskMan | `ramtaskman-0.1.5-windows-x64.msi` or portable ZIP | `ramtaskman_0.1.5_amd64.deb` or portable ZIP |
| Upgrade an existing TaskMan installation | `taskman-0.1.5-windows-x64.msi` | `taskman_0.1.5_amd64.deb` |

Use the same MSI family when upgrading. Both installers are per-user and
include RAM TaskMan. Extract the complete portable ZIP before starting it.
Linux portable bundles require glibc 2.35 or later. SHA-256 checksums and
Python source distributions accompany the native packages.

Development and verification cover Windows and Linux. The macOS backend
remains experimental.
