# CPU taskman

> [!WARNING]
> **Archived.** Development is paused. The source, license and build instructions are preserved for reference. Current TaskMan installers and automated checks cover [RAM TaskMan](../ramtaskman/README.md).

The native release builder runs extracted-bundle smoke checks only when passed
`--verify`. Run those checks only when explicitly authorized.

![CPU TaskMan application icon](assets/cputaskman-256.png)

See which processes are using the CPU on Windows and Linux. Sort by current CPU use, resident memory, or name, then open a process to inspect its files, handles, and windows where the operating system provides them.

The dashboard shows system CPU use and a recent trend. The process table shows CPU percentage, resident RAM (RSS), thread count, and accumulated CPU time. A CPU reading of 100% represents all logical CPUs combined. Current CPU use needs two samples, so the first reading appears as `n/a`. Unavailable values are `n/a` on screen and `null` in JSON.

By default, CPU TaskMan attempts to send crash reports to Sentry. Reports contain the app version, error type, operation and method names, not process data or exception messages. Sentry receives the request and may see its source IP address. Set `VIBEWARE_ERROR_REPORTING=off` to disable reporting. [Sentry build configuration](../ramtaskman/docs/sentry-build.md).

## Historical launch instructions

| Environment | Command |
| --- | --- |
| Windows source | `run.cmd` |
| Linux source | `./run.sh` |
| Installed MSI or Debian package | `cputaskman` |
| Windows portable ZIP | Extract the ZIP and run `.\cputaskman.exe` from the extracted folder. |
| Linux portable ZIP | Extract the ZIP and run `./cputaskman` from the extracted folder. |

The source requires Python 3.11 or later. The checkout defaults to Python 3.13. In the `cputaskman` folder, use an installed Python and uv to prepare the Windows environment once, or when the project or lock file changes.

```powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_DOWNLOADS = 'never'
uv sync --locked --inexact --python 3.13
```

Run `.\run.cmd` to launch the local source with the prepared `.venv`. Startup never installs or synchronizes packages. Set `UV_PROJECT_ENVIRONMENT` before both setup and launch if you use a different environment. Linux still uses uv at launch.

The [packaging guide](packaging/PORTABLE.md) covers the historical x64 MSI, Debian package and native ZIPs. Use `--once` for one terminal report, `--json` for one JSON sample, or `--interval 2` to sample every two seconds.

Run `cputaskman --about` for plain-text product information without sampling. `--version` prints only the version number.

## Inspect a process

| Key | Action |
| --- | --- |
| `/` | Filter by process name or PID. |
| `s` | Cycle sort order through CPU, memory, and name. |
| `P` or `Space` | Pause or resume sampling. |
| `F1` | Show help for the current view. |
| `Ctrl+K` | Search commands and open common CLI preferences. |
| `A` | Open About. |
| `T` or `F2` | Preview or choose a theme. |
| `Enter` | Open the selected process. |
| `r` | Refresh process details. |
| `Esc` | Return to the dashboard. |
| `q` | Quit. |

Search with `/`, Tab or a click in the search field. `Enter` keeps the filter and returns to the results. `Esc` while editing restores the previous query, scroll position and the same process if it still exists. Press `Esc` in the table to clear an active filter.

Press `A` for About. `V` copies just the version if your terminal allows clipboard access. You can also select the displayed version. `M` opens the VibeWare manifesto, `G` the project source and `U` the author's website. Close with `Esc`, `A` or `Enter` to return to the same view.

In `Ctrl+K`, type a command or select **Preferenze comuni delle CLI**. Use the arrows to move, `Space` to change a value, `Enter` to apply changes and `Esc` to cancel. Compact mode hides the history graph and secondary columns even in a large terminal. `NO_COLOR` overrides the color preference for the session.

Common preferences are independent UTF-8 files alongside `theme.txt` in `%APPDATA%/VibeWare/CLI` on Windows or `$XDG_CONFIG_HOME/VibeWare/CLI` on Linux (default `~/.config/VibeWare/CLI`). Set `emoji.txt`, `motion.txt` and `color.txt` to `on` or `off`, and `density.txt` to `compact` or `normal`. Missing files keep the app defaults. Press `T` to replace an invalid theme in the affected scope.

Choose **Processo** for the counters, architecture, runtime, and coverage notes. **File**, **Handle**, and **Finestre** show the corresponding details. The monitor reads these details on demand. A process that exits or whose PID has been reused loses its previous inspection result.

## Platform coverage

- **Windows** shows captured handle types and available names. The open-file list is best effort. The Windows count covers visible top-level windows on the current desktop. Architecture is reported when the system supplies it. A matching .NET diagnostic pipe can provide positive runtime evidence. Access and process lifetime can limit any reading.
- **Linux** shows open regular files and file descriptors from `/proc`. A lock is shown when descriptor metadata records it. These are observations from the accessible descriptors, with advisory lock information when the kernel supplies it. Window counts are unavailable on Linux in this release.

The monitor reads counters, paths, and other process metadata. It leaves processes running and does not read process memory, command lines, environment variables, or the contents of open files. An open file alone gives no evidence that another operation is blocked.

CPU taskman uses the same Python, Textual, and psutil stack as [RAM TaskMan](../ramtaskman/README.md). The dashboard and process-detail flow follow RAM TaskMan's adaptation of Scott Hanselman's [GPU Taskman](https://github.com/shanselman/gputaskman). See the [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).

Windows and Linux are the target platforms. CPU taskman has no macOS backend or macOS validation.
