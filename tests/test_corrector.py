"""Unit tests for the correction logic.

These run anywhere (no keyboard, no GUI). They lock in the behaviour we care
about: real typos get fixed, correct/edge-case input is left untouched, and
case is preserved.
"""

import pytest

from spellfix.corrector import Corrector, CorrectorConfig


@pytest.fixture(scope="module")
def corrector() -> Corrector:
    return Corrector(user_words={"kiro", "hinglish"})


# -- typos that must be fixed to an exact word -----------------------------

@pytest.mark.parametrize(
    "word,expected",
    [
        ("backround", "background"),
        ("speeling", "spelling"),
        ("mistak", "mistake"),
        ("mistaek", "mistake"),
        ("teh", "the"),
        ("recieve", "receive"),
        ("seperate", "separate"),
        ("definately", "definitely"),
        ("becuase", "because"),
        ("accomodate", "accommodate"),
        ("posible", "possible"),
        ("thsi", "this"),
        ("adn", "and"),
    ],
)
def test_known_typos_are_fixed(corrector: Corrector, word: str, expected: str):
    assert corrector.correct(word) == expected


# -- ambiguous typos: we don't assert the exact word, only that we act ------

@pytest.mark.parametrize("word", ["wnat", "wich"])
def test_ambiguous_typos_still_get_corrected(corrector: Corrector, word: str):
    result = corrector.correct(word)
    assert result is not None and result != word


# -- things we must NOT touch ----------------------------------------------

@pytest.mark.parametrize(
    "word",
    [
        "the", "hello", "laptop", "correct",  # already correct
        "a", "ok", "hi",                        # too short
        "abc123", "v2", "h4ck",                 # contains digits
        "kiro", "hinglish",                     # in personal dictionary
        "don't", "i'm",                         # apostrophes are skipped
    ],
)
def test_leaves_word_alone(corrector: Corrector, word: str):
    assert corrector.correct(word) is None


# -- case preservation ------------------------------------------------------

def test_case_is_preserved(corrector: Corrector):
    assert corrector.correct("Teh") == "The"
    assert corrector.correct("TEH") == "THE"
    assert corrector.correct("teh") == "the"


# -- personal dictionary at runtime ----------------------------------------

def test_add_user_word_protects_it():
    c = Corrector()
    # "helllo" would normally be corrected to "hello".
    assert c.correct("helllo") == "hello"
    c.add_user_word("helllo")
    assert c.correct("helllo") is None


# -- confidence thresholds are configurable --------------------------------

def test_min_word_length_threshold():
    strict = Corrector(config=CorrectorConfig(min_word_length=5))
    # "teh" (len 3) is below the threshold, so it is left alone.
    assert strict.correct("teh") is None


def test_is_known(corrector: Corrector):
    assert corrector.is_known("hello") is True
    assert corrector.is_known("kiro") is True       # user word
    assert corrector.is_known("backround") is False
