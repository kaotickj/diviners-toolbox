"""Start the desktop suite or one independently packaged tool."""

from argparse import ArgumentParser
import ctypes
from ctypes.util import find_library
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

from native import numerology, runes, tarot, ui


TOOLS = {
    "numerology": ("Numerology", numerology),
    "runes": ("Rune Readings", runes),
    "tarot": ("Tarot Reader", tarot),
}
EXECUTABLES = {
    title.lower().replace(" ", "-"): key for key, (title, _module) in TOOLS.items()
}


def register_rune_font(data_dir):
    """Load the bundled Elder Futhark face for this process."""
    font_path = data_dir / "fonts" / "NotoSansRunic-Regular.ttf"
    if sys.platform == "win32":
        function = ctypes.windll.gdi32.AddFontResourceExW
        function.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
        function(str(font_path), 0x10, None)
    elif sys.platform.startswith("linux"):
        library = find_library("fontconfig")
        if library:
            config = ctypes.CDLL(library)
            config.FcConfigGetCurrent.restype = ctypes.c_void_p
            config.FcConfigAppFontAddFile.argtypes = (ctypes.c_void_p, ctypes.c_char_p)
            config.FcConfigAppFontAddFile(config.FcConfigGetCurrent(), os.fsencode(font_path))


def create_window(root, tool, data_dir):
    title = TOOLS[tool][0] if tool else "Diviners Toolbox"
    root.title(title)
    root.geometry("920x700" if tool != "numerology" else "670x510")
    root.minsize(700 if tool in (None, "tarot") else 600, 530)
    ui.apply_theme(root)
    body = ttk.Frame(root, padding=(20, 16, 20, 10))
    body.pack(fill="both", expand=True)
    ttk.Label(body, text="The Covenstead", style="Muted.TLabel").pack(anchor="w")
    ttk.Label(body, text=title, style="Title.TLabel").pack(anchor="w", pady=(0, 12))
    if tool:
        TOOLS[tool][1].create(body, data_dir).pack(fill="both", expand=True)
    else:
        tabs = ttk.Notebook(body)
        tabs.enable_traversal()
        tabs.pack(fill="both", expand=True)
        for label, module in TOOLS.values():
            tabs.add(module.create(tabs, data_dir), text=label)


def main():
    parser = ArgumentParser()
    parser.add_argument("--tool", choices=TOOLS)
    parser.add_argument("--smoke", action="store_true", help="Exercise the packaged desktop widgets and exit.")
    args = parser.parse_args()
    tool = args.tool or EXECUTABLES.get(Path(sys.executable).stem.lower())
    bundle_dir = getattr(sys, "_MEIPASS", None)
    data_dir = Path(bundle_dir) / "tool-data" if bundle_dir else Path(__file__).parent / "data"
    register_rune_font(data_dir)

    root = tk.Tk()
    if args.smoke:
        try:
            create_window(root, tool, data_dir)
            root.update()
            assert root.winfo_viewable()
            modules = (TOOLS[tool],) if tool else TOOLS.values()
            for _label, module in modules:
                module.smoke(root, data_dir)
        finally:
            root.destroy()
        return
    create_window(root, tool, data_dir)
    root.mainloop()


if __name__ == "__main__":
    main()
