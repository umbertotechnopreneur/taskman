"""Build a TaskMan installer containing RAM TaskMan from source."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipfile

from package_debian import package_deb


ROOT = Path(__file__).resolve().parents[1]
VERSION = '0.1.7'


@contextmanager
def build_lock():
    """Serialize TaskMan builds while using the shared application output paths."""
    directory = ROOT / 'artifacts/tmp/locks'
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'suite.lock').open('a+b') as lock:
        try:
            if sys.platform == 'win32':
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError('Another TaskMan build is using this checkout') from error
        yield


def build() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    formats = parser.add_mutually_exclusive_group(required=True)
    formats.add_argument('--msi', action='store_true', help='build the Windows x64 per-user MSI')
    formats.add_argument('--deb', action='store_true', help='build the Debian amd64 package on Linux')
    parser.add_argument('--ram-python', default=sys.executable, help='Python with RAM TaskMan release dependencies')
    parser.add_argument('--wix', default='wix', help='path to the installed WiX 5 command')
    parser.add_argument('--wix-ui-extension', type=Path, help='path to an installed WiX UI extension DLL')
    parser.add_argument('--release-certificate', type=Path, help='public Certum .cer for release signing with SimplySign')
    parser.add_argument('--ram-archive', type=Path, help='reuse the signed RAM TaskMan portable ZIP from this release')
    args = parser.parse_args()
    if platform.machine().lower() not in ('amd64', 'x86_64'):
        parser.error('TaskMan installers require native x64 builds')
    if args.msi and sys.platform != 'win32':
        parser.error('--msi requires Windows')
    if args.deb and sys.platform != 'linux':
        parser.error('--deb requires Linux')
    if (args.release_certificate or args.ram_archive) and not args.msi:
        parser.error('Windows release signing options require --msi')
    if args.release_certificate and not args.release_certificate.is_file():
        parser.error('--release-certificate must point to the Certum public .cer file')
    if args.msi and not args.release_certificate:
        parser.error('--msi requires the official personal Certum public certificate via --release-certificate')
    if args.ram_archive and (not args.release_certificate or not args.ram_archive.is_file()):
        parser.error('--ram-archive requires an existing portable ZIP and --release-certificate')
    if args.msi and not shutil.which(args.wix):
        parser.error('WiX 5 is required. Supply its installed command with --wix.')
    if args.deb and not shutil.which('dpkg-deb'):
        parser.error('dpkg-deb is required to build the Debian package')
    # Preserve .venv/bin/python symlinks so the interpreter finds its pyvenv.cfg.
    python = os.path.abspath(shutil.which(args.ram_python) or args.ram_python)
    if not Path(python).is_file():
        parser.error(f'Python interpreter was not found: {python}')
    project = ROOT / 'ramtaskman'
    nuget = Path(os.environ.get('NUGET_PACKAGES') or Path.home() / '.nuget/packages')
    candidates = [
        nuget / 'wixtoolset.ui.wixext/5.0.2/wixext5/WixToolset.UI.wixext.dll',
        Path.home() / '.wix/extensions/WixToolset.UI.wixext/5.0.2/wixext5/WixToolset.UI.wixext.dll',
        project / '.wix/extensions/WixToolset.UI.wixext/5.0.2/wixext5/WixToolset.UI.wixext.dll',
    ]
    extension = args.wix_ui_extension or next((item for item in candidates if item.is_file()), candidates[0])
    if args.msi and not extension.is_file():
        parser.error('An installed WiX UI extension DLL is required. Supply --wix-ui-extension.')

    # Reuse the application builder's Certum signing integration.
    builder = project / 'tools/build_release.py'
    spec = importlib.util.spec_from_file_location('ram_release', builder)
    ram_builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ram_builder)

    version = tomllib.loads((project / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version']
    if version != VERSION:
        parser.error('The TaskMan version must match RAM TaskMan.')
    system = 'windows' if args.msi else 'linux'
    local_root = os.environ.get('TASKMAN_LOCAL_ARTIFACTS')
    output = Path(local_root) / 'release' if local_root else ROOT / 'dist/release'
    output.mkdir(parents=True, exist_ok=True)
    with build_lock(), tempfile.TemporaryDirectory(prefix='.suite-', dir=output) as folder:
        work = Path(folder)
        temporary = work / 'temp'
        temporary.mkdir()
        env = os.environ | {
            'TEMP': str(temporary), 'TMP': str(temporary), 'TMPDIR': str(temporary),
            'PYTHONDONTWRITEBYTECODE': '1',
        }
        archive_name = f'ramtaskman-{version}-{system}-x64-portable.zip'
        if args.ram_archive:
            archive = args.ram_archive.resolve()
            if archive.name != archive_name:
                parser.error(f'Expected the current RAM TaskMan portable ZIP: {archive_name}')
        else:
            options = ['--release-certificate', str(args.release_certificate.resolve())] if args.release_certificate else []
            subprocess.run([python, str(builder), *options], cwd=project, env=env, check=True, timeout=1200)
            archive = (output if local_root else project / 'dist/release') / archive_name
        with zipfile.ZipFile(archive) as source:
            source.extractall(work / 'bundles')
            if args.deb:
                for entry in source.infolist():
                    (work / 'bundles' / entry.filename).chmod(entry.external_attr >> 16 & 0o777)
        bundle = work / 'bundles/ramtaskman'

        if args.msi:
            if args.release_certificate:
                ram_builder.sign_release_file(bundle / 'ramtaskman.exe', args.release_certificate, verify_only=True)
            installer = work / f'taskman-{VERSION}-windows-x64.msi'
            banner = ram_builder.build_msi_banner(work)
            subprocess.run([
                args.wix, 'build', '-ext', str(extension), '-arch', 'x64',
                '-d', f'Version={VERSION}', '-d', f'RamBundleDir={bundle}',
                '-d', f'IconFile={project / "assets/ramtaskman.ico"}',
                '-d', f'SetupBanner={banner}',
                '-pdb', str(work / 'taskman.wixpdb'), '-o', str(installer),
                str(ROOT / 'packaging/windows.wxs'),
                str(ROOT / 'packaging/TaskmanInstallerUI.wxs'),
            ], cwd=ROOT, env=env, check=True, timeout=600)
            ram_builder.sign_release_file(installer, args.release_certificate)
        else:
            installer = work / f'taskman_{VERSION}_amd64.deb'
            package_deb(project, bundle, installer, VERSION)

        with installer.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        checksum = installer.with_suffix(installer.suffix + '.sha256')
        checksum.write_text(f'{digest}  {installer.name}\n', encoding='ascii', newline='\n')
        installer.replace(output / installer.name)
        checksum.replace(output / checksum.name)
        print(output / installer.name)


if __name__ == '__main__':
    build()
