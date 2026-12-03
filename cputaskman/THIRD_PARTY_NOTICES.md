> **File name** `THIRD_PARTY_NOTICES.md`<br>
> **Full path** `E:\taskman\cputaskman\THIRD_PARTY_NOTICES.md`<br>
> **Relative to the TaskMan repository root** `cputaskman/THIRD_PARTY_NOTICES.md`

# Third-party notices and components

CPU taskman is distributed under the [MIT license](LICENSE). Retain the copyright and license notices when redistributing it or substantial portions of its code.

## Provenance

CPU taskman adapts the dashboard structure and Textual styling from [RAM TaskMan](../ramtaskman/README.md), which derives from Scott Hanselman's [GPU Taskman](https://github.com/shanselman/gputaskman). See [RAM TaskMan's provenance note](../ramtaskman/docs/upstream.md) for the original source and adaptation history.

GPU Taskman is copyright (c) 2026 Scott Hanselman. Its MIT notice is included in `LICENSE`.

## Application dependencies

Python package versions are recorded in `uv.lock`. The wheel installs its dependencies separately. Native ZIP, MSI, and Debian packages include the Python runtime and packaged dependency notices in `licenses/`.

| Component | License | Use |
| --- | --- | --- |
| [psutil](https://github.com/giampaolo/psutil) | BSD-3-Clause | Process counters and metadata |
| [Textual](https://github.com/Textualize/textual) | MIT | Terminal interface |
| [Rich](https://github.com/Textualize/rich) | MIT | Terminal rendering |
| [Pygments](https://github.com/pygments/pygments) | BSD-2-Clause | Syntax highlighting |
| [markdown-it-py](https://github.com/executablebooks/markdown-it-py), [mdit-py-plugins](https://github.com/executablebooks/mdit-py-plugins), [mdurl](https://github.com/executablebooks/mdurl), [linkify-it-py](https://github.com/tsutsu3/linkify-it-py) | MIT | Textual Markdown and link processing |
| [platformdirs](https://github.com/tox-dev/platformdirs) | MIT | Platform paths used by dependencies |
| [typing-extensions](https://github.com/python/typing_extensions) | PSF-2.0 | Type annotation support |

[uv_build](https://github.com/astral-sh/uv) is available under MIT or Apache-2.0 and builds Python distributions. [PyInstaller](https://pyinstaller.org/) is GPL-2.0-or-later with its bootloader exception and builds the native application folder. Python is distributed under the PSF license and its accompanying notices.

> **File name** `THIRD_PARTY_NOTICES.md`<br>
> **Full path** `E:\taskman\cputaskman\THIRD_PARTY_NOTICES.md`<br>
> **Relative to the TaskMan repository root** `cputaskman/THIRD_PARTY_NOTICES.md`
