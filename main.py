"""Entry point for Word's Quest, a small photo dictionary desktop app.

Run with:

    python main.py

Looks up a word in data/dictionary.csv, shows its meaning, and displays a
matching illustration from assets/images/ when one is available.
"""

import os
import tkinter as tk

from photo_dictionary.ui import WordsQuestApp

import utils.transport
import utils.session
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "dictionary.csv")
IMAGES_DIR = os.path.join(BASE_DIR, "assets", "images")
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo.jpg")


def main() -> None:
    root = tk.Tk()
    WordsQuestApp(root, csv_path=CSV_PATH, images_dir=IMAGES_DIR, logo_path=LOGO_PATH)
    root.mainloop()


if __name__ == "__main__":
    main()
