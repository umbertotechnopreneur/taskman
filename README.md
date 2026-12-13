# TaskMan

**What's using all my RAM? Which process is keeping the CPU busy?**

Two terminal tools for Windows and Linux, by [Umberto Giacobbi] and contributors.

[![Latest RAM TaskMan release](https://img.shields.io/github/v/release/umbertotechnopreneur/taskman?label=RAM%20release)][latest-release]
[![Python checks](https://github.com/umbertotechnopreneur/taskman/actions/workflows/ci.yml/badge.svg?branch=main)][checks]
[![CPU package builds](https://github.com/umbertotechnopreneur/taskman/actions/workflows/cpu-package.yml/badge.svg?branch=main)][cpu-builds]
[![Platforms: Windows and Linux](https://img.shields.io/badge/platforms-Windows%20%7C%20Linux-2463a3)][packages]
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](#credits-and-license)

[See it in action](#see-it-in-action) · [Meet the tools](#meet-the-tools) · [Browse releases][releases] · [Visit our site][project-site]

## See it in action

<table>
  <tr>
    <td width="50%"><a href="ramtaskman/docs/images/dashboard-windows.png"><img src="ramtaskman/docs/images/dashboard-windows.png" alt="RAM TaskMan dashboard on Windows with system memory and application groups" width="100%"></a></td>
    <td width="50%"><a href="ramtaskman/docs/images/regions-comparison.png"><img src="ramtaskman/docs/images/regions-comparison.png" alt="RAM TaskMan comparing memory regions between two Linux samples" width="100%"></a></td>
  </tr>
  <tr>
    <td><strong>Windows dashboard</strong><br>See which applications are using memory.</td>
    <td><strong>Linux capture comparison</strong><br>See which memory regions grew between samples.</td>
  </tr>
</table>

[Open the full gallery][gallery] · [Explore RAM TaskMan on our site][project-site]

## Meet the tools

### <img src="ramtaskman/assets/ramtaskman-256.png" width="32" height="32" alt=""> RAM TaskMan

**Find out where your memory went.** Start with the system total, open an application to see its processes, or compare saved captures when memory usage keeps climbing. Linux adds PSS and per-process swap. Available metrics depend on the platform and access to the process.

[Download RAM TaskMan][latest-release] · [README and translations](ramtaskman/README.md) · [User guide](ramtaskman/docs/guida.md)

### <img src="cputaskman/assets/cputaskman-256.png" width="32" height="32" alt=""> CPU TaskMan

**Find the process keeping your CPU busy.** Watch system activity, sort processes by CPU or memory, and open a process to inspect its files, handles or windows where the OS provides that information.

[CPU TaskMan README](cputaskman/README.md) · [Package guide](cputaskman/packaging/PORTABLE.md) · [Package build runs][cpu-builds]

## Install or run from source

The two monitors can run side by side as `ramtaskman` and `cputaskman`. Use the [individual package guides](#meet-the-tools) or see the [combined installer guide][packages] for Windows x64 and Debian amd64.

To run from source, install Python 3.11+ and [uv](https://docs.astral.sh/uv/). From either app directory, run `.\run.cmd` in PowerShell or `./run.sh` on Linux. Use `--once` for one text report or `--json` for a structured sample. Add `--language en` to start RAM TaskMan in English.

Development and verification cover Windows and Linux. RAM TaskMan's experimental macOS backend is untested and outside CI. CPU TaskMan has no macOS backend.

## Credits and license

RAM TaskMan adapts parts of the terminal interface from Scott Hanselman's [GPU Taskman](https://github.com/shanselman/gputaskman). Both apps use the MIT license and retain their upstream notices. [Provenance](ramtaskman/docs/upstream.md) · [RAM license](ramtaskman/LICENSE) · [CPU license](cputaskman/LICENSE)

Want to help? [Open an issue](https://github.com/umbertotechnopreneur/taskman/issues) with the app, operating system and steps to reproduce, or see the [contribution guide](ramtaskman/CONTRIBUTING.md).

---

### This is VibeWare · [Manifesto][manifesto]

I built TaskMan with AI assistance. I choose what the tools should do, guide the implementation and take responsibility for reviewing how they work. The source and measurement notes are here for you to inspect and improve.

[UmbertoGiacobbi.biz][studio-site] · [VibeKit on GitHub](https://github.com/umbertotechnopreneur/VibeKit) · [Terms][terms] · [Privacy][privacy]

[Umberto Giacobbi]: https://umbertogiacobbi.biz/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=byline
[studio-site]: https://umbertogiacobbi.biz/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=vibeware_footer
[project-site]: https://umbertogiacobbi.biz/ramtaskman/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=product_page
[manifesto]: https://umbertogiacobbi.biz/vibeware/manifesto/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=manifesto
[terms]: https://umbertogiacobbi.biz/terms/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=terms
[privacy]: https://umbertogiacobbi.biz/privacy/?utm_source=github&utm_medium=readme&utm_campaign=taskman&utm_content=privacy
[latest-release]: https://github.com/umbertotechnopreneur/taskman/releases/latest
[releases]: https://github.com/umbertotechnopreneur/taskman/releases
[checks]: https://github.com/umbertotechnopreneur/taskman/actions/workflows/ci.yml
[cpu-builds]: https://github.com/umbertotechnopreneur/taskman/actions/workflows/cpu-package.yml
[packages]: packaging/README.md
[gallery]: ramtaskman/docs/images/README.md
