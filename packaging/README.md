# TaskMan installers

The TaskMan-named installers package RAM TaskMan and keep the existing TaskMan
package identities and RAM installation paths. For an existing installation,
use its package family when upgrading. The [standalone RAM TaskMan
packages](../ramtaskman/packaging/PORTABLE.md) remain available.
[CPU TaskMan](../cputaskman/README.md) is archived in the repository.

| Platform | Installer | Installed commands |
| --- | --- | --- |
| Windows x64 | `dist/release/taskman-0.1.5-windows-x64.msi` | `ramtaskman` |
| Debian 12+ or Ubuntu 22.04+ amd64 | `dist/release/taskman_0.1.5_amd64.deb` | `ramtaskman`, `rtm` |

Each installer includes Python and the app dependencies. A file with the same
name and an added `.sha256` extension contains the installer checksum.

## Windows installation

Double-click the MSI to install RAM TaskMan for the current user. Its progress
window shows the package name, version and installation scope. For silent
installation, run the following command from a regular PowerShell session.

```powershell
msiexec /i .\taskman-0.1.5-windows-x64.msi /qn /norestart
```

The package installs under `%LOCALAPPDATA%\Programs\TaskMan\ramtaskman`, adds
`ramtaskman` to the user `PATH` and creates a RAM TaskMan shortcut in the TaskMan
Start menu folder. Open a new terminal after installation to use the command.
Remove TaskMan through Windows Installed apps.

Local Windows packages sign the executable and MSI with Umberto Giacobbi's official
personal Certum certificate. A missing certificate or signing key stops packaging.

## Debian installation

Install the package on Debian 12+ or Ubuntu 22.04+ amd64 with the following
command.

```bash
sudo apt install ./taskman_0.1.5_amd64.deb
ramtaskman
```

The app lives under `/opt/taskman/ramtaskman`. The `ramtaskman` command and
`rtm` alias are available through `/usr/bin`. RAM TaskMan also has a terminal
application entry in the desktop launcher.

The package declares `Conflicts`, `Replaces` and versioned `Provides` for the
standalone `ramtaskman` package. Apt replaces that package when installing
TaskMan. Review apt's proposed changes before confirming installation. Remove
TaskMan with `sudo apt remove taskman`.

The Linux bundles require glibc 2.35 or newer. GitHub Actions builds and verifies
the Debian installer on its Linux runner.

## Build from source

Run the build commands from the repository root. The builder compiles RAM
TaskMan from source and verifies the native bundle before creating the
installer. Keep release dependencies in the RAM TaskMan virtual environment
and generated caches inside this repository.

Before installing or reinstalling any build tool or dependency, obtain the
owner's explicit authorization for the proposed installation on that machine.

### Windows x64

Use an existing Python 3.11+ environment containing RAM TaskMan and its locked
release dependencies, WiX 5 with its UI extension, the official personal Certum
public `.cer`, and SimplySign Desktop. The following command uses the repository's tool
locations.

```powershell
.\ramtaskman\.venv\Scripts\python.exe -B tools/build_release.py --msi `
  --ram-python ramtaskman\.venv\Scripts\python.exe `
  --wix .uv-cache\wix5\wix.exe --release-certificate $certumPublicCer
```

The default WiX UI extension path is
`ramtaskman/.wix/extensions/WixToolset.UI.wixext/5.0.2/wixext5/WixToolset.UI.wixext.dll`.
Use `--wix-ui-extension` with an existing extension DLL path when it is installed
elsewhere.

### Sign and release Windows packages from a GitHub build

The [manual release workflow](../.github/workflows/release.yml) builds an
unsigned Windows payload for the selected commit and uploads it as
`ramtaskman-windows-x64-candidate`. That artifact is an intermediate build
output. The Windows packages on a GitHub release require a verified Certum
signature and timestamp.

Use an approved version tag that matches the source, run the workflow on that
tag, and download the candidate artifact from that run. Check that the run's
commit matches the checked-out tag before packaging. On the signing PC, connect
SimplySign Desktop in the Windows account running the packagers and have the
public DER `.cer` from Certum available. SignTool selects the same certificate
in that account by its thumbprint. Set the GitHub repository variable
`WINDOWS_RELEASE_CERTIFICATE_THUMBPRINT` to that public thumbprint, with 40
hexadecimal characters. When the certificate is renewed, update the thumbprint
for the next release.

Run preparation on the existing tag with `gh workflow run release.yml --ref $tag`.
Download the candidate with
`gh run download $runId --name ramtaskman-windows-x64-candidate --dir build/windows-candidate`.

With WiX 5 and the Windows SDK SignTool available, use the downloaded
directory containing `ramtaskman.exe` and `_internal`:

```powershell
$payload = (Resolve-Path 'build/windows-candidate').Path
$certificate = (Resolve-Path $certumPublicCer).Path
Push-Location ramtaskman
try {
    .\.venv\Scripts\python.exe -B tools/build_release.py --msi `
        --windows-payload $payload --release-certificate $certificate
    if ($LASTEXITCODE -ne 0) { throw 'RAM TaskMan packaging failed.' }
} finally {
    Pop-Location
}
$version = '0.1.5'
$zip = "ramtaskman/dist/release/ramtaskman-$version-windows-x64-portable.zip"
.\ramtaskman\.venv\Scripts\python.exe -B tools/build_release.py --msi `
    --ram-archive $zip --release-certificate $certificate
if ($LASTEXITCODE -ne 0) { throw 'TaskMan packaging failed.' }
```

Pass `--wix-ui-extension` to either packager to use an existing extension DLL
from a different checkout or installation.

The second builder uses the signed executable from the portable ZIP, so the
standalone MSI, TaskMan MSI and portable ZIP all ship the same signed binary.
Create a GitHub release **draft** for that tag and attach the portable Windows
ZIP and both MSIs. On the tagged ref, run the manual release workflow again
with `publish_signed_release=true`. It verifies the draft's Windows signatures,
checks the packages, adds the Linux assets and final checksums, and publishes
the verified draft. The CLI command is
`gh workflow run release.yml --ref $tag -f publish_signed_release=true`.
The private signing key stays in SimplySign.

### Linux amd64 on a separate machine

Build the Debian package directly on the owner's Linux machine with Python
3.11+, uv and `dpkg-deb`. After the owner authorizes the dependency installation,
this command prepares the RAM TaskMan environment using its lockfile.

```bash
UV_CACHE_DIR="$PWD/.uv-cache" uv sync --project ramtaskman --locked --group release
```

With the environment ready, build the installer from the repository root.

```bash
ramtaskman/.venv/bin/python -B tools/build_release.py --deb \
  --ram-python ramtaskman/.venv/bin/python
```

The build writes the installer and checksum to `dist/release/`. Linux builds
produce the Debian package. Windows builds produce the MSI.
