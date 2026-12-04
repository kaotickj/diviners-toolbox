"""Native Major Arcana reader for the Covenstead desktop toolbox."""

from io import BytesIO
import json
from pathlib import Path
from random import SystemRandom
import tkinter as tk
from tkinter import ttk


BEGINNER_EXCLUSIONS = frozenset({6, 7, 10, 13, 15, 18})
BEGINNER_POOL = "Lesson One · 16 cards"
COMPLETE_POOL = "Lesson Two onward · 22 cards"
INK = "#f0e6f2"
PANEL = "#22182d"
QUIET = "#c7b4c9"
GOLD = "#e6c693"

KRAIG_EDITION = (
    "Donald Michael Kraig, Modern Magick: Eleven Lessons in the High Magickal Arts. "
    "2nd edition, 4th printing. Llewellyn Publications, 2001."
)
ART_CREDIT = (
    "Rider–Waite–Smith Tarot, 1910 Pamela-A printing. Artwork by Pamela Colman Smith "
    "under the direction of Arthur Edward Waite. William Rider & Son, London, 1910. "
    "The bundled WebPs preserve the faces from the public-domain scans."
)


def load_tarot(data_dir):
    """Load the shared Covenstead Major Arcana and Split Hexagram definitions."""
    data = json.loads((Path(data_dir) / "tarot.json").read_text(encoding="utf-8"))
    cards = data["cards"]
    if [card["number"] for card in cards] != list(range(22)):
        raise ValueError("The Major Arcana deck must contain the 22 cards in deck order.")
    if any(card["art"]["file"] != f"{card['number']:02d}.webp" for card in cards):
        raise ValueError("The Major Arcana deck contains an unexpected artwork filename.")
    positions = data["spread"]["positions"]
    if [position["number"] for position in positions] != list(range(1, 8)):
        raise ValueError("The Split Hexagram must have seven numbered positions.")
    if [number for group in data["spread"]["revealGroups"] for number in group] != list(range(1, 8)):
        raise ValueError("The Split Hexagram reveal order is incomplete.")
    return data


def shuffle_packet(cards, rng):
    """Shuffle the deck without replacement and turn a random subset end for end."""
    packet = [(card, bool(rng.getrandbits(1))) for card in cards]
    rng.shuffle(packet)
    if all(reversed_ == packet[0][1] for _, reversed_ in packet):
        index = rng.randrange(len(packet))
        card, reversed_ = packet[index]
        packet[index] = card, not reversed_
    return packet


def cut_packet(packet, rng):
    """Cut at two distinct points and collect the three piles right to left."""
    first, second = sorted(rng.sample(range(1, len(packet)), 2))
    return packet[second:] + packet[first:second] + packet[:first]


def draw_contemplation(cards, include_all, rng):
    """Draw one upright card from the requested contemplation pool."""
    pool = cards if include_all else [
        card for card in cards if card["number"] not in BEGINNER_EXCLUSIONS
    ]
    return rng.choice(pool)


def _notes_panel(parent):
    container = ttk.Frame(parent, style="Card.TFrame", padding=4)
    text = tk.Text(
        container, wrap="word", width=34, height=12, relief="flat", borderwidth=0,
        padx=8, pady=8, background=PANEL, foreground=INK, insertbackground=INK,
        selectbackground="#725781", selectforeground="#ffffff", spacing1=2,
        spacing3=4, state="disabled", takefocus=True,
    )
    text.tag_configure("heading", foreground=GOLD, spacing1=6, spacing3=4)
    text.tag_configure("quiet", foreground=QUIET)
    scroll = ttk.Scrollbar(container, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    text.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    return container, text


def _write_notes(widget, entries, append=False):
    widget.configure(state="normal")
    if not append:
        widget.delete("1.0", "end")
    start = widget.index("end-1c")
    for value, tag in entries:
        widget.insert("end", value, tag)
    widget.configure(state="disabled")
    if append:
        widget.see(start)
    else:
        widget.yview_moveto(0)


class TarotPanel(ttk.Frame):
    def __init__(self, parent, data_dir):
        super().__init__(parent)
        self.data_dir = Path(data_dir)
        self.data = load_tarot(self.data_dir)
        self.deck = self.data["cards"]
        self.spread = self.data["spread"]
        self.rng = SystemRandom()
        self.images = {}
        self.card_height = 66
        self.selected_card = None
        self.contemplation_card = None
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True)
        for label, build in (
            ("Split Hexagram", self._make_hexagram), ("Contemplation", self._make_contemplation),
            ("Major Arcana", self._make_gallery), ("Sources", self._make_sources),
        ):
            tab = ttk.Frame(self.tabs, padding=(12, 8))
            self.tabs.add(tab, text=label)
            build(tab)
        self.reset_reading(focus=False)

    def _art(self, card, height, reversed_=False):
        from PIL import Image

        key = (card["number"], height, reversed_)
        if key not in self.images:
            with Image.open(self.data_dir / "tarot" / card["art"]["file"]) as source:
                art = source.convert("RGB")
            art.thumbnail((height, height), Image.Resampling.LANCZOS)
            if reversed_:
                art = art.transpose(Image.Transpose.ROTATE_180)
            with BytesIO() as png:
                art.save(png, format="PNG")
                self.images[key] = tk.PhotoImage(data=png.getvalue(), format="png", master=self)
        return self.images[key]

    def _make_hexagram(self, frame):
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(4, weight=1)
        ttk.Label(frame, text="The seven-card Split Hexagram", style="Heading.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(frame, text=self.spread["questionPrompt"], style="Muted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 0)
        )
        controls = ttk.Frame(frame)
        controls.grid(row=2, column=0, sticky="ew", pady=(5, 5))
        controls.columnconfigure(0, weight=1)
        self.question = ttk.Entry(controls)
        self.question.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.question.bind("<Return>", lambda _event: self.advance_reading())
        self.advance = ttk.Button(controls, command=self.advance_reading, width=24)
        self.advance.grid(row=0, column=1)
        self.clear = ttk.Button(controls, text="Clear reading", command=self.reset_reading)
        self.clear.grid(row=0, column=2, padx=(6, 0))
        self.status = ttk.Label(frame, style="Muted.TLabel", wraplength=600)
        self.status.grid(row=3, column=0, sticky="ew", pady=(3, 6))
        workspace = ttk.Frame(frame)
        workspace.grid(row=4, column=0, sticky="nsew")
        workspace.columnconfigure(1, weight=1)
        workspace.rowconfigure(0, weight=1)
        board = ttk.Frame(workspace, padding=(0, 0, 10, 0))
        board.grid(row=0, column=0, sticky="n")
        self.slots = {}
        for position in self.spread["positions"]:
            number = position["number"]
            slot = ttk.Frame(board, padding=(3, 1), style="Card.TFrame")
            slot.grid(row=position["row"] - 1, column=position["column"] - 1, padx=2, pady=2)
            artwork = ttk.Label(slot, anchor="center", width=7)
            artwork.pack(fill="x")
            caption = ttk.Label(slot, anchor="center", style="Muted.TLabel")
            caption.pack(fill="x")
            self.slots[number] = artwork, caption
        panel, self.notes = _notes_panel(workspace)
        panel.grid(row=0, column=1, sticky="nsew")
        workspace.bind("<Configure>", self._fit_cards)

    def _fit_cards(self, event):
        caption_height = self.slots[1][1].winfo_reqheight()
        available = event.height // 5 - caption_height - 8
        fitted = max(26, min(66, available // 8 * 8 + 2))
        if fitted != self.card_height:
            self.card_height = fitted
            self._refresh_cards()

    def _card_back(self, facedown):
        key = ("back", facedown, self.card_height)
        if key not in self.images:
            width = round(self.card_height * 0.6)
            back = tk.PhotoImage(master=self, width=width, height=self.card_height)
            if facedown:
                back.put("#715383", to=(0, 0, width, self.card_height))
                back.put("#342541", to=(1, 1, width - 1, self.card_height - 1))
                back.put(GOLD, to=(width // 2 - 1, self.card_height // 2 - 1,
                                   width // 2 + 2, self.card_height // 2 + 2))
            self.images[key] = back
        return self.images[key]

    def _refresh_cards(self):
        revealed = {
            number for group in self.spread["revealGroups"][:self.group] for number in group
        }
        for number, (artwork, caption) in self.slots.items():
            if number in revealed:
                card, reversed_ = self.reading[number - 1]
                artwork.configure(text="", image=self._art(card, self.card_height, reversed_))
                caption.configure(text=f"{number} · {'R' if reversed_ else 'U'}")
            else:
                image = self._card_back(self.reading is not None)
                artwork.configure(text="", image=image)
                caption.configure(text=str(number))

    def reset_reading(self, focus=True):
        self.packet = None
        self.reading = None
        self.group = 0
        self.question.configure(state="normal")
        self.question.delete(0, "end")
        self.advance.configure(text="Shuffle the Major Arcana", state="normal")
        self.clear.configure(state="disabled")
        self._refresh_cards()
        self.status.configure(text="Enter an optional question, then shuffle all 22 Major Arcana.")
        _write_notes(self.notes, [
            ("The reading\n", "heading"),
            ("Cards appear here in reveal order, with their positions, meanings, and study questions.", "quiet"),
        ])
        if focus:
            self.question.focus_set()

    def advance_reading(self):
        if self.packet is None:
            self.packet = shuffle_packet(self.deck, self.rng)
            self.question.configure(state="readonly")
            self.clear.configure(state="normal")
            self.advance.configure(text="Cut, collect and deal")
            self.status.configure(text="The Major Arcana are mixed, with some cards turned end for end.")
            self.advance.focus_set()
            return
        if self.reading is None:
            self.reading = cut_packet(self.packet, self.rng)[:7]
            self._refresh_cards()
            _write_notes(self.notes, [("The reading\n", "heading")])
            self.status.configure(text="Seven cards are dealt face down in the Split Hexagram.")
            self.advance.configure(text="Reveal cards 1 and 2")
            return
        if self.group == len(self.spread["revealGroups"]):
            return
        entries = []
        for number in self.spread["revealGroups"][self.group]:
            position = self.spread["positions"][number - 1]
            card, reversed_ = self.reading[number - 1]
            orientation = "Reversed" if reversed_ else "Upright"
            entries.extend([
                (f"{number} · {position['label']}\n", "heading"),
                (f"{card['displayName']} · {orientation}\n", "heading"),
                (position["detail"] + "\n", "quiet"),
                (card["reversed" if reversed_ else "upright"] + "\n", ""),
                (card["reflection"] + "\n\n", "quiet"),
            ])
        _write_notes(self.notes, entries, append=True)
        self.group += 1
        self._refresh_cards()
        if self.group < len(self.spread["revealGroups"]):
            next_number = self.spread["revealGroups"][self.group][0]
            self.advance.configure(text=f"Reveal card {next_number}")
            self.status.configure(text="Read each revealed card in its position before turning the next one.")
        else:
            self.advance.configure(text="Reading complete", state="disabled")
            self.clear.focus_set()
            self.status.configure(text="All seven cards are face up. Read the outcome alongside your wishes and the advice.")

    def _make_contemplation(self, frame):
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(2, weight=1)
        ttk.Label(frame, text="Study one card in contemplation", style="Heading.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        controls = ttk.Frame(frame)
        controls.grid(row=1, column=0, sticky="ew", pady=(9, 10))
        ttk.Label(controls, text="Contemplation deck").pack(side="left", padx=(0, 6))
        self.pool = ttk.Combobox(
            controls, state="readonly", values=(BEGINNER_POOL, COMPLETE_POOL), width=27
        )
        self.pool.current(0)
        self.pool.pack(side="left", padx=(0, 8))
        self.draw = ttk.Button(controls, text="Draw a contemplation card", command=self.contemplate)
        self.draw.pack(side="left")
        result = ttk.Frame(frame)
        result.grid(row=2, column=0, sticky="nsew")
        result.rowconfigure(0, weight=1)
        result.columnconfigure(1, weight=1)
        self.contemplation_art = ttk.Label(result)
        self.contemplation_art.grid(row=0, column=0, sticky="n", padx=(0, 12))
        panel, self.contemplation_notes = _notes_panel(result)
        panel.grid(row=0, column=1, sticky="nsew")
        _write_notes(self.contemplation_notes, [
            ("Prepare for contemplation\n", "heading"),
            ("Settle first with Kraig’s relaxation practice. Lesson One sets aside VI, VII, X, XIII, XV, and XVIII. "
             "Lesson Two brings them back after at least six weeks of regular practice.\n\n", ""),
            ("Modern Magick, lesson one, p. 13 and lesson two, p. 76.", "quiet"),
        ])

    def contemplate(self):
        self.contemplation_card = draw_contemplation(self.deck, self.pool.get() == COMPLETE_POOL, self.rng)
        card = self.contemplation_card
        self.contemplation_art.configure(image=self._art(card, 300))
        _write_notes(self.contemplation_notes, [
            (f"{card['number']} · {card['displayName']}\n", "heading"),
            ("Look at the image for up to three minutes. Set the card down and take three deep breaths. "
             "Note the card number and name, what you noticed, and what came to mind.\n\n", ""),
            ("Modern Magick, lesson one, p. 13 and lesson two, p. 76.", "quiet"),
        ])
        self.draw.configure(text="Draw another contemplation card")

    def _make_gallery(self, frame):
        frame.columnconfigure(2, weight=1)
        frame.rowconfigure(1, weight=1)
        ttk.Label(frame, text="The 22 Major Arcana", style="Heading.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 9)
        )
        list_frame = ttk.Frame(frame, style="Card.TFrame", padding=4)
        list_frame.grid(row=1, column=0, sticky="ns", padx=(0, 10))
        self.gallery = tk.Listbox(
            list_frame, exportselection=False, activestyle="dotbox", width=22, height=12,
            relief="flat", borderwidth=0, background=PANEL, foreground=INK,
            selectbackground="#725781", selectforeground="#ffffff", takefocus=True,
        )
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.gallery.yview)
        self.gallery.configure(yscrollcommand=scroll.set)
        self.gallery.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for card in self.deck:
            self.gallery.insert("end", f"{card['number']:02d} · {card['displayName']}")
        self.gallery.bind("<<ListboxSelect>>", self._gallery_selected)
        self.gallery_art = ttk.Label(frame)
        self.gallery_art.grid(row=1, column=1, sticky="n", padx=(0, 10))
        panel, self.gallery_notes = _notes_panel(frame)
        panel.grid(row=1, column=2, sticky="nsew")
        self.gallery.selection_set(0)
        self.show_card(0)

    def _gallery_selected(self, _event):
        selection = self.gallery.curselection()
        if selection:
            self.show_card(selection[0])

    def show_card(self, index):
        self.selected_card = self.deck[index]
        card = self.selected_card
        editions = "\n".join(f"Modern Magick · {page}" for _, page in card["citations"])
        self.gallery_art.configure(image=self._art(card, 265))
        _write_notes(self.gallery_notes, [
            (f"{card['number']} · {card['displayName']}\n", "heading"),
            (f"Tree of Life path {card['path']}\n\n", "quiet"),
            ("Upright\n", "heading"), (card["upright"] + "\n\n", ""),
            ("Reversed\n", "heading"), (card["reversed"] + "\n\n", ""),
            ("For your journal\n", "heading"), (card["reflection"] + "\n\n", ""),
            ("Edition references and artwork\n", "heading"),
            (editions + "\n\n" + card["art"]["source"], "quiet"),
        ])

    def _make_sources(self, frame):
        ttk.Label(frame, text="Sources and method", style="Heading.TLabel").pack(anchor="w", pady=(0, 9))
        panel, text = _notes_panel(frame)
        panel.pack(fill="both", expand=True)
        _write_notes(text, [
            ("Split Hexagram and contemplation\n", "heading"),
            (KRAIG_EDITION + "\n", ""),
            ("Lesson One, pp. 13–15 and 20–23. Lesson Two, p. 76. Lesson Four, p. 148.\n\n", "quiet"),
            ("The two triangles and the center\n", "heading"),
            ("Read 1 and 2 together as unknown spiritual influences, with greater weight on 2. "
             "Position 3 gives spiritual advice. Positions 4 and 5 bring unconscious and conscious desires into view. "
             "Use 6 for practical advice. Position 7 shows the possible outcome if you go ahead at this time.\n\n", ""),
            ("The card notes\n", "heading"),
            (self.data["cardNotesIntro"] + "\n\n", ""),
            ("Artwork\n", "heading"),
            (ART_CREDIT + "\n", ""),
            ("An individual source URL is listed with each card in Major Arcana.", "quiet"),
        ])


def create(parent, data_dir):
    """Return the native reader panel without placing it in the parent's layout."""
    return TarotPanel(parent, data_dir)


def smoke(parent, data_dir):
    """Exercise the native reader with the caller's active Tk interpreter."""
    panel = create(parent, data_dir)
    try:
        panel.question.insert(0, "What might follow if I join the study group?")
        panel.advance.invoke()
        assert str(panel.question.cget("state")) == "readonly"
        panel.advance.invoke()
        assert len({card["number"] for card, _ in panel.reading}) == 7
        for group in panel.spread["revealGroups"]:
            panel.advance.invoke()
            for number in group:
                artwork, caption = panel.slots[number]
                assert artwork.cget("image") and " · " in caption.cget("text")
        assert panel.advance.instate(["disabled"])
        assert "Outcome if you proceed now" in panel.notes.get("1.0", "end")
        panel.clear.invoke()
        assert panel.reading is None and panel.question.get() == ""
        panel.draw.invoke()
        assert panel.contemplation_card["number"] not in BEGINNER_EXCLUSIONS
        assert panel.contemplation_art.cget("image")
        panel.pool.current(1)
        panel.draw.invoke()
        assert panel.contemplation_card["number"] in range(22)
        for index in range(22):
            panel.show_card(index)
            assert panel.selected_card["number"] == index
            assert panel.gallery_art.cget("image")
        assert panel.selected_card["art"]["source"] in panel.gallery_notes.get("1.0", "end")
    finally:
        panel.destroy()
