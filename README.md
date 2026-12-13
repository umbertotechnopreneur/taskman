# TaskMan

See where your computer's resources go.

TaskMan brings two focused terminal monitors together: **RAM TaskMan** for memory and **CPU TaskMan** for processor activity. Both run on Windows and Linux, use Python, Textual and psutil, and keep their own commands and package identities.

By [Umberto Giacobbi](https://umbertogiacobbi.biz) and contributors.

[Choose a monitor](#choose-a-monitor) · [Get started](#get-started) · [Packages and platforms](#packages-and-platforms) · [Contribute](#contribute)

![RAM TaskMan showing system memory, application groups and sampling coverage on Windows](ramtaskman/docs/images/dashboard-windows.png)

*RAM TaskMan's Windows dashboard. Its system view and application list put memory use in context.*

## Choose a monitor

| Tool | Start here when you want to… | What you can inspect |
| --- | --- | --- |
| [RAM TaskMan](ramtaskman/README.md) | Find which applications use memory and where it goes. | System memory, per-application and per-process RAM, Linux PSS, available USS, swap, and capture comparisons. |
| [CPU TaskMan](cputaskman/README.md) | Find which processes are busy now. | CPU trends, per-process CPU and RSS, plus files, handles and windows where the OS provides them. |

**RAM TaskMan** lets you move from the system total to an application and its processes. It can save and compare captures to investigate memory changes. RSS includes shared pages, so it is not a reliable sum of private memory; the [RAM guide](ramtaskman/docs/guida.md) explains each metric and its coverage.

**CPU TaskMan** sorts processes by CPU, memory or name and opens details on demand. A current CPU percentage needs two samples. File, handle and window information depends on the platform and access permissions. See its [README](cputaskman/README.md) for controls and limits.

## Get started

From the repository root, enter the app directory and use its source launcher:

| App | Windows | Linux |
| --- | --- | --- |
| RAM TaskMan | `cd ramtaskman; .\run.cmd` | `cd ramtaskman && ./run.sh` |
| CPU TaskMan | `cd cputaskman; .\run.cmd` | `cd cputaskman && ./run.sh` |

Source launchers require Python 3.11 or later and [uv](https://docs.astral.sh/uv/). The first launch may download locked dependencies. Both apps support `--once` for a single text report and `--json` for a structured sample. RAM TaskMan starts in Italian; add `--language en` for English.

## Packages and platforms

| Option | Use it for |
| --- | --- |
| [RAM TaskMan packages](ramtaskman/packaging/PORTABLE.md) | Its own Windows MSI, portable ZIPs and Debian package. |
| [CPU TaskMan packages](cputaskman/packaging/PORTABLE.md) | Its own Windows MSI, portable ZIPs and Debian package. |
| [TaskMan suite](packaging/README.md) | One installer for both commands; see its guide for the current build and verification status. |

Windows and Linux are the development and verification targets. RAM TaskMan's macOS backend is experimental and unvalidated; CPU TaskMan has no macOS backend. Package availability and platform requirements are described in each linked guide. The apps can be installed side by side, with separate `ramtaskman` and `cputaskman` commands.

## Built to explain its readings

An unavailable measurement appears as `n/a` in the interface and `null` in JSON. The monitors show sampling coverage and avoid presenting stale readings as current. Diagnostics read permitted process metadata; they do not read process memory, command lines, environment variables or file contents, and they do not stop processes.

The repository keeps each application's source, dependencies, tests, documentation and packaging in its own folder. The shared [packaging guide](packaging/README.md) covers the combined installer. Source builds and platform checks are documented with each app.

## Contribute

Try a monitor, report a reproducible issue, improve a guide or help with a platform you can test. Include the app, OS and steps to reproduce, and leave private process information out of reports. Start with the [RAM TaskMan contribution guide](ramtaskman/CONTRIBUTING.md) or the [CPU TaskMan README](cputaskman/README.md).

Both apps use the MIT license and retain their original notices and third-party attributions. RAM TaskMan adapts parts of Scott Hanselman's [GPU Taskman](https://github.com/shanselman/gputaskman); see its [provenance](ramtaskman/docs/upstream.md). The projects were built with AI assistance under [VibeWare](https://umbertogiacobbi.biz/vibeware/manifesto/), with human direction and review.
