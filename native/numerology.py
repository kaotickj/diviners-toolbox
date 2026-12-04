"""The Covenstead's repeating English letter table."""

import re
from tkinter import StringVar, ttk
from unicodedata import normalize


def name_number(name):
    normalized = re.sub(r"[\u0300-\u036f]", "", normalize("NFD", name)).upper()
    values = [(ord(letter) - ord("A")) % 9 + 1 for letter in re.findall("[A-Z]", normalized)]
    if not values:
        return None
    total = reduced = sum(values)
    while reduced > 9:
        reduced = sum(int(digit) for digit in str(reduced))
    return total, reduced


def create(parent, _data_dir):
    panel = ttk.Frame(parent, padding=(12, 10))
    panel.columnconfigure(0, weight=1)
    ttk.Label(panel, text="English-system name number", style="Heading.TLabel").grid(sticky="w")
    ttk.Label(panel, text="Letter values repeat from 1 to 9. Add the letters in a name, then reduce the total.",
              style="Muted.TLabel", wraplength=510).grid(sticky="w", pady=(5, 16))

    ttk.Label(panel, text="Enter a name").grid(sticky="w", pady=(0, 5))
    controls = ttk.Frame(panel, name="controls")
    controls.grid(sticky="ew")
    controls.columnconfigure(0, weight=1)
    name = ttk.Entry(controls, name="person_name")
    name.grid(row=0, column=0, sticky="ew", padx=(0, 8))
    result = StringVar(panel, value="Letters A–Z are assigned values 1–9, repeating.")

    def calculate(_event=None):
        number = name_number(name.get())
        if number is None:
            result.set("Enter at least one letter A–Z.")
        else:
            total, reduced = number
            result.set(f"Letter sum {total}   ·   Reduced number {reduced}")

    name.bind("<Return>", calculate)
    button = ttk.Button(controls, name="calculate", text="Calculate", style="Accent.TButton", command=calculate)
    button.grid(row=0, column=1)

    outcome = ttk.Frame(panel, name="outcome", style="Card.TFrame", padding=12)
    outcome.grid(sticky="ew", pady=(12, 20))
    ttk.Label(outcome, name="result", textvariable=result, style="Value.TLabel", wraplength=500).pack(anchor="w")

    ttk.Label(panel, text="English letter table", style="Heading.TLabel").grid(sticky="w", pady=(0, 6))
    table = ttk.Frame(panel, style="Card.TFrame", padding=8)
    table.grid(sticky="ew")
    for column in range(9):
        table.columnconfigure(column, weight=1, uniform="letter")
        ttk.Label(table, text=str(column + 1), style="Value.TLabel", anchor="center").grid(
            row=0, column=column, sticky="ew", pady=(0, 4)
        )
        for row, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[column::9], start=1):
            ttk.Label(table, text=letter, style="Card.TLabel", anchor="center").grid(
                row=row, column=column, sticky="ew", pady=1
            )
    ttk.Label(panel, text="Mara Vale adds to 28. Then 2 + 8 = 10 and 1 + 0 = 1.",
              style="Muted.TLabel", wraplength=510).grid(sticky="w", pady=(12, 0))
    return panel


def smoke(parent, data_dir):
    assert name_number("Mara Vale") == (28, 1)
    assert name_number("Élodie") == (32, 5)
    assert name_number("123 🎴") is None
    panel = create(parent, data_dir)
    try:
        entry = panel.nametowidget("controls.person_name")
        entry.insert(0, "Élodie")
        panel.nametowidget("controls.calculate").invoke()
        label = panel.nametowidget("outcome.result")
        assert label.getvar(label.cget("textvariable")) == "Letter sum 32   ·   Reduced number 5"
    finally:
        panel.destroy()
