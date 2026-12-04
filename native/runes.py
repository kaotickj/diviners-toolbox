"""Native Rune Readings and Elder Futhark reference."""

import json
from pathlib import Path
from random import SystemRandom
import tkinter as tk
from tkinter import font, ttk
import webbrowser


RANDOM = SystemRandom()


class ReadingText(ttk.Frame):
    """Scrollable, selectable text for rune interpretations and source notes."""

    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        style = ttk.Style(self)
        background = style.lookup("Card.TFrame", "background") or "#1c1429"
        foreground = style.lookup("TLabel", "foreground") or "#ece6f3"
        accent = style.lookup("Heading.TLabel", "foreground") or "#ddbf86"
        self.heading_font = font.nametofont("TkDefaultFont", root=self).copy()
        self.heading_font.configure(weight="bold")
        self.text = tk.Text(
            self, wrap="word", font="TkDefaultFont", width=1, height=6,
            padx=10, pady=8, background=background, foreground=foreground,
            selectbackground="#563c68", selectforeground="#ffffff",
            highlightthickness=0, relief="flat", state="disabled",
        )
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        self.text.tag_configure("heading", foreground=accent, font=self.heading_font)
        self.text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def show(self, sections):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for index, (heading, body) in enumerate(sections):
            if index:
                self.text.insert("end", "\n\n")
            if heading:
                self.text.insert("end", heading + "\n", "heading")
            self.text.insert("end", body)
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)


class RuneDetail(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame", padding=(12, 9))
        style = ttk.Style(self)
        background = style.lookup("Card.TFrame", "background") or "#1c1429"
        style.configure("RuneCard.Heading.TLabel", background=background)
        style.configure("RuneCard.TLabel", background=background)
        self.glyph = ttk.Label(self, font=("Noto Sans Runic", 24), style="RuneCard.Heading.TLabel")
        self.glyph.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="w")
        self.name = ttk.Label(self, style="RuneCard.Heading.TLabel")
        self.name.grid(row=0, column=1, sticky="sw")
        self.keyword = ttk.Label(self, style="RuneCard.TLabel")
        self.keyword.grid(row=1, column=1, sticky="nw")
        self.details = ReadingText(self)
        self.details.grid(row=2, column=0, columnspan=3, pady=(8, 0), sticky="nsew")
        self.rowconfigure(2, weight=1)
        self.columnconfigure(1, weight=1)

    def show(self, rune):
        self.glyph.configure(text=rune["glyph"])
        self.name.configure(text=rune["name"])
        self.keyword.configure(text=rune["keyword"])
        self.details.show((
            ("Meaning", rune["meaning"]),
            ("Reflection", rune["reflection"]),
            ("Poem context · Bruce Dickins, 1915", rune["poemBasis"]),
        ))


def load_reference(data_dir):
    with (Path(data_dir) / "runes.json").open(encoding="utf-8") as reference:
        data = json.load(reference)
    runes = data["runes"]
    ids = {rune["id"] for rune in runes}
    glyphs = {rune["glyph"] for rune in runes}
    if not len(runes) == len(ids) == len(glyphs) == 24:
        raise ValueError("The rune reference must contain 24 distinct Elder Futhark entries.")
    return data


class RuneReadings(ttk.Frame):
    def __init__(self, parent, data_dir):
        super().__init__(parent, padding=8)
        self.data = load_reference(data_dir)
        self.runes = self.data["runes"]
        self.spreads = {spread["id"]: spread["positions"] for spread in self.data["spreads"]}

        self.sections = ttk.Notebook(self)
        self.sections.grid(row=0, column=0, sticky="nsew")
        self.sections.enable_traversal()
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self._build_reading()
        self._build_reference()
        self._build_sources()

    def _build_reading(self):
        panel = ttk.Frame(self.sections, padding=12)
        self.sections.add(panel, text="Reading")
        panel.rowconfigure(3, weight=1)
        panel.columnconfigure(0, weight=1)
        instructions = ttk.Label(
            panel, text="Draw one rune for a focus, or three for Past, Present and Possible path.", style="Muted.TLabel",
            justify="left", wraplength=520,
        )
        instructions.grid(row=0, column=0, pady=(0, 10), sticky="ew")
        panel.bind("<Configure>", lambda event: instructions.configure(wraplength=max(240, event.width - 24)))

        buttons = ttk.Frame(panel)
        buttons.grid(row=1, column=0, sticky="w")
        self.single_button = ttk.Button(buttons, text="Draw one rune", command=lambda: self.draw("single"))
        self.single_button.grid(row=0, column=0)
        self.three_button = ttk.Button(buttons, text="Draw three runes", command=lambda: self.draw("three"))
        self.three_button.grid(row=0, column=1, padx=6)
        self.clear_button = ttk.Button(buttons, text="Clear reading", command=self.clear, state="disabled")
        self.clear_button.grid(row=0, column=2)

        self.reading_status = tk.StringVar(self, "Think of a question or situation, then choose a draw.")
        ttk.Label(panel, textvariable=self.reading_status, style="Muted.TLabel").grid(
            row=2, column=0, pady=(8, 6), sticky="w",
        )
        ttk.Style(self).configure("RunePositions.TNotebook.Tab", padding=(9, 4))
        self.results = ttk.Notebook(panel, style="RunePositions.TNotebook")
        self.results.grid(row=3, column=0, sticky="nsew")
        self.results.grid_remove()

    def _build_reference(self):
        self.reference = ttk.Frame(self.sections, padding=12)
        self.sections.add(self.reference, text="Rune reference")
        self.reference.rowconfigure(1, weight=1)
        self.reference.columnconfigure(0, weight=1)

        selector = ttk.Frame(self.reference)
        selector.grid(row=0, column=0, pady=(0, 8), sticky="ew")
        ttk.Label(selector, text="Elder Futhark rune").pack(side="left", padx=(0, 8))
        self.rune_picker = ttk.Combobox(selector, values=[rune["name"] for rune in self.runes], state="readonly", width=18)
        self.rune_picker.pack(side="left")
        self.rune_picker.current(0)
        self.rune_picker.bind("<<ComboboxSelected>>", lambda event: self.reference_detail.show(self.runes[self.rune_picker.current()]))
        self.reference_detail = RuneDetail(self.reference)
        self.reference_detail.grid(row=1, column=0, sticky="nsew")
        self.reference_detail.show(self.runes[0])

    def _build_sources(self):
        panel = ttk.Frame(self.sections, padding=12)
        self.sections.add(panel, text="History & sources")
        panel.rowconfigure(1, weight=1)
        panel.columnconfigure(0, weight=1)

        selector = ttk.Frame(panel)
        selector.grid(row=0, column=0, pady=(0, 8), sticky="ew")
        choices = ["Historical context", *(source["title"] for source in self.data["sources"])]
        self.source_picker = ttk.Combobox(selector, values=choices, state="readonly", width=25)
        self.source_picker.pack(side="left", fill="x", expand=True)
        self.source_picker.current(0)
        self.source_picker.bind("<<ComboboxSelected>>", lambda event: self._show_source())
        self.open_source = ttk.Button(selector, text="Open source website", command=self._open_source)
        self.open_source.pack(side="left", padx=(8, 0))
        self.source_text = ReadingText(panel)
        self.source_text.grid(row=1, column=0, sticky="nsew")
        self._show_source()

    def _show_source(self):
        selection = self.source_picker.current()
        if selection == 0:
            self.open_source.state(["disabled"])
            self.source_text.show((
                ("The 24 Elder Futhark characters", self.data["intro"]["history"]),
                ("The Covenstead interpretations", self.data["intro"]["interpretation"]),
                ("How to read the spread", self.data["readingNote"]),
            ))
            return
        source = self.data["sources"][selection - 1]
        self.open_source.state(["!disabled"])
        self.source_text.show((
            (source["title"], source["organization"]),
            ("Use in this reader", source["scope"]),
            ("Web address", source["url"]),
        ))

    def _open_source(self):
        source = self.data["sources"][self.source_picker.current() - 1]
        webbrowser.open(source["url"])

    def _show_reference(self, rune):
        self.rune_picker.current(self.runes.index(rune))
        self.reference_detail.show(rune)
        self.sections.select(self.reference)
        self.rune_picker.focus_set()

    def _remove_results(self):
        for tab_id in self.results.tabs():
            self.results.nametowidget(tab_id).destroy()

    def draw(self, spread):
        positions = self.spreads[spread]
        drawn = RANDOM.sample(self.runes, k=len(positions))
        self._remove_results()
        for position, rune in zip(positions, drawn):
            result = RuneDetail(self.results)
            result.show(rune)
            reference_button = ttk.Button(
                result, text="View in reference", command=lambda rune=rune: self._show_reference(rune),
            )
            reference_button.grid(row=0, column=2, rowspan=2, padx=(8, 0), sticky="e")
            self.results.add(result, text=f"{position} · {rune['name']}")
        self.results.grid()
        self.clear_button.state(["!disabled"])
        self.reading_status.set("A single rune to consider." if spread == "single" else "Select a position to read its interpretation.")

    def clear(self):
        self._remove_results()
        self.results.grid_remove()
        self.clear_button.state(["disabled"])
        self.reading_status.set("Reading cleared. Choose a draw when you are ready.")
        self.single_button.focus_set()


def create(parent, data_dir):
    return RuneReadings(parent, data_dir)


def smoke(parent, data_dir):
    reader = create(parent, data_dir)
    try:
        reader.pack(expand=True, fill="both")
        reader.single_button.invoke()
        tabs = reader.results.tabs()
        assert len(tabs) == 1
        assert reader.results.tab(tabs[0], "text").startswith("Your focus · ")
        reader.three_button.invoke()
        titles = [reader.results.tab(tab, "text") for tab in reader.results.tabs()]
        positions, names = zip(*(title.split(" · ", 1) for title in titles))
        assert positions == ("Past", "Present", "Possible path")
        assert len(set(names)) == 3
        reader.clear_button.invoke()
        assert not reader.results.tabs()
        reader._show_reference(reader.runes[-1])
        assert reader.rune_picker.get() == reader.runes[-1]["name"]
        reader.source_picker.current(1)
        reader._show_source()
        assert "Bruce Dickins" in reader.source_text.text.get("1.0", "end")
        parent.update_idletasks()
    finally:
        reader.destroy()
