# Diviners Toolbox

Desktop editions of the Covenstead’s Numerology, Rune Readings, and Tarot Reader. Each tool is available on its own. The suite includes all three in a tabbed window.

## Run

Download an archive for Windows x64 or Linux x86-64 from the [releases page](https://github.com/kaotickj/diviners-toolbox/releases) and extract it. Open the named executable from the extracted folder. On Linux you can also run it from the terminal, for example with `./Diviners-Toolbox`. The Tk desktop apps work offline.

## Build

Use Python 3.13 with Tcl/Tk on Windows x64 or Linux x86-64. Headless Linux builds also need Xvfb to test the packaged windows.

```text
python -m pip install -r requirements-build.txt
python tools/build.py
```

The build opens and exercises each extracted executable before writing its checksums under `release/`. The [Portable builds workflow](.github/workflows/portable.yml) builds and tests the ZIPs on Windows and Ubuntu.

To launch the suite from source, run `python -m native.main` from the repository root.

## Sources and credits

The apps retain the Covenstead’s calculation rules, reader texts, and source notes. The tarot reader uses Donald Michael Kraig’s Split Hexagram and contemplation methods and includes Pamela Colman Smith’s 1910 Pamela-A card illustrations. The rune reader uses Noto Sans Runic. The archives include the applicable font and runtime license notices.

The original [portable web packages](https://github.com/kaotickj/diviners-toolbox/releases/tag/v1.0.0) remain available in the v1.0.0 release.
