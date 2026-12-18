# CPU taskman

> [!WARNING]
> **Archived.** Development is paused. The source, license and build instructions are preserved for reference. Current TaskMan installers and automated checks cover [RAM TaskMan](../ramtaskman/README.md).

![CPU TaskMan application icon](assets/cputaskman-256.png)

See which processes are using the CPU on Windows and Linux. Sort by current CPU use, resident memory, or name, then open a process to inspect its files, handles, and windows where the operating system provides them.

The dashboard shows system CPU use and a recent trend. The process table shows CPU percentage, resident RAM (RSS), thread count, and accumulated CPU time. A CPU reading of 100% represents all logical CPUs combined. Current CPU use needs two samples, so the first reading appears as `n/a`. Unavailable values are `n/a` on screen and `null` in JSON.

## Historical launch instructions

| Environment | Command |
| --- | --- |
| Windows source | `run.cmd` |
| Linux source | `./run.sh` |
| Installed MSI or Debian package | `cputaskman` |
| Windows portable ZIP | Extract the ZIP and run `.\cputaskman.exe` from the extracted folder. |
| Linux portable ZIP | Extract the ZIP and run `./cputaskman` from the extracted folder. |

The source launchers require Python 3.11 or later and uv. The [packaging guide](packaging/PORTABLE.md) covers building the x64 MSI, Debian package, and native ZIPs. Use `--once` for one terminal report, `--json` for one JSON sample, or `--interval 2` to sample every two seconds.

## Inspect a process

| Key | Action |
| --- | --- |
| `/` | Filter by process name or PID. |
| `s` | Cycle sort order through CPU, memory, and name. |
| `P` or `Space` | Pause or resume sampling. |
| `A` or `F1` | Open About. |
| `T` or `F2` | Preview or choose a theme. |
| `Enter` | Open the selected process. |
| `r` | Refresh process details. |
| `Esc` | Return to the dashboard. |
| `q` | Quit. |

Choose **Processo** for the counters, architecture, runtime, and coverage notes. **File**, **Handle**, and **Finestre** show the corresponding details. The monitor reads these details on demand. A process that exits or whose PID has been reused loses its previous inspection result.

## Platform coverage

- **Windows** shows captured handle types and available names. The open-file list is best effort. The Windows count covers visible top-level windows on the current desktop. Architecture is reported when the system supplies it. A matching .NET diagnostic pipe can provide positive runtime evidence. Access and process lifetime can limit any reading.
- **Linux** shows open regular files and file descriptors from `/proc`. A lock is shown when descriptor metadata records it. These are observations from the accessible descriptors, with advisory lock information when the kernel supplies it. Window counts are unavailable on Linux in this release.

The monitor reads counters, paths, and other process metadata. It leaves processes running and does not read process memory, command lines, environment variables, or the contents of open files. An open file alone gives no evidence that another operation is blocked.

CPU taskman uses the same Python, Textual, and psutil stack as [RAM TaskMan](../ramtaskman/README.md). The dashboard and process-detail flow follow RAM TaskMan's adaptation of Scott Hanselman's [GPU Taskman](https://github.com/shanselman/gputaskman). See the [MIT license](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).

Windows and Linux are the target platforms. CPU taskman has no macOS backend or macOS validation.
