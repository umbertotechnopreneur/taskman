"""Package the freshly built CPU and RAM TaskMan bundles for Debian."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile


def package_deb(
    root: Path,
    bundles: dict[str, Path],
    output: Path,
    version: str,
    app_versions: dict[str, str],
) -> None:
    """Build one amd64 package containing both independent application bundles."""
    applications = ("cputaskman", "ramtaskman")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".taskman-deb-", dir=output.parent) as folder:
        stage = Path(folder) / "package"
        binaries = stage / "usr/bin"
        binaries.mkdir(parents=True)
        desktops = stage / "usr/share/applications"
        desktops.mkdir(parents=True)
        executables = set()

        for application in applications:
            destination = stage / "opt/taskman" / application
            shutil.copytree(bundles[application], destination, symlinks=True)
            executables.add(destination / application)
            (binaries / application).symlink_to(f"/opt/taskman/{application}/{application}")
            shutil.copyfile(
                root / application / "packaging" / f"{application}.desktop",
                desktops / f"{application}.desktop",
            )
            documentation = stage / "usr/share/doc/taskman" / application
            documentation.mkdir(parents=True)
            shutil.copyfile(root / application / "LICENSE", documentation / "copyright")

        (binaries / "rtm").symlink_to("/opt/taskman/ramtaskman/ramtaskman")
        icons = stage / "usr/share/icons/hicolor/256x256/apps"
        icons.mkdir(parents=True)
        shutil.copyfile(root / "cputaskman/assets/cputaskman-256.png", icons / "cputaskman.png")
        shutil.copyfile(root / "ramtaskman/assets/ramtaskman-256.png", icons / "ramtaskman.png")

        installed_size = sum(
            path.stat().st_size
            for path in stage.rglob("*")
            if not path.is_symlink() and path.is_file()
        )
        provided_packages = ", ".join(
            f"{application} (= {app_versions[application]})" for application in applications
        )
        control = stage / "DEBIAN"
        control.mkdir()
        (control / "control").write_text(
            f"Package: taskman\nVersion: {version}\nSection: utils\nPriority: optional\n"
            f"Architecture: amd64\nInstalled-Size: {(installed_size + 1023) // 1024}\n"
            "Maintainer: Umberto Giacobbi <umberto.giacobbi@gmail.com>\n"
            "Depends: libc6 (>= 2.35), libgcc-s1, zlib1g\n"
            "Conflicts: cputaskman, ramtaskman\n"
            "Replaces: cputaskman, ramtaskman\n"
            f"Provides: {provided_packages}\n"
            "Homepage: https://umbertogiacobbi.biz\n"
            "Description: Terminal CPU and RAM monitors\n"
            " CPU TaskMan and RAM TaskMan provide process resource accounting\n"
            " and system resource dashboards through separate terminal commands.\n",
            encoding="utf-8",
        )
        for path in stage.rglob("*"):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() or path in executables else 0o644)
        stage.chmod(0o755)
        subprocess.run(
            ["dpkg-deb", "--root-owner-group", "--build", str(stage), str(output)],
            check=True,
            timeout=600,
        )
