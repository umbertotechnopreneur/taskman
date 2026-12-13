# TaskMan 0.1.2 — Release 13 dicembre

December 13, 2026. This release follows [RAM TaskMan 0.1.1](https://github.com/umbertotechnopreneur/taskman/releases/tag/v0.1.1).

RAM TaskMan is now part of the TaskMan repository and remains its main project.
The standalone `ramtaskman` command is available in all the same package formats.
The optional TaskMan suite adds experimental CPU TaskMan 0.1.0, which shows
CPU usage by process and provides on-demand process details where the operating
system makes them available. Each app has a separate command.

## Downloads

| Use | Windows x64 | Linux x64 |
| --- | --- | --- |
| RAM TaskMan only | `ramtaskman-0.1.2-windows-x64.msi` or portable ZIP | `ramtaskman_0.1.2_amd64.deb` or portable ZIP |
| Both apps | `taskman-0.1.2-windows-x64.msi` | `taskman_0.1.2_amd64.deb` |

The Windows MSIs install for the current user and add Start menu shortcuts and
terminal commands to the user `PATH`. Open a new terminal after installation.
The Windows packages built in GitHub Actions are unsigned. Linux bundles require
glibc 2.35 or later. The suite DEB replaces separate TaskMan app packages through
apt. Native packages include Python and dependencies. SHA-256 checksums and the
RAM TaskMan source distributions are provided with the downloads.

The repository README now includes a gallery and links for both apps. Since the
0.1.1 baseline, [PR #6](https://github.com/umbertotechnopreneur/taskman/pull/6)
and [PR #7](https://github.com/umbertotechnopreneur/taskman/pull/7) updated CI
artifact retention and cleanup.

The release workflow gates publication on Windows and Linux tests and native
package checks. The RAM TaskMan macOS backend remains experimental and outside
the project's test matrix.
