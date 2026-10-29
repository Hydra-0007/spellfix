"""Configuration and the personal dictionary.

Everything the user can tweak lives in a small JSON file, and their protected
words live in a plain text file (one word per line). Both are stored in the
per-user app-data folder so they survive reinstalls and app rebuilds.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Set

APP_NAME = "SpellFix"

# Default settings. Kept conservative and well-commented so the generated
# config.json is self-explanatory when a user opens it.
DEFAULT_CONFIG: Dict = {
    # Master on/off. The tray icon toggles this at runtime.
    "enabled": True,
    # How corrections are delivered:
    #   "suggest" -> leave your text alone, just notify you of the right word
    #                (apply it with the accept hotkey if you want). Default.
    #   "auto"    -> replace the typo automatically as you type.
    # Switch any time from the tray menu.
    "mode": "suggest",
    # Characters that, when typed, trigger a check of the word just finished.
    # Space is always a terminator in addition to these.
    "terminators": ".,!?;:",
    # Correct when Enter is pressed? Off by default: in chat apps Enter often
    # sends the message before we could fix anything, which feels broken.
    "correct_on_enter": False,
    # Seconds to wait before rewriting, so the terminator key lands first.
    # If corrections ever eat a neighbouring character, raise this a little.
    "inject_delay": 0.02,
    # If the foreground window title contains any of these (case-insensitive),
    # correction is paused for that app. Great for games, terminals, IDEs.
    "disabled_apps": [],
    # Global hotkeys (pynput syntax).
    "hotkey_toggle": "<ctrl>+<alt>+p",   # pause / resume
    "hotkey_undo": "<ctrl>+<alt>+z",     # undo the last auto-fix
    # Accept the current suggestion (suggest mode). A function-key combo is
    # used on purpose: it never inserts a character or moves the caret, so the
    # fix lands exactly where your word is.
    "hotkey_accept": "<ctrl>+<alt>+<f8>",
    # Confidence thresholds (see CorrectorConfig for meaning).
    "min_word_length": 3,
    "long_word_length": 7,
    "max_edit_distance": 2,
    # Show a tray notification each time a word is corrected.
    "notify_on_correct": False,
}


def get_config_dir() -> Path:
    """Return the per-user config directory, creating it if needed."""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = str(Path.home() / "Library" / "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_file() -> Path:
    return get_config_dir() / "config.json"


def user_dict_file() -> Path:
    return get_config_dir() / "user_dictionary.txt"


def load_config() -> Dict:
    """Load config.json, filling in any missing keys from the defaults."""
    cfg = dict(DEFAULT_CONFIG)
    path = config_file()
    if path.is_file():
        try:
            with path.open("r", encoding="utf-8") as fh:
                cfg.update(json.load(fh))
        except (json.JSONDecodeError, OSError):
            # A corrupt config should never stop the app from starting.
            pass
    else:
        save_config(cfg)
    return cfg


def save_config(cfg: Dict) -> None:
    try:
        with config_file().open("w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
    except OSError:
        pass


def load_user_words() -> Set[str]:
    """Read the personal dictionary (one word per line; '#' starts a comment)."""
    path = user_dict_file()
    words: Set[str] = set()
    if path.is_file():
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    words.add(line.lower())
        except OSError:
            pass
    else:
        # Seed with a friendly header so users know what the file is for.
        try:
            path.write_text(
                "# SpellFix personal dictionary\n"
                "# One word per line. Words here are never auto-corrected.\n",
                encoding="utf-8",
            )
        except OSError:
            pass
    return words


def add_user_word(word: str) -> None:
    """Append a word to the personal dictionary file (deduplicated)."""
    word = word.strip().lower()
    if not word:
        return
    if word in load_user_words():
        return
    try:
        with user_dict_file().open("a", encoding="utf-8") as fh:
            fh.write(word + "\n")
    except OSError:
        pass


def disabled_apps_list(cfg: Dict) -> List[str]:
    value = cfg.get("disabled_apps") or []
    return [str(v) for v in value if str(v).strip()]
