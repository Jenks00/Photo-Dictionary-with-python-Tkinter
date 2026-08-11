"""Loading, searching, and updating the local word dictionary and image assets.

The original dictionary.csv was written with the csv module in a way that left
stray newlines and carriage returns inside the quoted fields (e.g. the word
"a" was actually stored as "a\\n"). Everything here normalizes that whitespace
on the way in and out so lookups behave predictably.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from typing import Dict, Optional

CSV_HEADER = ["name", "meaning"]


@dataclass
class WordEntry:
    word: str
    meaning: str


class Dictionary:
    """In-memory view of the CSV word list, backed by a file on disk."""

    def __init__(self, csv_path: str, images_dir: str):
        self.csv_path = csv_path
        self.images_dir = images_dir
        self._entries: Dict[str, WordEntry] = {}
        self._image_index: Dict[str, str] = {}
        self.reload()

    # -- loading -----------------------------------------------------
    def reload(self) -> None:
        self._entries = self._load_csv(self.csv_path)
        self._image_index = self._index_images(self.images_dir)

    @staticmethod
    def _normalize(text: str) -> str:
        return " ".join(text.split()).strip()

    def _load_csv(self, path: str) -> Dict[str, WordEntry]:
        entries: Dict[str, WordEntry] = {}
        if not os.path.exists(path):
            return entries

        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            return entries

        # Skip a header row if present, otherwise treat every row as data.
        start = 1 if [c.strip().lower() for c in rows[0][:2]] == CSV_HEADER else 0

        for row in rows[start:]:
            if len(row) < 2:
                continue
            word = self._normalize(row[0])
            meaning = self._normalize(row[1])
            if not word:
                continue
            entries[word.lower()] = WordEntry(word=word, meaning=meaning)

        return entries

    def _index_images(self, images_dir: str) -> Dict[str, str]:
        index: Dict[str, str] = {}
        if not os.path.isdir(images_dir):
            return index
        for filename in os.listdir(images_dir):
            name, ext = os.path.splitext(filename)
            if ext.lower() not in (".jpg", ".jpeg", ".png", ".gif", ".bmp"):
                continue
            index[name.lower()] = os.path.join(images_dir, filename)
        return index

    # -- lookups -------------------------------------------------------
    def lookup(self, word: str) -> Optional[WordEntry]:
        key = self._normalize(word).lower()
        if not key:
            return None
        return self._entries.get(key)

    def image_path(self, word: str) -> Optional[str]:
        key = self._normalize(word).lower()
        return self._image_index.get(key)

    def word_count(self) -> int:
        return len(self._entries)

    def all_words(self):
        return sorted(entry.word for entry in self._entries.values())

    # -- mutation --------------------------------------------------------
    def add_word(self, word: str, meaning: str) -> None:
        word = self._normalize(word)
        meaning = self._normalize(meaning)
        if not word or not meaning:
            raise ValueError("Both a word and a meaning are required.")

        key = word.lower()
        is_new_file = not os.path.exists(self.csv_path) or os.path.getsize(self.csv_path) == 0

        os.makedirs(os.path.dirname(self.csv_path) or ".", exist_ok=True)
        with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if is_new_file:
                writer.writerow(CSV_HEADER)
            writer.writerow([word, meaning])

        self._entries[key] = WordEntry(word=word, meaning=meaning)
