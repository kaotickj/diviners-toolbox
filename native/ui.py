"""Shared styles for the desktop tools."""

from tkinter import font, ttk


BACKGROUND = "#160e24"
PANEL = "#23182f"
FIELD = "#1a1224"
BORDER = "#614b71"
TEXT = "#ebe1ef"
MUTED = "#c9b7d1"
GOLD = "#e0c48b"


def apply_theme(root):
    root.configure(background=BACKGROUND)
    default = font.nametofont("TkDefaultFont")
    heading = (default.actual("family"), 15, "bold")
    display = ("Georgia", 24, "normal")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BACKGROUND, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=PANEL, darkcolor=PANEL, troughcolor=FIELD, focuscolor=GOLD)
    style.configure("TLabel", padding=0)
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Heading.TLabel", font=heading, foreground=GOLD)
    style.configure("Title.TLabel", font=display, foreground=GOLD)
    style.configure("Card.TFrame", background=PANEL, relief="solid", borderwidth=1)
    style.configure("Card.TLabel", background=PANEL, foreground=TEXT)
    style.configure("Value.TLabel", background=PANEL, foreground=GOLD, font=heading)
    style.configure("TButton", background=PANEL, padding=(12, 7))
    style.map("TButton", background=[("pressed", BORDER), ("active", "#3c294b")],
              foreground=[("disabled", MUTED)])
    style.configure("Accent.TButton", background=GOLD, foreground=BACKGROUND)
    style.map("Accent.TButton", background=[("pressed", "#c9ac75"), ("active", "#f3d8a1")])
    style.configure("TEntry", fieldbackground=FIELD, insertcolor=TEXT, padding=7)
    style.configure("TCombobox", fieldbackground=FIELD, arrowcolor=GOLD, padding=6)
    style.map("TCombobox", fieldbackground=[("readonly", FIELD)],
              foreground=[("readonly", TEXT)], selectbackground=[("readonly", FIELD)],
              selectforeground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", BORDER)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)
    style.configure("TNotebook", borderwidth=0, tabmargins=(0, 0, 0, 4))
    style.configure("TNotebook.Tab", background=PANEL, padding=(12, 8))
    style.map("TNotebook.Tab", background=[("selected", BORDER), ("active", "#3c294b")],
              foreground=[("selected", GOLD)])
    style.configure("TSeparator", background=BORDER)
