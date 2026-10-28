"""The keyboard engine.

Watches what you type (without blocking it), keeps track of the word you are
currently typing, and when you finish a word with space or punctuation it asks
the Corrector whether to rewrite it. Rewriting is done by sending backspaces
and re-typing via a controller.

Design notes / why it is built this way:

* The listener is **non-suppressing**: it observes keys, it does not swallow
  them. That keeps normal typing 100% intact even if this code has a bug.
* Corrections are applied by a separate controller. The keys we inject would
  themselves be seen by the listener, so an ``_injecting`` guard ignores them.
* A tiny delay before rewriting lets the terminator character (the space you
  just pressed) actually land in the target app, avoiding an off-by-one.
* Hotkeys are handled by a separate ``GlobalHotKeys`` listener so the typing
  logic stays simple.
"""

from __future__ import annotations

import sys
import threading
import time
from typing import Callable, Dict, List, Optional

from pynput import keyboard

from .corrector import Corrector


def _foreground_window_title() -> str:
    """Best-effort title of the focused window (Windows only). Empty on error."""
    if not sys.platform.startswith("win"):
        return ""
    try:
        import ctypes

        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value or ""
    except Exception:
        return ""


class SpellFixListener:
    """Owns the keyboard hook and the correction loop."""

    def __init__(
        self,
        corrector: Corrector,
        config: Dict,
        on_state_change: Optional[Callable[[bool], None]] = None,
        on_correction: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self.corrector = corrector
        self.config = config
        self.on_state_change = on_state_change
        self.on_correction = on_correction

        self._enabled: bool = bool(config.get("enabled", True))
        self._terminators = set(config.get("terminators", ".,!?;:"))
        self._correct_on_enter = bool(config.get("correct_on_enter", False))
        self._inject_delay = float(config.get("inject_delay", 0.02))

        self._buffer: List[str] = []
        self._injecting = False
        self._lock = threading.Lock()

        # Modifier state so we can ignore shortcuts (Ctrl+C etc.).
        self._ctrl = False
        self._alt = False
        self._cmd = False

        # (original, corrected, terminator) for the most recent fix, or None.
        self._last_correction: Optional[tuple] = None

        self._controller = keyboard.Controller()
        self._listener: Optional[keyboard.Listener] = None
        self._hotkeys: Optional[keyboard.GlobalHotKeys] = None

    # -- lifecycle -----------------------------------------------------------

    def start(self) -> None:
        self._listener = keyboard.Listener(
            on_press=self._on_press, on_release=self._on_release
        )
        self._listener.start()

        hotkeys = {}
        toggle = self.config.get("hotkey_toggle")
        undo = self.config.get("hotkey_undo")
        if toggle:
            hotkeys[toggle] = self.toggle_enabled
        if undo:
            hotkeys[undo] = self.undo_last
        if hotkeys:
            try:
                self._hotkeys = keyboard.GlobalHotKeys(hotkeys)
                self._hotkeys.start()
            except Exception:
                self._hotkeys = None

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
        if self._hotkeys is not None:
            self._hotkeys.stop()

    def join(self) -> None:
        if self._listener is not None:
            self._listener.join()

    # -- state ---------------------------------------------------------------

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, value: bool) -> None:
        self._enabled = bool(value)
        self._reset_buffer()
        if self.on_state_change:
            self.on_state_change(self._enabled)

    def toggle_enabled(self) -> None:
        self.set_enabled(not self._enabled)

    # -- the typing loop -----------------------------------------------------

    def _on_release(self, key) -> None:
        if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
            self._ctrl = False
        elif key in (
            keyboard.Key.alt,
            keyboard.Key.alt_l,
            keyboard.Key.alt_r,
            keyboard.Key.alt_gr,
        ):
            self._alt = False
        elif key in (keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r):
            self._cmd = False

    def _on_press(self, key) -> None:
        # Ignore the keystrokes we are injecting ourselves.
        if self._injecting:
            return

        # Track modifiers.
        if key in (keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r):
            self._ctrl = True
            return
        if key in (
            keyboard.Key.alt,
            keyboard.Key.alt_l,
            keyboard.Key.alt_r,
            keyboard.Key.alt_gr,
        ):
            self._alt = True
            return
        if key in (keyboard.Key.cmd, keyboard.Key.cmd_l, keyboard.Key.cmd_r):
            self._cmd = True
            return

        # Special keys that affect the buffer but are not characters.
        if key == keyboard.Key.space:
            self._handle_terminator(" ")
            return
        if key == keyboard.Key.enter:
            if self._correct_on_enter:
                self._handle_terminator("\n")
            else:
                self._reset_buffer()
            return
        if key in (keyboard.Key.backspace,):
            # Manual edit: drop the last buffered char and cancel pending undo.
            if self._buffer:
                self._buffer.pop()
            self._last_correction = None
            return
        if key in (
            keyboard.Key.tab,
            keyboard.Key.esc,
            keyboard.Key.left,
            keyboard.Key.right,
            keyboard.Key.up,
            keyboard.Key.down,
            keyboard.Key.home,
            keyboard.Key.end,
            keyboard.Key.page_up,
            keyboard.Key.page_down,
            keyboard.Key.delete,
        ):
            # Cursor moved / context changed -> start a fresh word.
            self._reset_buffer()
            return

        # From here we need an actual character.
        ch = getattr(key, "char", None)
        if ch is None or len(ch) != 1:
            self._reset_buffer()
            return

        # A keyboard shortcut (Ctrl/Alt/Cmd held) is not typing.
        if self._ctrl or self._alt or self._cmd:
            self._reset_buffer()
            return

        # A new keystroke invalidates any pending undo.
        self._last_correction = None

        if ch == " " or ch in self._terminators:
            self._handle_terminator(ch)
        elif ch.isalpha() or ch.isdigit() or ch == "'":
            self._buffer.append(ch)
        else:
            # Punctuation like '-', '/', '(' is a word boundary we don't act on.
            self._reset_buffer()

    # -- helpers -------------------------------------------------------------

    def _reset_buffer(self) -> None:
        self._buffer = []

    def _handle_terminator(self, term_char: str) -> None:
        word = "".join(self._buffer)
        self._reset_buffer()

        if not self._enabled or not word:
            return
        if self._is_active_app_disabled():
            return

        correction = self.corrector.correct(word)
        if correction and correction != word:
            self._apply_correction(word, correction, term_char)

    def _apply_correction(self, word: str, correction: str, term_char: str) -> None:
        with self._lock:
            # Let the terminator the user just pressed actually register.
            time.sleep(self._inject_delay)
            self._injecting = True
            try:
                for _ in range(len(word) + 1):  # +1 for the terminator char
                    self._controller.tap(keyboard.Key.backspace)
                self._controller.type(correction + term_char)
            finally:
                self._injecting = False

        self._last_correction = (word, correction, term_char)
        if self.on_correction and self.config.get("notify_on_correct"):
            try:
                self.on_correction(word, correction)
            except Exception:
                pass

    def undo_last(self) -> None:
        """Revert the most recent correction and protect that word."""
        last = self._last_correction
        self._last_correction = None
        if not last:
            return
        original, corrected, term_char = last
        with self._lock:
            self._injecting = True
            try:
                for _ in range(len(corrected) + 1):
                    self._controller.tap(keyboard.Key.backspace)
                self._controller.type(original + term_char)
            finally:
                self._injecting = False
        # Don't fight the user: protect this word for the rest of the session.
        self.corrector.add_user_word(original)

    def _is_active_app_disabled(self) -> bool:
        disabled = self.config.get("disabled_apps") or []
        if not disabled:
            return False
        title = _foreground_window_title().lower()
        if not title:
            return False
        return any(str(d).lower() in title for d in disabled)
