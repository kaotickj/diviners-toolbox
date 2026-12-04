# Diviners Toolbox

Portable editions of the Covenstead’s Numerology, Rune Readings, and Tarot Reader. Download any of the three apps separately or use the suite to switch between them.

## Run

Extract the whole ZIP and open its launcher. Windows uses an `.exe`, and Linux uses an x86-64 executable. The launcher opens the local `index.html` in your default browser. You can also open that file directly. The applets need no network connection to calculate or draw. External source links open only when selected.

## Build

Run these commands with Python 3.13 on Windows x64 or Linux x86-64.

```text
python -m pip install pyinstaller==6.22.3
python tools/build.py
```

Each build writes four ZIPs and a SHA-256 manifest under `release/`. The [Portable builds workflow](.github/workflows/portable.yml) makes the same packages on Windows and Ubuntu runners. Open a completed workflow run to find its artifacts.

## Sources and credits

The applets retain the Covenstead’s calculation rules, reader texts and source notes. The tarot reader uses Donald Michael Kraig’s Split Hexagram and contemplation methods. Pamela Colman Smith’s 1910 Pamela-A illustrations are credited in the reader. The rune font’s SIL Open Font License and the bundled Bootstrap and Python license notices travel with the packages.
