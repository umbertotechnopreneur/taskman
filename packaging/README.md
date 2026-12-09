> **File name** `README.md`<br>
> **Full path** `E:\taskman\packaging\README.md`<br>
> **Path relative to the repository root** `packaging/README.md`

# TaskMan combined installers

The TaskMan suite installs CPU TaskMan and RAM TaskMan together. Both apps keep
their own terminal commands, application files, licenses and third-party notices.
Suite version 0.1.1 includes CPU TaskMan 0.1.0 and RAM TaskMan 0.1.1.

| Platform | Installer | Installed commands |
| --- | --- | --- |
| Windows x64 | `dist/release/taskman-0.1.1-windows-x64.msi` | `cputaskman`, `ramtaskman` |
| Debian 12+ or Ubuntu 22.04+ amd64 | `dist/release/taskman_0.1.1_amd64.deb` | `cputaskman`, `ramtaskman`, `rtm` |

Each installer includes Python and the app dependencies. End users can run the
apps immediately after installation. A file with the same name and an added
`.sha256` extension contains the installer checksum.

## Windows installation

Double-click the MSI to install both apps for the current user. Its progress
window shows the suite name, version and installation scope. For silent
installation, run the following command from a regular PowerShell session.

```powershell
msiexec /i .\taskman-0.1.1-windows-x64.msi /qn /norestart
```

The suite installs under `%LOCALAPPDATA%\Programs\TaskMan`, with separate
`cputaskman` and `ramtaskman` folders. It adds both commands to the user `PATH`
and creates CPU TaskMan and RAM TaskMan shortcuts in the TaskMan Start menu
folder. Open a new terminal after installation to use the commands. Remove the
suite through Windows Installed apps.

Local Windows packages use the registered VibeWare development certificate for
`CN=Umberto Giacobbi` to sign both executables and the MSI.

## Debian installation

Install the package on Debian 12+ or Ubuntu 22.04+ amd64 with the following
command.

```bash
sudo apt install ./taskman_0.1.1_amd64.deb
cputaskman
ramtaskman
```

The apps live under `/opt/taskman/cputaskman` and `/opt/taskman/ramtaskman`.
Their commands and the `rtm` alias are available through `/usr/bin`. Both apps
also have terminal application entries in the desktop launcher.

The suite declares `Conflicts` and `Replaces` for the separate `cputaskman` and
`ramtaskman` packages, along with versioned `Provides` entries. Apt replaces
those packages when installing the suite. Review apt's proposed changes before
confirming installation. Remove the suite with `sudo apt remove taskman`.

The Linux bundles require glibc 2.35 or newer. This suite's Linux build has not
yet been run and must be built and verified on the owner's separate Linux
machine.

## Terminal appearance

CPU TaskMan uses the same [application artwork](../cputaskman/assets/cputaskman.png)
for its Windows executable, MSI, Start menu shortcut, Debian desktop entry and
website. Windows ICO and Debian PNG assets are derived from that master image.

Colors and fonts follow the terminal configuration. Select an installed Nerd
Font in the terminal profile to use its glyphs. The suite uses the fonts already
available on the machine.

## Build from source

Run the build commands from the repository root. The builder compiles both apps
from their current source, verifies the resulting native bundles, and then
creates the combined installer. Keep release dependencies in each app's own
virtual environment and keep generated caches inside this repository.

Before installing or reinstalling any build tool or dependency, obtain the
owner's explicit authorization for the proposed installation on that machine.

### Windows x64

Use existing Python 3.11+ environments containing each app and its locked release
dependencies, WiX 5 with its UI extension, and the registered VibeWare development
signing kit. The following command uses the repository's existing tool locations.

```powershell
.\cputaskman\.venv\Scripts\python.exe -B tools/build_release.py --msi `
  --cpu-python cputaskman\.venv\Scripts\python.exe `
  --ram-python ramtaskman\.venv\Scripts\python.exe `
  --wix .uv-cache\wix5\wix.exe
```

The default WiX UI extension path is
`cputaskman/.wix/extensions/WixToolset.UI.wixext/5.0.2/wixext5/WixToolset.UI.wixext.dll`.
Use `--wix-ui-extension` with an existing extension DLL path when it is installed
elsewhere.

### Linux amd64 on a separate machine

Build the Debian package directly on the owner's Linux machine with Python
3.11+, uv and `dpkg-deb`. Prepare the two app environments from their own source
directories. After the owner authorizes the dependency installation, the
following commands create or update those environments using the lockfiles.

```bash
UV_CACHE_DIR="$PWD/.uv-cache" uv sync --project cputaskman --locked --group release
UV_CACHE_DIR="$PWD/.uv-cache" uv sync --project ramtaskman --locked --group release
```

With both environments ready, build the installer from the repository root.

```bash
cputaskman/.venv/bin/python -B tools/build_release.py --deb \
  --cpu-python cputaskman/.venv/bin/python \
  --ram-python ramtaskman/.venv/bin/python
```

The build writes the installer and checksum to `dist/release/`. Linux builds
produce the Debian package. Windows builds produce the MSI.

> **File name** `README.md`<br>
> **Full path** `E:\taskman\packaging\README.md`<br>
> **Path relative to the repository root** `packaging/README.md`
