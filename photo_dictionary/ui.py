"""ttk-based user interface for Word's Quest."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:  # pragma: no cover - Pillow is a required dependency,
    PIL_AVAILABLE = False  # but we degrade gracefully instead of crashing.

from .data import Dictionary

# -- palette ---------------------------------------------------------------
COLOR_BG = "#FBF3E7"          # warm cream background
COLOR_CARD = "#FFFFFF"        # card / panel background
COLOR_HEADER = "#2F3E46"      # deep slate header
COLOR_HEADER_TEXT = "#FBF3E7"
COLOR_ACCENT = "#EF8354"      # coral - primary actions
COLOR_ACCENT_DARK = "#D96C34"
COLOR_SECONDARY = "#84A98C"   # sage green - secondary actions
COLOR_SECONDARY_DARK = "#6B8E76"
COLOR_TEXT = "#2F3E46"
COLOR_MUTED = "#7A8B8B"
COLOR_ERROR = "#C1443D"
COLOR_BORDER = "#E4D9C4"

FONT_FAMILY = "Segoe UI"

IMAGE_BOX = (320, 320)


class WordsQuestApp:
    """Owns the Tk root window and wires up all the pages of the app."""

    def __init__(self, root: tk.Tk, csv_path: str, images_dir: str, logo_path: str | None = None):
        self.root = root
        self.dictionary = Dictionary(csv_path=csv_path, images_dir=images_dir)
        self.logo_path = logo_path

        self._photo_ref = None  # keep a strong reference so PhotoImage isn't GC'd
        self._logo_ref = None

        self._configure_root()
        self._configure_style()
        self._build_layout()

    # -- setup -----------------------------------------------------------
    def _configure_root(self) -> None:
        self.root.title("Word's Quest - Photo Dictionary")
        self.root.geometry("900x620")
        self.root.minsize(760, 560)
        self.root.configure(bg=COLOR_BG)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        # 'clam' is the most reliably themeable base across platforms.
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("App.TFrame", background=COLOR_BG)
        style.configure("Card.TFrame", background=COLOR_CARD, relief="flat")
        style.configure("Header.TFrame", background=COLOR_HEADER)

        style.configure(
            "Header.TLabel",
            background=COLOR_HEADER,
            foreground=COLOR_HEADER_TEXT,
            font=(FONT_FAMILY, 20, "bold"),
        )
        style.configure(
            "Subheader.TLabel",
            background=COLOR_HEADER,
            foreground="#C7D6D6",
            font=(FONT_FAMILY, 10),
        )
        style.configure("Body.TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=(FONT_FAMILY, 10))
        style.configure("CardBody.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT, font=(FONT_FAMILY, 10))
        style.configure(
            "WordTitle.TLabel",
            background=COLOR_CARD,
            foreground=COLOR_TEXT,
            font=(FONT_FAMILY, 18, "bold"),
        )
        style.configure("Muted.TLabel", background=COLOR_BG, foreground=COLOR_MUTED, font=(FONT_FAMILY, 9))
        style.configure("MutedCard.TLabel", background=COLOR_CARD, foreground=COLOR_MUTED, font=(FONT_FAMILY, 9))
        style.configure("Status.TLabel", background=COLOR_BG, foreground=COLOR_MUTED, font=(FONT_FAMILY, 9))
        style.configure("Error.TLabel", background=COLOR_CARD, foreground=COLOR_ERROR, font=(FONT_FAMILY, 10, "bold"))

        style.configure(
            "Search.TEntry",
            fieldbackground=COLOR_CARD,
            bordercolor=COLOR_BORDER,
            lightcolor=COLOR_BORDER,
            darkcolor=COLOR_BORDER,
            padding=8,
            font=(FONT_FAMILY, 12),
        )

        style.configure(
            "Accent.TButton",
            background=COLOR_ACCENT,
            foreground="white",
            font=(FONT_FAMILY, 10, "bold"),
            padding=(14, 8),
            borderwidth=0,
        )
        style.map("Accent.TButton", background=[("active", COLOR_ACCENT_DARK), ("disabled", COLOR_BORDER)])

        style.configure(
            "Secondary.TButton",
            background=COLOR_SECONDARY,
            foreground="white",
            font=(FONT_FAMILY, 10, "bold"),
            padding=(14, 8),
            borderwidth=0,
        )
        style.map("Secondary.TButton", background=[("active", COLOR_SECONDARY_DARK)])

        style.configure(
            "Ghost.TButton",
            background=COLOR_BG,
            foreground=COLOR_TEXT,
            font=(FONT_FAMILY, 9),
            padding=(10, 6),
            borderwidth=1,
        )

        style.configure("TNotebook", background=COLOR_BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=COLOR_BG,
            foreground=COLOR_MUTED,
            padding=(16, 8),
            font=(FONT_FAMILY, 10, "bold"),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", COLOR_CARD)],
            foreground=[("selected", COLOR_TEXT)],
        )

    def _build_layout(self) -> None:
        self._build_header()

        body = ttk.Frame(self.root, style="App.TFrame", padding=(24, 18, 24, 18))
        body.pack(fill="both", expand=True)

        notebook = ttk.Notebook(body)
        notebook.pack(fill="both", expand=True)

        self.lookup_tab = LookupTab(notebook, self)
        notebook.add(self.lookup_tab, text="Look Up a Word")

        self.add_word_tab = AddWordTab(notebook, self)
        notebook.add(self.add_word_tab, text="Add a Word")

        self.status_var = tk.StringVar(value=self._status_text())
        status = ttk.Label(body, textvariable=self.status_var, style="Status.TLabel")
        status.pack(anchor="w", pady=(10, 0))

    def _build_header(self) -> None:
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(24, 16))
        header.pack(fill="x")

        text_frame = ttk.Frame(header, style="Header.TFrame")
        text_frame.pack(side="left")

        ttk.Label(text_frame, text="Word's Quest", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            text_frame,
            text="A little photo dictionary - look up a word, see its meaning and picture.",
            style="Subheader.TLabel",
        ).pack(anchor="w")

        if self.logo_path and os.path.exists(self.logo_path) and PIL_AVAILABLE:
            try:
                img = Image.open(self.logo_path)
                img.thumbnail((48, 48))
                self._logo_ref = ImageTk.PhotoImage(img)
                ttk.Label(header, image=self._logo_ref, background=COLOR_HEADER).pack(side="right")
            except Exception:
                pass

    def _status_text(self) -> str:
        return f"{self.dictionary.word_count()} words in the dictionary"

    def refresh_status(self) -> None:
        self.status_var.set(self._status_text())


class LookupTab(ttk.Frame):
    """Search box + definition + photo, the core feature of the app."""

    def __init__(self, parent: ttk.Notebook, app: WordsQuestApp):
        super().__init__(parent, style="App.TFrame", padding=(0, 16, 0, 0))
        self.app = app

        search_row = ttk.Frame(self, style="App.TFrame")
        search_row.pack(fill="x", pady=(0, 16))

        self.search_var = tk.StringVar()
        entry = ttk.Entry(search_row, textvariable=self.search_var, style="Search.TEntry")
        entry.pack(side="left", fill="x", expand=True, ipady=2)
        entry.bind("<Return>", lambda _event: self.search())
        entry.focus_set()

        ttk.Button(search_row, text="Search", style="Accent.TButton", command=self.search).pack(
            side="left", padx=(10, 0)
        )

        content = ttk.Frame(self, style="App.TFrame")
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=0)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        # Photo card
        photo_card = ttk.Frame(content, style="Card.TFrame", padding=16)
        photo_card.grid(row=0, column=0, sticky="ns", padx=(0, 16))

        self.image_label = tk.Label(
            photo_card,
            width=IMAGE_BOX[0],
            height=IMAGE_BOX[1],
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=(FONT_FAMILY, 10),
            text="A picture will\nappear here",
        )
        self.image_label.pack()

        # Definition card
        def_card = ttk.Frame(content, style="Card.TFrame", padding=20)
        def_card.grid(row=0, column=1, sticky="nsew")
        def_card.columnconfigure(0, weight=1)
        def_card.rowconfigure(2, weight=1)

        self.word_var = tk.StringVar(value="Search for a word")
        ttk.Label(def_card, textvariable=self.word_var, style="WordTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )

        self.hint_var = tk.StringVar(value="Type a word above and press Search or Enter.")
        ttk.Label(def_card, textvariable=self.hint_var, style="MutedCard.TLabel", wraplength=420).grid(
            row=1, column=0, sticky="w", pady=(4, 12)
        )

        self.meaning_text = tk.Text(
            def_card,
            wrap="word",
            font=(FONT_FAMILY, 12),
            relief="flat",
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
            highlightthickness=0,
            state="disabled",
            padx=2,
            pady=2,
        )
        self.meaning_text.grid(row=2, column=0, sticky="nsew")

        self._set_placeholder_image()

    def _set_meaning(self, text: str, is_error: bool = False) -> None:
        self.meaning_text.configure(state="normal", fg=COLOR_ERROR if is_error else COLOR_TEXT)
        self.meaning_text.delete("1.0", tk.END)
        self.meaning_text.insert("1.0", text)
        self.meaning_text.configure(state="disabled")

    def _set_placeholder_image(self) -> None:
        self.image_label.configure(image="", text="A picture will\nappear here")
        self.app._photo_ref = None

    def _show_image(self, path: str) -> None:
        if not PIL_AVAILABLE:
            self.image_label.configure(image="", text="Install Pillow to\nview images")
            return
        try:
            img = Image.open(path)
            img = img.convert("RGB")
            img.thumbnail(IMAGE_BOX, Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.image_label.configure(image=photo, text="")
            self.app._photo_ref = photo  # prevent garbage collection
        except Exception:
            self.image_label.configure(image="", text="Couldn't load\nthe image")

    def search(self) -> None:
        word = self.search_var.get().strip()
        if not word:
            self.word_var.set("Search for a word")
            self.hint_var.set("Type a word above and press Search or Enter.")
            self._set_meaning("")
            self._set_placeholder_image()
            return

        entry = self.app.dictionary.lookup(word)
        image_path = self.app.dictionary.image_path(word)

        if entry is None:
            self.word_var.set(word)
            self.hint_var.set("")
            self._set_meaning(f'"{word}" was not found in the dictionary.', is_error=True)
        else:
            self.word_var.set(entry.word)
            self.hint_var.set("Definition")
            self._set_meaning(entry.meaning)

        if image_path:
            self._show_image(image_path)
        else:
            self._set_placeholder_image()
            if entry is not None:
                self.image_label.configure(text="No picture\navailable")


class AddWordTab(ttk.Frame):
    """Simple form for appending new word/meaning pairs to the CSV."""

    def __init__(self, parent: ttk.Notebook, app: WordsQuestApp):
        super().__init__(parent, style="App.TFrame", padding=(0, 16, 0, 0))
        self.app = app

        card = ttk.Frame(self, style="Card.TFrame", padding=24)
        card.pack(fill="both", expand=True)
        card.columnconfigure(0, weight=1)

        ttk.Label(card, text="Add a new word", style="WordTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            card,
            text="This is saved straight to the dictionary file so it shows up in Look Up right away.",
            style="MutedCard.TLabel",
            wraplength=500,
        ).grid(row=1, column=0, sticky="w", pady=(4, 16))

        ttk.Label(card, text="Word", style="CardBody.TLabel").grid(row=2, column=0, sticky="w")
        self.word_var = tk.StringVar()
        ttk.Entry(card, textvariable=self.word_var, style="Search.TEntry").grid(
            row=3, column=0, sticky="ew", pady=(4, 14), ipady=2
        )

        ttk.Label(card, text="Meaning", style="CardBody.TLabel").grid(row=4, column=0, sticky="w")
        self.meaning_text = tk.Text(
            card,
            height=8,
            wrap="word",
            font=(FONT_FAMILY, 11),
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
        )
        self.meaning_text.grid(row=5, column=0, sticky="ew", pady=(4, 16))

        button_row = ttk.Frame(card, style="Card.TFrame")
        button_row.grid(row=6, column=0, sticky="w")
        ttk.Button(button_row, text="Add Word", style="Accent.TButton", command=self.add_word).pack(
            side="left"
        )
        ttk.Button(button_row, text="Clear", style="Ghost.TButton", command=self.clear).pack(
            side="left", padx=(10, 0)
        )

        self.feedback_var = tk.StringVar(value="")
        self.feedback_label = ttk.Label(card, textvariable=self.feedback_var, style="CardBody.TLabel")
        self.feedback_label.grid(row=7, column=0, sticky="w", pady=(12, 0))

    def clear(self) -> None:
        self.word_var.set("")
        self.meaning_text.delete("1.0", tk.END)
        self.feedback_var.set("")

    def add_word(self) -> None:
        word = self.word_var.get().strip()
        meaning = self.meaning_text.get("1.0", tk.END).strip()

        if not word or not meaning:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set("Please fill in both the word and its meaning.")
            return

        try:
            self.app.dictionary.add_word(word, meaning)
        except ValueError as exc:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set(str(exc))
            return

        self.feedback_label.configure(style="CardBody.TLabel")
        self.feedback_var.set(f'"{word}" was added to the dictionary.')
        self.app.refresh_status()
        self.clear()
