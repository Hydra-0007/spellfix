"""End-to-end-ish tests for the keyboard engine WITHOUT real pynput.

pynput can't even import without an X server / Windows, so we inject a fake
``pynput`` that models the focused text field as a list of characters. User
keystrokes are pushed into that field (as the OS would) and then handed to the
listener; the fake Controller edits the SAME field when the listener injects
backspaces / text. That lets us verify the tricky "delete the word + the
terminator, then retype" logic actually lands the right final text.
"""

import sys
import types

import pytest

# ---------------------------------------------------------------------------
# Build and install a fake `pynput` BEFORE importing the listener module.
# ---------------------------------------------------------------------------
_fake_pynput = types.ModuleType("pynput")
_fake_kb = types.ModuleType("pynput.keyboard")


class KeyCode:
    def __init__(self, char=None, vk=None):
        self.char = char
        self.vk = vk


class _Key:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"Key.{self.name}"


class _KeyNS:
    pass


Key = _KeyNS()
for _name in [
    "ctrl", "ctrl_l", "ctrl_r", "alt", "alt_l", "alt_r", "alt_gr",
    "cmd", "cmd_l", "cmd_r", "shift", "shift_l", "shift_r",
    "space", "enter", "backspace", "tab", "esc",
    "left", "right", "up", "down", "home", "end",
    "page_up", "page_down", "delete",
]:
    setattr(Key, _name, _Key(_name))


class Controller:
    """Edits the shared 'focused field' exactly like typing into an app."""

    app = []  # the focused text field, shared across the test

    def tap(self, key):
        if key is Key.backspace and Controller.app:
            Controller.app.pop()

    def press(self, key):
        self.tap(key)

    def release(self, key):
        pass

    def type(self, text):
        Controller.app.extend(text)


class Listener:
    def __init__(self, on_press=None, on_release=None, **kw):
        self.on_press = on_press
        self.on_release = on_release

    def start(self):
        pass

    def stop(self):
        pass

    def join(self):
        pass


class GlobalHotKeys:
    def __init__(self, mapping):
        self.mapping = mapping

    def start(self):
        pass

    def stop(self):
        pass


_fake_kb.Key = Key
_fake_kb.KeyCode = KeyCode
_fake_kb.Controller = Controller
_fake_kb.Listener = Listener
_fake_kb.GlobalHotKeys = GlobalHotKeys
_fake_pynput.keyboard = _fake_kb
sys.modules["pynput"] = _fake_pynput
sys.modules["pynput.keyboard"] = _fake_kb

# Now it is safe to import the module under test.
import spellfix.listener as L  # noqa: E402
from spellfix.corrector import Corrector  # noqa: E402


# ---------------------------------------------------------------------------
# Test harness helpers
# ---------------------------------------------------------------------------
def make_listener(**overrides):
    config = {
        "enabled": True,
        "mode": "auto",  # harness defaults to auto; suggest tests override
        "terminators": ".,!?;:",
        "correct_on_enter": False,
        "inject_delay": 0.0,  # no waiting in tests
        "disabled_apps": [],
    }
    config.update(overrides)
    listener = L.SpellFixListener(Corrector(user_words={"kiro"}), config)
    # Record suggestions so suggest-mode tests can assert on them.
    listener._test_suggestions = []
    listener.on_suggestion = lambda o, c: listener._test_suggestions.append((o, c))
    Controller.app = []  # fresh focused field
    return listener


def type_text(listener, text):
    """Simulate a human typing `text` char by char into the focused field."""
    for ch in text:
        if ch == " ":
            Controller.app.append(" ")
            listener._on_press(Key.space)
        elif ch == "\n":
            Controller.app.append("\n")
            listener._on_press(Key.enter)
        else:
            Controller.app.append(ch)
            listener._on_press(KeyCode(char=ch))


def field_text():
    return "".join(Controller.app)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def test_single_word_is_corrected_on_space():
    lst = make_listener()
    type_text(lst, "teh ")
    assert field_text() == "the "


def test_correction_in_a_sentence():
    lst = make_listener()
    type_text(lst, "i wnat to fix my speeling mistak.")
    # 'wnat' is ambiguous (want/what); assert the clearly-correct fixes landed.
    out = field_text()
    assert out.endswith("spelling mistake.")
    assert "speeling" not in out and "mistak." not in out


def test_already_correct_word_untouched():
    lst = make_listener()
    type_text(lst, "the ")
    assert field_text() == "the "


def test_case_preserved_end_to_end():
    lst = make_listener()
    type_text(lst, "Teh ")
    assert field_text() == "The "


def test_punctuation_terminator_triggers_fix():
    lst = make_listener()
    type_text(lst, "mistak.")
    assert field_text() == "mistake."


def test_user_dictionary_word_untouched():
    lst = make_listener()
    type_text(lst, "kiro ")
    assert field_text() == "kiro "


def test_word_with_digits_untouched():
    lst = make_listener()
    type_text(lst, "abc123 ")
    assert field_text() == "abc123 "


def test_disabled_does_nothing():
    lst = make_listener(enabled=False)
    type_text(lst, "teh ")
    assert field_text() == "teh "


def test_pause_toggle():
    lst = make_listener()
    lst.toggle_enabled()           # now paused
    type_text(lst, "teh ")
    assert field_text() == "teh "
    lst.toggle_enabled()           # back on
    type_text(lst, "teh ")
    assert field_text() == "teh the "


def test_enter_does_not_correct_by_default():
    lst = make_listener()
    type_text(lst, "teh\n")
    assert field_text() == "teh\n"


def test_ctrl_shortcut_not_treated_as_typing():
    lst = make_listener()
    # Simulate Ctrl+t (e.g. new tab): must NOT build a word buffer.
    lst._on_press(Key.ctrl)
    lst._on_press(KeyCode(char="t"))
    lst._on_release(Key.ctrl)
    type_text(lst, "eh ")   # only 'eh' typed as a word now
    # 'eh' is too short / left alone -> field unchanged
    assert field_text() == "eh "


def test_undo_reverts_and_protects_word():
    lst = make_listener()
    type_text(lst, "teh ")
    assert field_text() == "the "
    lst.undo_last()
    assert field_text() == "teh "
    # After undo the original is protected, so typing it again is left alone.
    type_text(lst, "teh ")
    assert field_text() == "teh teh "


def test_disabled_app_by_window_title(monkeypatch):
    lst = make_listener(disabled_apps=["notepad"])
    monkeypatch.setattr(L, "_foreground_window_title", lambda: "Untitled - Notepad")
    type_text(lst, "teh ")
    assert field_text() == "teh "


# ---------------------------------------------------------------------------
# Suggest mode: never change the text, just report the right word.
# ---------------------------------------------------------------------------
def test_suggest_mode_leaves_text_unchanged():
    lst = make_listener(mode="suggest")
    type_text(lst, "teh ")
    assert field_text() == "teh "                      # text NOT modified
    assert lst._test_suggestions == [("teh", "the")]   # but we were told


def test_suggest_mode_no_suggestion_for_correct_word():
    lst = make_listener(mode="suggest")
    type_text(lst, "the ")
    assert field_text() == "the "
    assert lst._test_suggestions == []


def test_accept_applies_pending_suggestion():
    lst = make_listener(mode="suggest")
    type_text(lst, "teh ")
    assert field_text() == "teh "        # still untouched before accepting
    lst.accept_suggestion()
    assert field_text() == "the "        # now applied on demand


def test_typing_after_suggestion_cancels_accept():
    lst = make_listener(mode="suggest")
    type_text(lst, "teh ")
    type_text(lst, "x")                  # user moved on to a new word
    lst.accept_suggestion()              # must be a no-op now
    assert field_text() == "teh x"


def test_click_cancels_pending_suggestion():
    lst = make_listener(mode="suggest")
    type_text(lst, "teh ")
    lst._on_click(0, 0, "left", True)    # a click moves the caret elsewhere
    lst.accept_suggestion()
    assert field_text() == "teh "        # nothing applied


def test_set_mode_switches_behaviour(monkeypatch):
    import spellfix.config as C
    monkeypatch.setattr(C, "save_config", lambda cfg: None)  # don't touch disk
    lst = make_listener(mode="suggest")
    assert lst.mode == "suggest"
    lst.set_mode("auto")
    assert lst.mode == "auto"
    type_text(lst, "teh ")
    assert field_text() == "the "        # auto-fix active after switch


# ---------------------------------------------------------------------------
# Pause behaviour
# ---------------------------------------------------------------------------
def test_pause_persists_to_config():
    lst = make_listener(mode="auto")
    lst.set_enabled(False)
    # The choice is written into the config dict that gets saved to disk,
    # so SpellFix is still paused after a restart.
    assert lst.config["enabled"] is False
    lst.set_enabled(True)
    assert lst.config["enabled"] is True


def test_mode_persists_to_config():
    lst = make_listener(mode="suggest")
    lst.set_mode("auto")
    assert lst.config["mode"] == "auto"


def test_pause_clears_pending_suggestion():
    lst = make_listener(mode="suggest")
    type_text(lst, "teh ")
    lst.set_enabled(False)          # pause
    lst.set_enabled(True)           # resume
    lst.accept_suggestion()         # stale suggestion must not apply
    assert field_text() == "teh "
