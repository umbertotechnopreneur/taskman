> **File name** `README.md`<br>
> **Full path** `E:\taskman\README.md`<br>
> **Path relative to the repository root** `README.md`

# TaskMan

Two terminal tools for inspecting system resources on Windows and Linux, built with Python, Textual and psutil.

| App | What it shows | Start from source |
|---|---|---|
| [RAM TaskMan](ramtaskman/README.md) | System and application memory, PSS, USS and swap | `cd ramtaskman` and run `uv run --locked ramtaskman` |
| [CPU taskman](cputaskman/README.md) | CPU and memory per process, with open files, handles and windows on supported platforms | `cd cputaskman` and run `uv run --locked cputaskman` |

Each directory includes its own source, dependencies, tests and packaging commands. The apps can be installed side by side.

- [RAM TaskMan packages](ramtaskman/packaging/PORTABLE.md)
- [CPU taskman packages](cputaskman/packaging/PORTABLE.md)

Both apps use the MIT license. Their folders include the original notices and third-party attributions.

> **File name** `README.md`<br>
> **Full path** `E:\taskman\README.md`<br>
> **Path relative to the repository root** `README.md`
