"""Build, launch-test and archive each portable desktop executable."""

from argparse import ArgumentParser
from hashlib import file_digest
from importlib.metadata import distribution
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PROJECT = Path(__file__).resolve().parents[1]
PRODUCTS = ("Diviners-Toolbox", "Numerology", "Rune-Readings", "Tarot-Reader")
DATA = PROJECT / "native" / "data"


def build_executable(work, windows):
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--noupx",
        "--name", "Diviners-Toolbox", "--paths", str(PROJECT),
        "--distpath", str(work / "dist"), "--workpath", str(work / "build"), "--specpath", str(work),
        "--add-data", f"{DATA}:tool-data",
    ]
    if windows:
        command.append("--windowed")
    subprocess.run([*command, str(PROJECT / "native" / "main.py")], cwd=PROJECT, check=True)
    return work / "dist" / ("Diviners-Toolbox.exe" if windows else "Diviners-Toolbox")


def notices():
    for path in sorted((PROJECT / "shared").glob("*-LICENSE.txt")):
        if path.name != "bootstrap-LICENSE.txt":
            yield path.name, path
    yield "NotoSansRunic-LICENSE.txt", DATA / "fonts" / "NotoSansRunic-LICENSE.txt"
    for project in ("Pillow", "PyInstaller"):
        package = distribution(project)
        for path in package.files:
            if path.parent.name == "licenses":
                yield f"{project}-{path.name}", package.locate_file(path)


def write_archives(executable, destination, target):
    archives = []
    for product in PRODUCTS:
        filename = f"{product}{executable.suffix}"
        path = destination / f"{product}-{target}.zip"
        launch = f"Double-click {filename}." if executable.suffix else f"Run ./{filename} from this folder."
        with ZipFile(path, "w") as package:
            package.write(executable, f"{product}/{filename}")
            package.writestr(
                f"{product}/START-HERE.txt",
                f"Extract this archive. {launch}\n"
                "The app opens its own window and works offline.\n"
                "See the reader panels for method and illustration credits.\n",
            )
            for name, notice in notices():
                package.write(notice, f"{product}/licenses/{name}")
        archives.append(path)
    return archives


def smoke_archives(archives, work, windows):
    prefix = [] if windows or os.environ.get("DISPLAY") else ["xvfb-run", "-a"]
    for path, product in zip(archives, PRODUCTS, strict=True):
        name = product + (".exe" if windows else "")
        with ZipFile(path) as package:
            member = package.getinfo(f"{product}/{name}")
            executable = Path(package.extract(member, work))
        if not windows:
            executable.chmod(member.external_attr >> 16 & 0o777)
        print(f"Launching the extracted {product} desktop app", flush=True)
        subprocess.run([*prefix, str(executable), "--smoke"], check=True, timeout=180)


def main():
    parser = ArgumentParser()
    parser.add_argument("--output", type=Path, default=PROJECT / "release")
    options = parser.parse_args()
    windows = sys.platform == "win32"
    if platform.machine().lower() not in {"x86_64", "amd64"} or not (windows or sys.platform == "linux"):
        parser.error("Build on a Windows x64 or Linux x86-64 host.")
    target = "windows-x64" if windows else "linux-x86_64"
    destination = options.output.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="diviners-toolbox-build-") as directory:
        work = Path(directory)
        executable = build_executable(work, windows)
        archives = write_archives(executable, destination, target)
        smoke_archives(archives, work, windows)

    with (destination / f"SHA256SUMS-{target}.txt").open("w", encoding="utf-8", newline="\n") as checksums:
        for path in sorted(archives):
            with path.open("rb") as file:
                checksums.write(f"{file_digest(file, 'sha256').hexdigest()}  {path.name}\n")


if __name__ == "__main__":
    main()
