"""Core spell-correction logic.

This module intentionally has **no OS or GUI dependencies** (no pynput,
no pystray). That means it can be imported and unit-tested anywhere,
including CI and headless sandboxes. All the risky "did we pick the right
word" logic lives here so it can be tested in isolation.
"""

from __future__ import annotations

import importlib.resources as resources
import re
from dataclasses import dataclass, field
from typing import Iterable, Optional, Set

from symspellpy import SymSpell, Verbosity

# A token we are willing to *consider* correcting: ASCII letters only, with
# optional internal apostrophes (e.g. "don't"). Anything containing digits,
# slashes, "@", etc. fails this match and is therefore never touched. That is
# how URLs, emails, file paths and "abc123" are left alone.
_WORD_RE = re.compile(r"^[A-Za-z]+(?:'[A-Za-z]+)*$")

# Bundled with the symspellpy wheel. ~82k words with frequencies.
_DICTIONARY_RESOURCE = "frequency_dictionary_en_82_765.txt"


@dataclass
class CorrectorConfig:
    """Tunable confidence thresholds. Defaults are deliberately conservative:
    we would rather miss a typo than "correct" a word you meant to type."""

    # Largest edit distance SymSpell will search.
    max_edit_distance: int = 2
    # Words shorter than this are never corrected (too short -> too ambiguous).
    min_word_length: int = 3
    # Distance-2 corrections are only allowed for words at least this long.
    # Short words are one tiny slip away from several real words, so we only
    # trust a 2-edit fix when the word is long enough to be unambiguous.
    long_word_length: int = 7
    # Skip words containing an apostrophe (contractions like "im" -> "i'm"
    # are handled poorly by the base dictionary, so we leave them alone).
    skip_apostrophes: bool = True


class Corrector:
    """Decides whether a single word should be replaced, and with what."""

    def __init__(
        self,
        config: Optional[CorrectorConfig] = None,
        user_words: Optional[Iterable[str]] = None,
    ) -> None:
        self.config = config or CorrectorConfig()
        self._user_words: Set[str] = {w.strip().lower() for w in (user_words or []) if w.strip()}

        self._sym = SymSpell(max_dictionary_edit_distance=self.config.max_edit_distance)
        dict_path = resources.files("symspellpy") / _DICTIONARY_RESOURCE
        # load_dictionary wants a filesystem path string.
        with resources.as_file(dict_path) as p:
            loaded = self._sym.load_dictionary(str(p), term_index=0, count_index=1)
        if not loaded:
            raise RuntimeError(f"Could not load frequency dictionary at {dict_path}")

    # -- personal dictionary -------------------------------------------------

    def add_user_word(self, word: str) -> None:
        """Protect a word so it is never auto-corrected (e.g. a name)."""
        w = word.strip().lower()
        if w:
            self._user_words.add(w)

    def is_user_word(self, word: str) -> bool:
        return word.strip().lower() in self._user_words

    # -- the decision --------------------------------------------------------

    def is_known(self, word: str) -> bool:
        """True if we treat the word as already-correct and must not touch it.

        A word is "known" if it is in the user dictionary OR appears verbatim
        in the frequency dictionary.
        """
        lw = word.lower()
        if lw in self._user_words:
            return True
        return bool(self._sym.lookup(lw, Verbosity.TOP, max_edit_distance=0))

    def correct(self, word: str) -> Optional[str]:
        """Return the replacement for ``word``, or ``None`` to leave it as-is.

        ``None`` means "do nothing" — either the word looks correct, is too
        risky to touch, or no confident suggestion exists.
        """
        if not _WORD_RE.match(word):
            return None
        if self.config.skip_apostrophes and "'" in word:
            return None
        if len(word) < self.config.min_word_length:
            return None

        lw = word.lower()
        if lw in self._user_words:
            return None

        suggestions = self._sym.lookup(
            lw, Verbosity.CLOSEST, max_edit_distance=self.config.max_edit_distance
        )
        if not suggestions:
            return None

        best = suggestions[0]

        # Already a real word -> never change it.
        if best.distance == 0:
            return None
        # No actual change after case folding.
        if best.term == lw:
            return None
        # Only trust a 2-edit correction on longer, less ambiguous words.
        if best.distance >= 2 and len(word) < self.config.long_word_length:
            return None

        return _match_case(word, best.term)


def _match_case(source: str, target: str) -> str:
    """Make ``target`` follow the capitalisation style of ``source``."""
    if source.isupper() and len(source) > 1:
        return target.upper()
    if source[:1].isupper():
        return target[:1].upper() + target[1:]
    return target
