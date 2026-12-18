# RAM TaskMan 0.1.3

RAM TaskMan now opens in full diagnostics. On your first interactive launch, a short guide shows how to switch views, open an application's processes, search, and compare two memory samples. Press `m` to switch between full diagnostics and the compact dashboard.

## What's changed

- The compact dashboard fits an 80 × 24 terminal. It shows system RAM, the last sample time, measurement coverage, and shortcuts for the current view.
- Applications are ranked by proportional set size (PSS) on Linux and unique set size (USS) on Windows when those readings are available. If no application can be ranked by memory, the dashboard lists them by name and offers the process view.
- In the region view, press `b` to mark Before and `c` to capture After when needed and compare. Press `Esc` to go back to the same row. You can save one sample or both for offline review.
- Experimental Windows region comparisons start with virtual address space. Dashboard updates keep the selection when the table layout and row order stay the same.
- Interface labels and built-in help have been updated in all ten languages.
- CPU TaskMan has been archived. The TaskMan-named installers now contain RAM TaskMan and keep their existing package identities.

## Downloads and upgrades

| Use | Windows x64 | Linux x64 |
| --- | --- | --- |
| Standalone RAM TaskMan | `ramtaskman-0.1.3-windows-x64.msi` or portable ZIP | `ramtaskman_0.1.3_amd64.deb` or portable ZIP |
| Upgrade an existing TaskMan installation | `taskman-0.1.3-windows-x64.msi` | `taskman_0.1.3_amd64.deb` |

The Windows MSI installs for the current user. Open **RAM TaskMan** from Start or run `ramtaskman` in a new terminal. Windows packages built in GitHub Actions are unsigned.

Linux portable bundles require glibc 2.35 or later. The TaskMan Debian package can replace the standalone RAM TaskMan Debian package through apt. Native downloads include Python and the app's dependencies. SHA-256 checksums and Python source distributions are also available.

Development and verification cover Windows and Linux. The macOS backend remains experimental.
