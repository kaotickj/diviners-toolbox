from argparse import ArgumentParser
from hashlib import sha256
from html import escape
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parents[1]
APPS = {
    "numerology": ("Numerology", "Numerology", "Calculate a name number with the Covenstead’s English letter table."),
    "runes": ("Rune Readings", "Rune-Readings", "Draw one rune or lay out a three-rune reading."),
    "tarot": ("Tarot Reader", "Tarot-Reader", "Read the twenty-two Major Arcana with the Split Hexagram and contemplation."),
}


def document(title, body, styles, back="", script=""):
    assets = "".join(f'<link rel="stylesheet" href="{path}">' for path in styles)
    return f"""<!doctype html>
<html lang="en" data-bs-theme="dark">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | Diviners Toolbox</title>
  {assets}
</head>
<body>
  <main class="toolbox-shell">
    {back}
    <header class="toolbox-heading"><p>The Covenstead</p><h1>{escape(title)}</h1></header>
    {body}
  </main>
  {script}
</body>
</html>
"""


def export_app(app_id, destination, shared_path, in_suite=False):
    title, _, _ = APPS[app_id]
    source = PROJECT / "apps" / app_id
    destination.mkdir(parents=True)
    shutil.copy2(source / "app.js", destination / "app.js")
    shutil.copy2(source / "app.css", destination / "app.css")
    if (source / "assets").is_dir():
        shutil.copytree(source / "assets", destination / "assets")
    styles = [f"{shared_path}/bootstrap.min.css", f"{shared_path}/shell.css", "app.css"]
    navigation = '<nav aria-label="Toolbox"><a href="../../index.html">All applications</a></nav>' if in_suite else ""
    body = (source / "body.html").read_text(encoding="utf-8")
    page = document(title, body, styles, navigation, '<script src="app.js" defer></script>')
    (destination / "index.html").write_text(page, encoding="utf-8")


def export_suite(destination):
    for app_id in APPS:
        export_app(app_id, destination / "apps" / app_id, "../../shared", in_suite=True)
    links = "".join(
        f'<li><a href="apps/{app_id}/index.html">{escape(title)}</a><p>{escape(description)}</p></li>'
        for app_id, (title, _, description) in APPS.items()
    )
    body = f'<p>Choose an application. Readings and calculations run locally in your browser.</p><ul class="tool-list">{links}</ul>'
    (destination / "index.html").write_text(
        document("Diviners Toolbox", body, ["shared/bootstrap.min.css", "shared/shell.css"]),
        encoding="utf-8",
    )


def build_launcher(work, windows):
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--name", "toolbox-launcher",
        "--distpath", str(work / "dist"), "--workpath", str(work / "build"), "--specpath", str(work),
    ]
    if windows:
        command.append("--windowed")
    subprocess.run([*command, str(PROJECT / "tools" / "launcher.py")], check=True)
    return work / "dist" / ("toolbox-launcher.exe" if windows else "toolbox-launcher")


def package_all(work, out, windows):
    if platform.machine().lower() not in {"x86_64", "amd64"}:
        raise SystemExit("The portable launchers are built for x86-64.")
    target = "windows-x64" if windows else "linux-x86_64"
    launcher = build_launcher(work, windows)
    suffix = ".exe" if windows else ""
    archives = []
    for app_id, (_, slug, _) in [*APPS.items(), ("suite", ("Diviners Toolbox", "Diviners-Toolbox", ""))]:
        package = work / slug
        if app_id == "suite":
            export_suite(package)
        else:
            export_app(app_id, package, "shared")
        shutil.copytree(PROJECT / "shared", package / "shared")
        shutil.copy2(launcher, package / (slug+suffix))
        launch = f"Double-click {slug}.exe." if windows else f"Run ./{slug} from this folder."
        instructions = f"Extract the complete archive. {launch}\nYou can also open index.html directly in a browser.\n"
        (package / "START-HERE.txt").write_text(instructions, encoding="utf-8")
        name = shutil.make_archive(str(out / f"{slug}-{target}"), "zip", work, slug)
        archives.append(Path(name))
    lines = [f"{sha256(path.read_bytes()).hexdigest()}  {path.name}" for path in archives]
    (out / f"SHA256SUMS-{target}.txt").write_text("\n".join(lines)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = ArgumentParser(description="Build portable Diviners Toolbox ZIPs on Linux or Windows.")
    parser.add_argument("--output", type=Path, default=PROJECT / "release")
    options = parser.parse_args()
    output = options.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="diviners-build-") as temporary:
        package_all(Path(temporary), output, sys.platform == "win32")
