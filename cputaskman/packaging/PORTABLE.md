> **File name** `PORTABLE.md`<br>
> **Full path** `E:\taskman\cputaskman\packaging\PORTABLE.md`<br>
> **Relative to the TaskMan repository root** `cputaskman/packaging/PORTABLE.md`

# CPU taskman packages

CPU taskman is a terminal process monitor. The x64 ZIP, Windows MSI, and Debian
package bundle Python, Textual, and psutil. They can be built directly from the
CPU taskman source directory on the target operating system.

## Windows x64

From `cputaskman`, use Python 3.11 or later, uv, and WiX 5 on `PATH`:

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
uv run --locked --group release python tools/build_release.py --msi
```

Omit `--msi` to build the ZIP alone. The packaging command uses the registered
VibeWare development signer for the executable and MSI when the kit is configured.
The MSI installs for the current user in `%LOCALAPPDATA%\CPU taskman` with a Start
menu shortcut and a user `PATH` entry. Launch `cputaskman` in a fresh terminal.
Double-click the MSI to start installation. A progress window shows the installation status and confirms success.
For unattended installation, pass `/qn /norestart` to `msiexec /i <path-to-msi>`.

For the portable ZIP, extract the whole archive and run `.\cputaskman.exe` in
the extracted `cputaskman` directory. Keep the `_internal` directory beside the
executable.

## Linux x64

From `cputaskman`, use Python 3.11 or later, uv, and `dpkg-deb` to build both the
ZIP and the Debian package. Build on Ubuntu 22.04 x64 for a glibc 2.35 baseline.

```bash
UV_CACHE_DIR="$PWD/.uv-cache" uv run --locked --group release python tools/build_release.py --deb
```

Omit `--deb` to build the ZIP alone. Unzip it, keep `_internal` beside the
executable, and run `./cputaskman`. Run `chmod +x cputaskman` if the extraction
tool omits the executable permission. The Debian package installs under
`/opt/cputaskman` with the `cputaskman` command on `PATH`.

## Output and verification

Packages and SHA-256 files are written to `dist/release`. The build launches
the program from the extracted ZIP, checks `--version`, `--help`, `--once`,
and `--json` without printing live process reports, and opens the terminal
interface with one synthetic process. macOS has no CPU taskman package or
validation.

> **File name** `PORTABLE.md`<br>
> **Full path** `E:\taskman\cputaskman\packaging\PORTABLE.md`<br>
> **Relative to the TaskMan repository root** `cputaskman/packaging/PORTABLE.md`
