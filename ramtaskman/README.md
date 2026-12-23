# ramtaskman

See how much RAM each application uses on **Windows and Linux**. Start with the
system total, select an application to see its processes, or compare two
captures to find which memory regions grew.

[Download ramtaskman](https://github.com/umbertotechnopreneur/taskman/releases/latest) · [Get started](#get-started) · [User guide](docs/guida.md) · [Read the launch announcement](https://umbertogiacobbi.biz/news/ram-taskman-release/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=ramtaskman_launch_news)

[English](README.md) · [Italiano](docs/i18n/README.it.md) · [中文（简体）](docs/i18n/README.zh.md) · [한국어](docs/i18n/README.ko.md) · [Français](docs/i18n/README.fr.md) · [Tiếng Việt](docs/i18n/README.vi.md) · [Español](docs/i18n/README.es.md) · [Português](docs/i18n/README.pt.md) · [Deutsch](docs/i18n/README.de.md) · [日本語](docs/i18n/README.ja.md)

![Windows dashboard showing RAM in use and available, sampling coverage and recent history](docs/images/dashboard-windows.png)

*Windows dashboard example. The bar shows RAM in use and available, with recent
samples in the charts below.*

## Get started

The x64 packages include Python and the app's dependencies.

| Download | First launch |
| --- | --- |
| Windows MSI | Install for your user account. Open a new terminal and run `ramtaskman --language en`. |
| Windows portable ZIP | Extract the whole ZIP. In the extracted folder, run `.\ramtaskman.exe --language en`. |
| Linux portable ZIP | Extract the whole ZIP and run `./ramtaskman --language en`. Requires glibc 2.35 or newer. |
| Debian / Ubuntu package | In the download folder, run `sudo apt install ./ramtaskman_*_amd64.deb`, then `ramtaskman --language en`. |

For supported OS versions, signing and installation details, see the [package guide](packaging/PORTABLE.md).

**From source**, open the `ramtaskman` folder. The minimum Python version is 3.11.
The checkout defaults to Python 3.13. On Windows, use an installed Python and
[uv](https://docs.astral.sh/uv/) to prepare the environment once, then repeat
this step when the project or its locked dependencies change.

```powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_DOWNLOADS = 'never'
uv sync --locked --inexact --python 3.13
```

Start with `.\run.cmd --language en`. It runs the local source with the prepared
`.venv` and never installs or synchronizes packages. To use a different environment,
set `UV_PROJECT_ENVIRONMENT` before both setup and launch. On Linux use
`./run.sh --language en` to prepare and run the app.
Italian is the default. Use `--once` for one text report or `--json` for structured output.

Run `ramtaskman --about --language en` for plain-text product information without sampling.
`--version` prints only the version number.

By default, RAM TaskMan attempts to send crash reports, sampling errors and certain command-line failures to Sentry. Reports contain the app version, error type, operation and method names, not process data or exception messages. Sentry receives the request and may see its source IP address. Set `VIBEWARE_ERROR_REPORTING=off` to disable reporting. [Sentry build configuration](docs/sentry-build.md).

## Explore memory

RAM TaskMan opens in full diagnostics. The first interactive launch shows a
short guide to the two views, navigation, search and region comparisons. Press
`m` to switch to the compact dashboard. Applications are sorted by PSS on Linux
or USS on Windows by default.

| To… | Press |
| --- | --- |
| Open diagnostics or return to the compact dashboard | `m` |
| Cycle the system RAM bar, app USS breakdown and numbers only | `l` in diagnostics |
| See processes in the selected application | `Enter` |
| Switch between applications and all processes | `g` |
| Show all entries or the first 30 | `U` |
| Pause or resume sampling | `P` |
| Open contextual help | `F1` |
| Find an action or edit common CLI preferences | `Ctrl+K` |
| Open About | `A` |
| Preview and choose a theme | `T` or `F2` |
| Search by name, executable or PID | `/` |
| Inspect memory details for a row | `d` |
| Open a process's memory regions | `r` on a process |
| Compare two region readings | In the region view, press `b` to mark Before. Make the change you want to observe, then press `c` to compare. |
| Read the metric definitions | `?` |
| Quit the monitor | `q` from the dashboard |

Use `/` to search the dashboard or memory regions as you type. Press `Enter` to keep the filter and return to the results. Press `Esc` while editing to restore the previous search and selection when that row still exists. The region reader also restores the previous page.

In `Ctrl+K`, search for a command, move with the arrow keys and press `Enter`. The available actions follow the current view. In **Shared CLI preferences**, press `Space` to toggle an option, `Enter` to apply changes, or `Esc` to discard them. Compact mode selects the slim dashboard. The `M` shortcut still switches layouts for this session.

The common settings live beside `theme.txt` in `%APPDATA%/VibeWare/CLI` on Windows or `$XDG_CONFIG_HOME/VibeWare/CLI` on Linux (default `~/.config/VibeWare/CLI`). Each UTF-8 file contains one value. `emoji.txt`, `motion.txt` and `color.txt` accept `on` or `off`. `density.txt` accepts `normal` or `compact`. Missing files keep the app defaults. `NO_COLOR` takes precedence for the session. If the theme is invalid, press `T` and choose a valid theme in the affected scope.

![The built-in help screen opened with the question mark key on Windows](docs/images/help-windows.png)

*The `?` help table explains the counters. In the USS row, `Private_Clean` and
`Private_Dirty` are the Linux names for private pages.*

On both platforms **USS** measures memory private to a process. **RSS** includes
shared pages, so adding RSS across processes can count a page more than once.
Linux also reports **PSS**, which divides shared pages among the processes using
them, and per-process swap. Missing readings appear as **n/a** in the UI and
`null` in JSON. Application groups are best-effort and show their measurement coverage.

The project develops and tests on Linux and Windows. The Windows region view
shows virtual address ranges and is experimental. The experimental macOS backend
is untested and unvalidated by the project. [Platform support and controls](docs/guida.md#platform-support) · [Save and replay captures](docs/guida.md#ab-comparison-and-captures)

## RAM value and monthly allocation

To estimate each app's share of a RAM purchase, enter the price of all the RAM
in the machine. This command spreads the cost of a €320 kit over 36 months.

```sh
ramtaskman --language en --ram-price 320 --ram-currency EUR --ram-months 36
```

The estimate uses PSS on Linux and USS on Windows, relative to the RAM capacity
visible to the OS. Omit `--ram-months` for the full hardware value. [Formula and capacity options](docs/guida.md#ram-value-and-monthly-allocation)

## RAM and GPU on stacked displays

GPU Taskman runs on the upper monitor and RAM TaskMan on the lower one.
Open either workstation photo at full resolution.

<p align="center">
  <a href="docs/images/workstation-green.jpg"><img src="docs/images/workstation-green.jpg" alt="GPU Taskman above RAM TaskMan on a workstation with green lighting" width="48%"></a>
  <a href="docs/images/workstation-violet.jpg"><img src="docs/images/workstation-violet.jpg" alt="GPU Taskman above RAM TaskMan on a workstation with violet lighting" width="48%"></a>
</p>

## Credits and license

ramtaskman adapts parts of the terminal UI from Scott Hanselman's **GPU Taskman**.
Thank you, Scott, for the original work. You can use, modify and share this
project under the MIT license. Keep the copyright and permission notices with your copy.
[GPU Taskman](https://github.com/shanselman/gputaskman) · [Provenance](docs/upstream.md) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

I created ramtaskman with AI assistance as part of VibeWare. I define its purpose,
guide the implementation, and take responsibility for checking functionality,
performance, and security. Corrections from users and native speakers are welcome,
including for the AI-assisted translations.

**Umberto Giacobbi** · [VibeWare manifesto](https://umbertogiacobbi.biz/vibeware/manifesto) · [umbertogiacobbi.biz](https://umbertogiacobbi.biz) · [Terms](https://umbertogiacobbi.biz/terms/) · [Privacy](https://umbertogiacobbi.biz/privacy/)

[Documentation index](docs/README.md) · [Contributing](CONTRIBUTING.md) · [CI](https://github.com/umbertotechnopreneur/taskman/actions/workflows/ci.yml)
