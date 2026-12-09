"""Build and verify native CPU taskman x64 packages from source."""

from __future__ import annotations

import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
import zipfile


ROOT = Path(__file__).resolve().parents[1]
APP = 'cputaskman'


def run(command, **kwargs):
    return subprocess.run([str(part) for part in command], check=True, timeout=600, **kwargs)


def development_signer() -> Path | None:
    if sys.platform != 'win32' or not os.environ.get('LOCALAPPDATA'):
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as settings:
            thumbprint, _ = winreg.QueryValueEx(settings, 'VIBEWARE_DEVELOPMENT_CERTIFICATE_THUMBPRINT')
    except FileNotFoundError:
        return None
    if not thumbprint:
        return None
    signer = Path(os.environ['LOCALAPPDATA']) / 'VibeWare/DevelopmentSigning/Sign-VibeWareDevelopmentFile.ps1'
    if not signer.is_file():
        raise RuntimeError('VibeWare development signing is registered but its helper is missing. Reimport the signing kit.')
    return signer


def sign(signer: Path | None, path: Path) -> None:
    if signer is None:
        return
    shell = shutil.which('pwsh.exe') or shutil.which('powershell.exe')
    if not shell:
        raise RuntimeError('PowerShell is required for VibeWare development signing')
    run([shell, '-NoProfile', '-NonInteractive', '-File', signer, '-Path', path])


def smoke(executable: Path, version: str) -> None:
    # Launch away from source. Keep live process names and paths out of build output.
    with tempfile.TemporaryDirectory(prefix='CPU taskman bundle check ') as folder:
        for option in ('--version', '--help', '--once', '--json', '--verify-bundle'):
            result = subprocess.run([str(executable), option], cwd=folder, capture_output=True,
                                    text=True, encoding='utf-8', errors='replace', timeout=60,
                                    env=os.environ | {'PYTHONIOENCODING': 'utf-8'})
            if result.returncode:
                raise RuntimeError(f'Bundle check failed: {option} (exit {result.returncode})')
            if option == '--version' and result.stdout.strip() != version:
                raise RuntimeError('Bundle version differs from pyproject.toml')
            if option == '--json':
                report = json.loads(result.stdout)
                if not isinstance(report, dict) or not isinstance(report.get('processes'), list):
                    raise RuntimeError('Bundle emitted an invalid process report')


def stage_notices(bundle: Path) -> None:
    for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
        shutil.copyfile(ROOT / name, bundle / name)
    shutil.copyfile(ROOT / 'packaging/PORTABLE.md', bundle / 'START_HERE.md')
    shutil.copyfile(ROOT / 'assets/cputaskman.png', bundle / 'cputaskman.png')

    notices = bundle / 'licenses'
    notices.mkdir()
    for distribution in metadata.distributions():
        for file in distribution.files or ():
            if file.is_absolute() or '..' in file.parts or file.suffix.lower() in ('.py', '.pyc'):
                continue
            if not any('license' in part.lower() or 'copying' in part.lower() or part.lower() == 'authors'
                       for part in file.parts):
                continue
            source = Path(distribution.locate_file(file))
            if source.is_file():
                destination = notices / distribution.metadata['Name'] / file
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
    for python_license in (Path(sys.base_prefix) / 'LICENSE.txt', Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'):
        if python_license.is_file():
            shutil.copyfile(python_license, notices / 'PYTHON_LICENSE.txt')
            return
    raise RuntimeError('Bundled Python license not found')


def package_zip(bundle: Path, executable: Path, archive: Path, version: str) -> None:
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as target:
        for path in sorted(bundle.rglob('*')):
            if path.is_file():
                info = zipfile.ZipInfo.from_file(path, Path(APP) / path.relative_to(bundle))
                info.external_attr = (0o100755 if path == executable else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                target.writestr(info, path.read_bytes())

    # Exercise the archive users extract, including executable permissions on Linux.
    with tempfile.TemporaryDirectory(prefix='CPU taskman extracted ') as folder:
        with zipfile.ZipFile(archive) as source:
            source.extractall(folder)
            if os.name != 'nt':
                for info in source.infolist():
                    Path(folder, info.filename).chmod(info.external_attr >> 16 & 0o777)
        smoke(Path(folder) / APP / executable.name, version)


def package_deb(bundle: Path, output: Path, version: str) -> None:
    with tempfile.TemporaryDirectory(prefix='CPU taskman deb stage ') as folder:
        stage = Path(folder) / 'package'
        shutil.copytree(bundle, stage / 'opt' / APP)
        binaries = stage / 'usr/bin'
        binaries.mkdir(parents=True)
        (binaries / APP).symlink_to(f'/opt/{APP}/{APP}')
        desktop = stage / 'usr/share/applications'
        desktop.mkdir(parents=True)
        shutil.copyfile(ROOT / 'packaging/cputaskman.desktop', desktop / 'cputaskman.desktop')
        icons = stage / 'usr/share/icons/hicolor/256x256/apps'
        icons.mkdir(parents=True)
        shutil.copyfile(ROOT / 'assets/cputaskman-256.png', icons / 'cputaskman.png')
        docs = stage / 'usr/share/doc' / APP
        docs.mkdir(parents=True)
        shutil.copyfile(ROOT / 'LICENSE', docs / 'copyright')

        control = stage / 'DEBIAN'
        control.mkdir()
        size = sum(path.stat().st_size for path in stage.rglob('*') if path.is_file() and not path.is_symlink())
        (control / 'control').write_text(
            f'Package: {APP}\nVersion: {version}\nSection: utils\nPriority: optional\n'
            f'Architecture: amd64\nInstalled-Size: {size // 1024}\n'
            'Maintainer: Umberto Giacobbi <umberto.giacobbi@gmail.com>\n'
            'Depends: libc6 (>= 2.35), libgcc-s1, zlib1g\n'
            'Homepage: https://github.com/umbertotechnopreneur/taskman\n'
            'Description: Terminal CPU monitor with per-process diagnostics\n'
            ' Inspect CPU, resident memory and resources reported by the operating system.\n',
            encoding='utf-8',
        )
        for path in stage.rglob('*'):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path == stage / 'opt' / APP / APP else 0o644)
        stage.chmod(0o755)
        run(['dpkg-deb', '--root-owner-group', '--build', stage, output])


def native_bundle(work: Path, system: str) -> tuple[Path, Path, Path | None]:
    env = os.environ | {'PYINSTALLER_CONFIG_DIR': str(work / 'cache')}
    css = ROOT / 'src/cputaskman/app.tcss'
    icon_args = ['--icon', ROOT / 'assets/cputaskman.ico'] if system == 'windows' else []
    run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onedir', '--noupx', *icon_args,
         '--name', APP, '--distpath', work / 'dist', '--workpath', work / 'work', '--specpath', work,
         '--paths', ROOT / 'src', '--add-data', f'{css}:{APP}', '--collect-all', 'textual',
         ROOT / 'tools/release_entry.py'], cwd=ROOT, env=env)

    bundle = work / 'dist' / APP
    executable = bundle / (f'{APP}.exe' if system == 'windows' else APP)
    signer = development_signer()
    sign(signer, executable)
    stage_notices(bundle)
    return bundle, executable, signer


def build() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msi', action='store_true', help='also build the Windows x64 per-user MSI with WiX 5')
    parser.add_argument('--deb', action='store_true', help='also build the Linux Debian amd64 package')
    args = parser.parse_args()
    if platform.machine().lower() not in ('amd64', 'x86_64') or sys.platform not in ('linux', 'win32'):
        parser.error('Release builds require native x64 Linux or Windows')
    if args.deb and sys.platform != 'linux':
        parser.error('--deb requires Linux')
    if args.msi and sys.platform != 'win32':
        parser.error('--msi requires Windows')

    version = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    system = 'windows' if sys.platform == 'win32' else 'linux'
    output = ROOT / 'dist/release'
    output.mkdir(parents=True, exist_ok=True)
    # Keep a failed build from replacing the previous packages or their checksums.
    with tempfile.TemporaryDirectory(prefix='.build-', dir=output) as folder:
        work = Path(folder)
        bundle, executable, signer = native_bundle(work, system)
        archive = work / f'{APP}-{version}-{system}-x64-portable.zip'
        package_zip(bundle, executable, archive, version)
        built = [archive]
        if args.msi:
            msi = work / f'{APP}-{version}-windows-x64.msi'
            ui_extension = 'WixToolset.UI.wixext/5.0.2'
            local_extension = ROOT / '.wix/extensions' / ui_extension / 'wixext5/WixToolset.UI.wixext.dll'
            if local_extension.is_file():
                ui_extension = local_extension
            run(['wix', 'build', '-ext', ui_extension, '-arch', 'x64', '-d', f'Version={version}', '-d', f'BundleDir={bundle}',
                 '-d', f'IconFile={ROOT / "assets/cputaskman.ico"}',
                 '-pdb', msi.with_suffix('.wixpdb'), '-o', msi, ROOT / 'packaging/windows.wxs'], cwd=ROOT)
            sign(signer, msi)
            built.append(msi)
        if args.deb:
            deb = work / f'{APP}_{version}_amd64.deb'
            package_deb(bundle, deb, version)
            built.append(deb)
        for path in built:
            checksum = path.with_suffix(path.suffix + '.sha256')
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            checksum.write_text(f'{digest}  {path.name}\n', encoding='ascii')
        for path in built:
            checksum = path.with_suffix(path.suffix + '.sha256')
            path.replace(output / path.name)
            checksum.replace(output / checksum.name)
            print((output / path.name).relative_to(ROOT))


if __name__ == '__main__':
    build()
