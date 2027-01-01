"""Build and verify native x64 bundles, ZIPs, an MSI and a Debian package. No publication."""
from __future__ import annotations

import argparse
from collections.abc import Callable
from contextlib import nullcontext
from functools import partial
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
from urllib.parse import urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(command, **kwargs):
    return subprocess.run([str(x) for x in command], check=True, timeout=600, **kwargs)


def run_powershell(script: Path, *args: str | Path) -> None:
    shell = shutil.which('pwsh.exe') or shutil.which('powershell.exe')
    if not shell:
        raise RuntimeError('PowerShell is required for Windows signing')
    run([shell, '-NoProfile', '-NonInteractive', '-File', script, *args])


def sign_release_file(path: Path, certificate: Path, *, verify_only: bool = False) -> None:
    args = ['-VerifyOnly'] if verify_only else []
    run_powershell(ROOT / 'tools/sign_windows_file.ps1', '-Path', path, '-CertificatePath', certificate, *args)


def smoke(executable, version):
    # A separate directory with spaces proves the bundle is independent of cwd/source.
    with tempfile.TemporaryDirectory(prefix='ramtaskman bundle check ') as folder:
        for args in (['--version'], ['--language', 'en', '--help'], ['--once', '--max-measurements', '2'],
                     ['--json', '--max-measurements', '2', '--ram-price', '320'], ['--verify-bundle']):
            result = subprocess.run([str(executable), *args], cwd=folder, capture_output=True,
                                    text=True, encoding='utf-8', errors='replace', timeout=180)
            if result.returncode:
                # Do not echo the live process report into public CI logs.
                if args == ['--verify-bundle']:
                    print(result.stderr, file=sys.stderr)
                raise RuntimeError(f'Bundle check failed: {args} (exit {result.returncode})')
            if args == ['--version']:
                assert result.stdout.strip() == version
            if '--json' in args:
                report = json.loads(result.stdout)
                assert report['measurement_attempted'] <= 2 and 'ram_valuation' in report


def stage_bundle_docs(bundle: Path) -> None:
    bundled_docs = ('README.md', 'THIRD_PARTY_NOTICES.md')
    bundled_files = (
        'LICENSE',
        'docs/images/dashboard-windows.png', 'docs/images/help-windows.png',
    )
    for name in bundled_files:
        destination = bundle / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    shutil.copyfile(ROOT / 'packaging/PORTABLE.md', bundle / 'START_HERE.md')

    # Keep local content usable offline and link to the matching GitHub docs on releases.
    ref = os.environ.get('GITHUB_REF_NAME') if os.environ.get('GITHUB_REF_TYPE') == 'tag' else None
    repository_files = f'https://github.com/umbertotechnopreneur/taskman/blob/{ref or "main"}/ramtaskman/'
    local_aliases = {
        'packaging/PORTABLE.md': 'START_HERE.md',
        'docs/images/VIBEWARE_LICENSE.txt': 'licenses/VIBEWARE_LICENSE.txt',
    }

    def bundle_link(match: re.Match[str]) -> str:
        target = match[0]
        url = urlsplit(target)
        if url.scheme or url.netloc or not url.path:
            return target
        if url.path in local_aliases:
            return local_aliases[url.path] + target[len(url.path):]
        if url.path in bundled_files or url.path in bundled_docs:
            return target
        return repository_files + target

    for name in bundled_docs:
        markdown = (ROOT / name).read_text(encoding='utf-8')
        markdown = re.sub(r'(?<=\]\()[^\s)]+(?=\))', bundle_link, markdown)
        (bundle / name).write_text(markdown, encoding='utf-8')


def collect_licenses(bundle):
    destination = bundle / 'licenses'
    destination.mkdir()
    for dist in metadata.distributions():
        # Preserve the supplied notices of every package in the build environment.
        name = dist.metadata['Name']
        for file in dist.files or []:
            if any('license' in p.lower() or 'copying' in p.lower() or p.lower() == 'authors'
                   for p in file.parts) and file.suffix.lower() not in ('.py', '.pyc'):
                source = Path(dist.locate_file(file))
                if source.is_file():
                    target = destination / name / Path(*file.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
    python_license = next((p for p in (Path(sys.base_prefix) / 'LICENSE.txt',
                                      Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt') if p.is_file()), None)
    if python_license is None:
        raise RuntimeError('Bundled Python license not found')
    shutil.copyfile(python_license, destination / 'PYTHON_LICENSE.txt')
    shutil.copyfile(ROOT / 'docs/images/VIBEWARE_LICENSE.txt', destination / 'VIBEWARE_LICENSE.txt')


def write_sentry_build_config(directory: Path) -> None:
    """Generate a temporary PyInstaller module without printing the destination."""
    import importlib.util
    reporter_path = ROOT / 'src' / 'ramtaskman' / 'error_reporting.py'
    spec = importlib.util.spec_from_file_location('_taskman_reporter_for_build', reporter_path)
    if spec is None or spec.loader is None:
        raise RuntimeError('Cannot load the TaskMan Sentry build configuration')
    reporter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reporter)
    disabled = os.environ.get('VIBEWARE_ERROR_REPORTING', '').lower() == 'off'
    dsn = '' if disabled else os.environ.get('TASKMAN_SENTRY_DSN', '')
    if not disabled and not dsn.strip():
        try:
            dsn = reporter._windows_credential()
        except (OSError, ValueError):
            dsn = ''
    if not disabled and not dsn:
        raise RuntimeError('Sentry build configuration is missing: configure the local TaskMan credential or TASKMAN_SENTRY_DSN; use VIBEWARE_ERROR_REPORTING=off only for an intentionally disabled build')
    if not disabled and not reporter.DSN.fullmatch(dsn):
        raise RuntimeError('Invalid TaskMan Sentry build configuration')
    (directory / '_taskman_sentry_config.py').write_text('DEFAULT_DSN = ' + repr(dsn) + '\n', encoding='utf-8')


def build_payload(work: Path, system: str) -> Path:
    env = os.environ | {'PYINSTALLER_CONFIG_DIR': str(work / 'cache')}
    icon_args = ['--icon', ROOT / 'assets/ramtaskman.ico'] if system == 'windows' else []
    with tempfile.TemporaryDirectory(prefix='.sentry-', dir=work) as folder:
        config = Path(folder)
        write_sentry_build_config(config)
        run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onedir', '--noupx', *icon_args,
             '--name', 'ramtaskman', '--distpath', work / 'dist', '--workpath', work / 'work',
             '--specpath', work, '--paths', config, '--hidden-import', '_taskman_sentry_config',
             '--collect-all', 'ramtaskman', '--collect-all', 'textual',
             '--recursive-copy-metadata', 'ramtaskman', ROOT / 'tools/release_entry.py'], cwd=ROOT, env=env)
    bundle = work / 'dist/ramtaskman'
    stage_bundle_docs(bundle)
    collect_licenses(bundle)
    shutil.copyfile(ROOT / 'assets/ramtaskman.png', bundle / 'ramtaskman.png')
    return bundle


def build_msi_banner(work: Path) -> Path:
    banner = (work / 'TaskmanSetup.bmp').resolve()
    script = ROOT.parent / 'packaging/New-VibeWareMsiBanner.ps1'
    run(['pwsh', '-NoProfile', '-NonInteractive', '-File', script,
         '-IconPath', ROOT / 'assets/ramtaskman.ico', '-OutputPath', banner,
         '-ProductName', 'RAM TaskMan'], cwd=ROOT)
    return banner


def build_packages(bundle: Path, work: Path, output: Path, version: str, system: str,
                   args: argparse.Namespace, sign_file: Callable[[Path], None] | None) -> None:
    executable = bundle / ('ramtaskman.exe' if system == 'windows' else 'ramtaskman')
    if sign_file is not None:
        sign_file(executable)
    archive = output / f'ramtaskman-{version}-{system}-x64-portable.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as target:
        for path in sorted(bundle.rglob('*')):
            if path.is_file():
                info = zipfile.ZipInfo.from_file(path, Path('ramtaskman') / path.relative_to(bundle))
                info.external_attr = (0o100755 if path == executable else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                target.writestr(info, path.read_bytes())
    if args.verify:
        # Verify the extracted archive only when the owner requests this check.
        with tempfile.TemporaryDirectory(prefix='ramtaskman extracted ') as directory:
            with zipfile.ZipFile(archive) as source:
                source.extractall(directory)
                if os.name != 'nt':
                    for info in source.infolist():
                        Path(directory, info.filename).chmod(info.external_attr >> 16 & 0o777)
            smoke(Path(directory) / 'ramtaskman' / executable.name, version)
    built = [archive]
    if args.msi:
        assert sign_file is not None
        msi = output / f'ramtaskman-{version}-windows-x64.msi'
        ui_extension = args.wix_ui_extension
        if ui_extension is None:
            ui_extension = 'WixToolset.UI.wixext/5.0.2'
        banner = build_msi_banner(work)
        run(['wix', 'build', '-ext', ui_extension, '-arch', 'x64', '-d', f'Version={version}',
             '-d', f'BundleDir={bundle.resolve()}',
             '-d', f'IconFile={(ROOT / "assets/ramtaskman.ico").resolve()}',
             '-d', f'SetupBanner={banner}',
             '-pdb', work / msi.with_suffix('.wixpdb').name, '-o', msi,
             ROOT / 'packaging/windows.wxs',
             ROOT.parent / 'packaging/TaskmanInstallerUI.wxs'], cwd=ROOT)
        sign_file(msi)
        built.append(msi)
    if args.deb:
        debian_temp = tempfile.TemporaryDirectory(prefix='ramtaskman deb stage ')
        stage = Path(debian_temp.name) / 'package'
        shutil.copytree(bundle, stage / 'opt/ramtaskman')
        binaries = stage / 'usr/bin'
        binaries.mkdir(parents=True)
        (binaries / 'ramtaskman').symlink_to('/opt/ramtaskman/ramtaskman')
        (binaries / 'rtm').symlink_to('/opt/ramtaskman/ramtaskman')
        icons = stage / 'usr/share/icons/hicolor/256x256/apps'
        icons.mkdir(parents=True)
        shutil.copyfile(ROOT / 'assets/ramtaskman-256.png', icons / 'ramtaskman.png')
        desktop = stage / 'usr/share/applications'
        desktop.mkdir(parents=True)
        shutil.copyfile(ROOT / 'packaging/ramtaskman.desktop', desktop / 'ramtaskman.desktop')
        control = stage / 'DEBIAN'
        control.mkdir()
        installed_size = sum(p.stat().st_size for p in stage.rglob('*') if p.is_file() and not p.is_symlink()) // 1024
        (control / 'control').write_text(
            f'Package: ramtaskman\nVersion: {version}\nSection: utils\nPriority: optional\n'
            f'Architecture: amd64\nInstalled-Size: {installed_size}\n'
            'Maintainer: Umberto Giacobbi <umberto.giacobbi@gmail.com>\n'
            'Depends: libc6 (>= 2.35), libgcc-s1, zlib1g\n'
            'Homepage: https://github.com/umbertotechnopreneur/taskman\n'
            'Description: Terminal RAM monitor with process and application accounting\n'
            ' Self-contained Python/Textual monitor for RSS, PSS, USS and swap.\n', encoding='utf-8')
        docs = stage / 'usr/share/doc/ramtaskman'
        docs.mkdir(parents=True)
        shutil.copyfile(ROOT / 'LICENSE', docs / 'copyright')
        # Portable filesystems can report mode 777 for every file. Normalize in
        # the temporary staging filesystem before asking dpkg-deb to package it.
        for path in stage.rglob('*'):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path == stage / 'opt/ramtaskman/ramtaskman' else 0o644)
        stage.chmod(0o755)
        deb = output / f'ramtaskman_{version}_amd64.deb'
        run(['dpkg-deb', '--root-owner-group', '--build', stage, deb])
        built.append(deb)
        debian_temp.cleanup()
    for path in built:
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        path.with_name(path.name + '.sha256').write_text(f'{digest}  {path.name}\n', encoding='ascii')
    verification = ' and verified' if args.verify else ''
    print(f'Native {system} release built{verification}: {output.relative_to(ROOT)}')


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--msi', action='store_true', help='also build a Windows MSI with WiX 5')
    parser.add_argument('--wix-ui-extension', type=Path, help='path to an already installed WiX UI extension DLL')
    parser.add_argument('--deb', action='store_true', help='also build Debian amd64 package on Linux')
    parser.add_argument('--verify', action='store_true', help='run extracted-bundle smoke checks when explicitly authorized')
    payload = parser.add_mutually_exclusive_group()
    payload.add_argument('--stage-windows', type=Path, help='only stage an unsigned Windows payload for CI')
    payload.add_argument('--windows-payload', type=Path, help='package a staged CI payload without rebuilding')
    parser.add_argument('--release-certificate', type=Path, help='public Certum .cer for release signing with SimplySign')
    args = parser.parse_args()
    if platform.machine().lower() not in ('amd64', 'x86_64') or sys.platform not in ('linux', 'win32'):
        raise RuntimeError('Release builds currently require native x64 Linux or Windows')
    if args.deb and sys.platform != 'linux':
        parser.error('--deb requires Linux')
    if sys.platform != 'win32' and (args.msi or args.stage_windows or args.windows_payload or args.release_certificate):
        parser.error('Windows packaging and signing options require Windows')
    if args.wix_ui_extension is not None:
        if not args.msi or not args.wix_ui_extension.is_file():
            parser.error('--wix-ui-extension requires --msi and an existing DLL')
        args.wix_ui_extension = args.wix_ui_extension.resolve()
    if args.stage_windows and (args.msi or args.release_certificate or args.stage_windows.exists()):
        parser.error('--stage-windows requires a new directory and produces only an unsigned payload')
    if args.stage_windows and os.environ.get('GITHUB_ACTIONS') != 'true':
        parser.error('--stage-windows is an unsigned CI intermediate and cannot be used for local builds')
    if args.windows_payload and not args.release_certificate:
        parser.error('--windows-payload requires --release-certificate')
    if args.release_certificate and not args.release_certificate.is_file():
        parser.error('--release-certificate must point to the Certum public .cer file')
    if args.windows_payload and not (args.windows_payload / 'ramtaskman.exe').is_file():
        parser.error('--windows-payload must contain ramtaskman.exe')

    if sys.platform == 'win32' and not args.stage_windows and not args.release_certificate:
        parser.error('Supply --release-certificate with the official personal Certum public certificate')
    sign_file = None
    if args.release_certificate:
        sign_file = partial(sign_release_file, certificate=args.release_certificate)
    version = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']['version']
    system = 'windows' if sys.platform == 'win32' else 'linux'
    local_root = os.environ.get('TASKMAN_LOCAL_ARTIFACTS')
    work = (Path(local_root) / 'build' if local_root else ROOT / 'build/release') / system
    work.mkdir(parents=True, exist_ok=True)
    with (tempfile.TemporaryDirectory(prefix='.signed-', dir=work) if args.windows_payload else nullcontext()) as stage:
        bundle = (shutil.copytree(args.windows_payload, Path(stage) / 'ramtaskman')
                  if args.windows_payload else build_payload(work, system))
        if args.stage_windows:
            shutil.copytree(bundle, args.stage_windows)
            print(f'Unsigned Windows payload staged: {args.stage_windows}')
            return
        output = Path(local_root) / 'release' if local_root else ROOT / 'dist/release'
        output.mkdir(parents=True, exist_ok=True)
        build_packages(bundle, work, output, version, system, args, sign_file)


if __name__ == '__main__':
    build()
