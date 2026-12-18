"""Package the freshly built RAM TaskMan bundle under the TaskMan Debian name."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile


def package_deb(project: Path, bundle: Path, output: Path, version: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".taskman-deb-", dir=output.parent) as folder:
        stage = Path(folder) / "package"
        binaries = stage / "usr/bin"
        binaries.mkdir(parents=True)
        desktops = stage / "usr/share/applications"
        desktops.mkdir(parents=True)
        destination = stage / "opt/taskman/ramtaskman"
        shutil.copytree(bundle, destination, symlinks=True)
        executable = destination / "ramtaskman"
        (binaries / "ramtaskman").symlink_to("/opt/taskman/ramtaskman/ramtaskman")
        (binaries / "rtm").symlink_to("/opt/taskman/ramtaskman/ramtaskman")
        shutil.copyfile(project / "packaging/ramtaskman.desktop", desktops / "ramtaskman.desktop")
        documentation = stage / "usr/share/doc/taskman/ramtaskman"
        documentation.mkdir(parents=True)
        shutil.copyfile(project / "LICENSE", documentation / "copyright")
        icons = stage / "usr/share/icons/hicolor/256x256/apps"
        icons.mkdir(parents=True)
        shutil.copyfile(project / "assets/ramtaskman-256.png", icons / "ramtaskman.png")

        installed_size = sum(
            path.stat().st_size
            for path in stage.rglob("*")
            if not path.is_symlink() and path.is_file()
        )
        control = stage / "DEBIAN"
        control.mkdir()
        (control / "control").write_text(
            f"Package: taskman\nVersion: {version}\nSection: utils\nPriority: optional\n"
            f"Architecture: amd64\nInstalled-Size: {(installed_size + 1023) // 1024}\n"
            "Maintainer: Umberto Giacobbi <umberto.giacobbi@gmail.com>\n"
            "Depends: libc6 (>= 2.35), libgcc-s1, zlib1g\n"
            "Conflicts: ramtaskman\n"
            "Replaces: ramtaskman\n"
            f"Provides: ramtaskman (= {version})\n"
            "Homepage: https://umbertogiacobbi.biz\n"
            "Description: Terminal RAM monitor\n"
            " RAM TaskMan shows system memory usage and per-application memory accounting.\n",
            encoding="utf-8",
        )
        for path in stage.rglob("*"):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path == executable else 0o644)
        stage.chmod(0o755)
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", str(stage), str(output)],
            check=True,
            timeout=600,
        )
