"""ttk-based user interface for Word's Quest."""

from __future__ import annotations

import io
import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:  # pragma: no cover - Pillow is a required dependency,
    PIL_AVAILABLE = False  # but we degrade gracefully instead of crashing.

from .data import Dictionary, WordExistsError
from .online import OnlineLookupError, PEXELS_API_KEY, fetch_definition, fetch_image_bytes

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


def ask_three_way(parent: tk.Misc, title: str, message: str, options: list[tuple[str, str]]) -> str | None:
    """Show a modal dialog with up to three custom buttons, return the chosen key (or None)."""
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.configure(bg=COLOR_CARD)
    dialog.resizable(False, False)
    dialog.transient(parent.winfo_toplevel())
    dialog.grab_set()

    result: list[str | None] = [None]

    ttk.Label(
        dialog, text=message, style="CardBody.TLabel", wraplength=340, justify="left", padding=(20, 20, 20, 10)
    ).pack()

    button_row = ttk.Frame(dialog, style="Card.TFrame", padding=(20, 0, 20, 20))
    button_row.pack(fill="x")

    def choose(key: str) -> None:
        result[0] = key
        dialog.destroy()

    for i, (key, label) in enumerate(options):
        style = "Accent.TButton" if i == 0 else "Ghost.TButton"
        ttk.Button(button_row, text=label, style=style, command=lambda k=key: choose(k)).pack(
            side="left", padx=(0 if i == 0 else 8, 0)
        )

    dialog.protocol("WM_DELETE_WINDOW", lambda: choose(None))
    dialog.update_idletasks()
    parent_top = parent.winfo_toplevel()
    x = parent_top.winfo_rootx() + (parent_top.winfo_width() - dialog.winfo_width()) // 2
    y = parent_top.winfo_rooty() + (parent_top.winfo_height() - dialog.winfo_height()) // 3
    dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    dialog.wait_window()
    return result[0]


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

        self.notebook = notebook

        self.lookup_tab = LookupTab(notebook, self)
        notebook.add(self.lookup_tab, text="Look Up a Word")

        self.add_word_tab = AddWordTab(notebook, self)
        notebook.add(self.add_word_tab, text="Add a Word")

        self.browse_tab = BrowseTab(notebook, self)
        notebook.add(self.browse_tab, text="Browse All Words")

        self.status_var = tk.StringVar(value=self._status_text())
        status = ttk.Label(body, textvariable=self.status_var, style="Status.TLabel")
        status.pack(anchor="w", pady=(10, 0))

        self.root.bind("<Control-f>", lambda _event: self.go_to_lookup(focus=True))

    def go_to_lookup(self, word: str | None = None, focus: bool = False) -> None:
        self.notebook.select(self.lookup_tab)
        if word is not None:
            self.lookup_tab.load_word(word)
        if focus:
            self.lookup_tab.focus_search()

    def go_to_add(self, word: str = "") -> None:
        self.notebook.select(self.add_word_tab)
        self.add_word_tab.prefill(word)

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
        if hasattr(self, "browse_tab"):
            self.browse_tab.refresh()


class LookupTab(ttk.Frame):
    """Search box + definition + photo, the core feature of the app."""

    def __init__(self, parent: ttk.Notebook, app: WordsQuestApp):
        super().__init__(parent, style="App.TFrame", padding=(0, 16, 0, 0))
        self.app = app

        search_row = ttk.Frame(self, style="App.TFrame")
        search_row.pack(fill="x", pady=(0, 16))

        entry_wrap = ttk.Frame(search_row, style="App.TFrame")
        entry_wrap.pack(side="left", fill="x", expand=True)

        self.search_var = tk.StringVar()
        self.entry = ttk.Entry(entry_wrap, textvariable=self.search_var, style="Search.TEntry")
        self.entry.pack(fill="x", ipady=2)
        self.entry.bind("<Return>", lambda _event: self._on_return())
        self.entry.bind("<Escape>", lambda _event: self._clear())
        self.entry.bind("<KeyRelease>", self._on_key_release)
        self.entry.bind("<Down>", self._focus_suggestions)
        self.entry.bind("<FocusOut>", lambda _event: self.after(150, self._hide_suggestions))
        self.entry.focus_set()

        self.suggestions_box = tk.Listbox(
            entry_wrap,
            font=(FONT_FAMILY, 10),
            height=6,
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            activestyle="none",
        )
        self.suggestions_box.bind("<<ListboxSelect>>", self._on_suggestion_pick)
        self.suggestions_box.bind("<Return>", self._on_suggestion_pick)
        self._suggestions_visible = False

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

        # A plain tk.Label's width/height are in character/line units unless an
        # image is set, which makes the placeholder text balloon to a huge box.
        # Fixing the outer frame's pixel size and disabling propagation keeps
        # the box the same size whether it's showing text or a photo.
        image_frame = tk.Frame(photo_card, width=IMAGE_BOX[0], height=IMAGE_BOX[1], bg=COLOR_CARD)
        image_frame.pack_propagate(False)
        image_frame.pack()

        self.image_label = tk.Label(
            image_frame,
            bg=COLOR_CARD,
            fg=COLOR_MUTED,
            font=(FONT_FAMILY, 10),
            text="A picture will\nappear here",
        )
        self.image_label.pack(fill="both", expand=True)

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

        meaning_frame = ttk.Frame(def_card, style="Card.TFrame")
        meaning_frame.grid(row=2, column=0, sticky="nsew")
        meaning_frame.columnconfigure(0, weight=1)
        meaning_frame.rowconfigure(0, weight=1)

        self.meaning_text = tk.Text(
            meaning_frame,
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
        self.meaning_text.grid(row=0, column=0, sticky="nsew")

        meaning_scroll = ttk.Scrollbar(meaning_frame, orient="vertical", command=self.meaning_text.yview)
        meaning_scroll.grid(row=0, column=1, sticky="ns")
        self.meaning_text.configure(yscrollcommand=meaning_scroll.set)

        self._set_placeholder_image()

    def focus_search(self) -> None:
        self.entry.focus_set()
        self.entry.selection_range(0, tk.END)

    def _clear(self) -> None:
        self.search_var.set("")
        self._hide_suggestions()

    def _on_return(self) -> None:
        self._hide_suggestions()
        self.search()

    def _on_key_release(self, event: tk.Event) -> None:
        if event.keysym in ("Return", "Escape", "Down", "Up"):
            return
        text = self.search_var.get().strip()
        if not text:
            self._hide_suggestions()
            return
        matches = self.app.dictionary.words_starting_with(text)
        matches = [m for m in matches if m.lower() != text.lower()]
        if matches:
            self._show_suggestions(matches)
        else:
            self._hide_suggestions()

    def _show_suggestions(self, words) -> None:
        self.suggestions_box.delete(0, tk.END)
        for word in words:
            self.suggestions_box.insert(tk.END, word)
        if not self._suggestions_visible:
            self.suggestions_box.pack(fill="x", pady=(2, 0))
            self._suggestions_visible = True

    def _hide_suggestions(self) -> None:
        if self._suggestions_visible:
            self.suggestions_box.pack_forget()
            self._suggestions_visible = False

    def _focus_suggestions(self, _event=None) -> None:
        if self._suggestions_visible and self.suggestions_box.size():
            self.suggestions_box.focus_set()
            self.suggestions_box.selection_set(0)

    def _on_suggestion_pick(self, _event=None) -> None:
        selection = self.suggestions_box.curselection()
        if not selection:
            return
        word = self.suggestions_box.get(selection[0])
        self.search_var.set(word)
        self._hide_suggestions()
        self.entry.focus_set()
        self.search()

    def load_word(self, word: str) -> None:
        self.search_var.set(word)
        self._hide_suggestions()
        self.search()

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

        if entry is None:
            self.word_var.set(word)
            suggestions = self.app.dictionary.suggest(word)
            if suggestions:
                self.hint_var.set("Did you mean: " + ", ".join(suggestions) + "?")
            else:
                self.hint_var.set("")
            self._set_meaning(f'"{word}" was not found in the dictionary.', is_error=True)
            self._set_placeholder_image()
            self._offer_to_add(word)
            return

        image_path = self.app.dictionary.image_path(word)
        self.word_var.set(entry.word)
        self.hint_var.set("Definition")
        self._set_meaning(entry.meaning)

        if image_path:
            self._show_image(image_path)
        else:
            self._set_placeholder_image()
            self.image_label.configure(text="No picture\navailable")

    def _offer_to_add(self, word: str) -> None:
        choice = ask_three_way(
            self,
            "Word not found",
            f'"{word}" was not found in the dictionary.\n\nWould you like to add it?',
            [("online", "Look It Up Online"), ("manual", "Add Manually"), ("cancel", "Cancel")],
        )
        if choice == "online":
            self.app.go_to_add(word)
            self.app.add_word_tab.lookup_online()
        elif choice == "manual":
            self.app.go_to_add(word)


class AddWordTab(ttk.Frame):
    """Simple form for appending new word/meaning pairs to the CSV."""

    def __init__(self, parent: ttk.Notebook, app: WordsQuestApp):
        super().__init__(parent, style="App.TFrame", padding=(0, 16, 0, 0))
        self.app = app
        self._fetched_image_bytes: bytes | None = None
        self._fetched_image_word: str | None = None
        self._lookup_in_progress = False

        card = ttk.Frame(self, style="Card.TFrame", padding=24)
        card.pack(fill="both", expand=True)
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=0)

        ttk.Label(card, text="Add a new word", style="WordTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(
            card,
            text="Saved straight to the dictionary file, or fetch a definition and photo automatically.",
            style="MutedCard.TLabel",
            wraplength=500,
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 16))

        word_row = ttk.Frame(card, style="Card.TFrame")
        word_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Label(word_row, text="Word", style="CardBody.TLabel").pack(side="left")

        word_entry_row = ttk.Frame(card, style="Card.TFrame")
        word_entry_row.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 14))
        word_entry_row.columnconfigure(0, weight=1)
        self.word_var = tk.StringVar()
        ttk.Entry(word_entry_row, textvariable=self.word_var, style="Search.TEntry").grid(
            row=0, column=0, sticky="ew", ipady=2
        )
        self.lookup_button = ttk.Button(
            word_entry_row, text="Look Up Online", style="Secondary.TButton", command=self.lookup_online
        )
        self.lookup_button.grid(row=0, column=1, padx=(10, 0))

        form_col = ttk.Frame(card, style="Card.TFrame")
        form_col.grid(row=4, column=0, sticky="nsew")
        form_col.columnconfigure(0, weight=1)
        card.rowconfigure(4, weight=1)

        ttk.Label(form_col, text="Meaning", style="CardBody.TLabel").grid(row=0, column=0, sticky="w")
        meaning_frame = ttk.Frame(form_col, style="Card.TFrame")
        meaning_frame.grid(row=1, column=0, sticky="nsew", pady=(4, 16))
        meaning_frame.columnconfigure(0, weight=1)
        meaning_frame.rowconfigure(0, weight=1)
        form_col.rowconfigure(1, weight=1)

        self.meaning_text = tk.Text(
            meaning_frame,
            height=8,
            wrap="word",
            font=(FONT_FAMILY, 11),
            relief="solid",
            borderwidth=1,
            highlightthickness=0,
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
        )
        self.meaning_text.grid(row=0, column=0, sticky="nsew")

        meaning_scroll = ttk.Scrollbar(meaning_frame, orient="vertical", command=self.meaning_text.yview)
        meaning_scroll.grid(row=0, column=1, sticky="ns")
        self.meaning_text.configure(yscrollcommand=meaning_scroll.set)

        button_row = ttk.Frame(form_col, style="Card.TFrame")
        button_row.grid(row=2, column=0, sticky="w")
        ttk.Button(button_row, text="Add Word", style="Accent.TButton", command=self.add_word).pack(
            side="left"
        )
        ttk.Button(button_row, text="Clear", style="Ghost.TButton", command=self.clear).pack(
            side="left", padx=(10, 0)
        )

        self.feedback_var = tk.StringVar(value="")
        self.feedback_label = ttk.Label(
            form_col, textvariable=self.feedback_var, style="CardBody.TLabel", wraplength=440
        )
        self.feedback_label.grid(row=3, column=0, sticky="w", pady=(12, 0))

        image_frame = tk.Frame(card, width=160, height=160, bg=COLOR_BG)
        image_frame.grid(row=4, column=1, sticky="n", padx=(16, 0))
        image_frame.pack_propagate(False)

        self.image_preview = tk.Label(
            image_frame,
            bg=COLOR_BG,
            fg=COLOR_MUTED,
            font=(FONT_FAMILY, 9),
            text="No photo fetched\nyet",
        )
        self.image_preview.pack(fill="both", expand=True)

    def clear(self) -> None:
        self.word_var.set("")
        self.meaning_text.delete("1.0", tk.END)
        self.feedback_var.set("")
        self._clear_image_preview()

    def prefill(self, word: str) -> None:
        self.clear()
        self.word_var.set(word)
        self.meaning_text.focus_set()

    def _clear_image_preview(self) -> None:
        self._fetched_image_bytes = None
        self._fetched_image_word = None
        self.image_preview.configure(image="", text="No photo fetched\nyet")
        self.image_preview.image = None

    def lookup_online(self) -> None:
        word = self.word_var.get().strip()
        if not word:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set("Type a word first, then look it up online.")
            return
        if self._lookup_in_progress:
            return

        self._lookup_in_progress = True
        self.lookup_button.configure(state="disabled", text="Looking up...")
        self.feedback_label.configure(style="CardBody.TLabel")
        self.feedback_var.set(f'Looking up "{word}" online...')

        def worker() -> None:
            definition_error = None
            image_error = None
            definition = None
            image_bytes = None
            try:
                definition = fetch_definition(word)
            except OnlineLookupError as exc:
                definition_error = str(exc)
            try:
                image_bytes = fetch_image_bytes(word)
            except OnlineLookupError as exc:
                image_error = str(exc)

            self.after(0, lambda: self._on_lookup_done(word, definition, definition_error, image_bytes, image_error))

        threading.Thread(target=worker, daemon=True).start()

    def _on_lookup_done(
        self,
        word: str,
        definition: str | None,
        definition_error: str | None,
        image_bytes: bytes | None,
        image_error: str | None,
    ) -> None:
        self._lookup_in_progress = False
        self.lookup_button.configure(state="normal", text="Look Up Online")

        if definition:
            self.meaning_text.delete("1.0", tk.END)
            self.meaning_text.insert("1.0", definition)

        if image_bytes:
            self._fetched_image_bytes = image_bytes
            self._fetched_image_word = word.lower()
            self._show_image_preview(image_bytes)
        else:
            self._clear_image_preview()

        if definition_error and image_error:
            self.feedback_label.configure(style="Error.TLabel")
            if definition_error == image_error:
                self.feedback_var.set(definition_error)
            else:
                self.feedback_var.set(f"{definition_error} Also: {image_error}")
        elif definition_error:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set(definition_error)
        elif image_error:
            self.feedback_label.configure(style="CardBody.TLabel")
            self.feedback_var.set(f"Got a definition, but no photo: {image_error}")
        else:
            self.feedback_label.configure(style="CardBody.TLabel")
            self.feedback_var.set(f'Found a definition and photo for "{word}". Review, then click Add Word.')

    def _show_image_preview(self, image_bytes: bytes) -> None:
        if not PIL_AVAILABLE:
            self.image_preview.configure(image="", text="Install Pillow to\nview images")
            return
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            img.thumbnail((160, 160), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.image_preview.configure(image=photo, text="")
            self.image_preview.image = photo  # prevent garbage collection
        except Exception:
            self.image_preview.configure(image="", text="Couldn't load\nthe photo")

    def add_word(self) -> None:
        word = self.word_var.get().strip()
        meaning = self.meaning_text.get("1.0", tk.END).strip()

        if not word or not meaning:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set("Please fill in both the word and its meaning.")
            return

        try:
            self.app.dictionary.add_word(word, meaning)
        except WordExistsError:
            should_overwrite = messagebox.askyesno(
                "Word already exists",
                f'"{word}" is already in the dictionary.\n\nReplace its meaning with this one?',
                parent=self,
            )
            if not should_overwrite:
                self.feedback_label.configure(style="CardBody.TLabel")
                self.feedback_var.set("No changes made.")
                return
            self.app.dictionary.add_word(word, meaning, overwrite=True)
            self._save_fetched_image_if_any(word)
            self.feedback_label.configure(style="CardBody.TLabel")
            self.feedback_var.set(f'"{word}" was updated in the dictionary.')
            self.app.refresh_status()
            self.clear()
            return
        except ValueError as exc:
            self.feedback_label.configure(style="Error.TLabel")
            self.feedback_var.set(str(exc))
            return

        self._save_fetched_image_if_any(word)
        self.feedback_label.configure(style="CardBody.TLabel")
        self.feedback_var.set(f'"{word}" was added to the dictionary.')
        self.app.refresh_status()
        self.clear()

    def _save_fetched_image_if_any(self, word: str) -> None:
        if self._fetched_image_bytes and self._fetched_image_word == word.lower():
            try:
                self.app.dictionary.save_image(word, self._fetched_image_bytes)
            except OSError:
                pass


class BrowseTab(ttk.Frame):
    """Scrollable, filterable list of every word in the dictionary."""

    def __init__(self, parent: ttk.Notebook, app: WordsQuestApp):
        super().__init__(parent, style="App.TFrame", padding=(0, 16, 0, 0))
        self.app = app

        filter_row = ttk.Frame(self, style="App.TFrame")
        filter_row.pack(fill="x", pady=(0, 12))

        self.filter_var = tk.StringVar()
        filter_entry = ttk.Entry(filter_row, textvariable=self.filter_var, style="Search.TEntry")
        filter_entry.pack(side="left", fill="x", expand=True, ipady=2)
        filter_entry.bind("<KeyRelease>", lambda _event: self.refresh())

        self.count_var = tk.StringVar()
        ttk.Label(filter_row, textvariable=self.count_var, style="Body.TLabel").pack(
            side="left", padx=(10, 0)
        )

        list_card = ttk.Frame(self, style="Card.TFrame", padding=4)
        list_card.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(list_card, orient="vertical")
        self.listbox = tk.Listbox(
            list_card,
            font=(FONT_FAMILY, 11),
            relief="flat",
            highlightthickness=0,
            bg=COLOR_CARD,
            fg=COLOR_TEXT,
            selectbackground=COLOR_ACCENT,
            selectforeground="white",
            yscrollcommand=scrollbar.set,
        )
        scrollbar.configure(command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<Double-Button-1>", self._on_pick)
        self.listbox.bind("<Return>", self._on_pick)

        self.refresh()

    def refresh(self) -> None:
        filter_text = self.filter_var.get().strip().lower()
        words = self.app.dictionary.all_words()
        if filter_text:
            words = [w for w in words if filter_text in w.lower()]

        self.listbox.delete(0, tk.END)
        for word in words:
            self.listbox.insert(tk.END, word)

        total = self.app.dictionary.word_count()
        self.count_var.set(f"{len(words)} of {total} words" if filter_text else f"{total} words")

    def _on_pick(self, _event=None) -> None:
        selection = self.listbox.curselection()
        if not selection:
            return
        word = self.listbox.get(selection[0])
        self.app.go_to_lookup(word=word)
