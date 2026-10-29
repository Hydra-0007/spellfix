"""System-tray icon and menu.

Gives the user a quiet, always-available control surface: toggle correcting
on/off, undo the last fix, open the config folder, and quit. The icon colour
reflects the current state (green = on, grey = paused).
"""

from __future__ import annotations

import os
import subprocess
import sys
from typing import Optional

import pystray
from PIL import Image, ImageDraw

from . import config as cfg
from .listener import SpellFixListener

_ON = (46, 160, 67)      # green
_OFF = (130, 130, 130)   # grey


def _make_image(enabled: bool) -> Image.Image:
    """Draw a simple round badge with an 'A' and a tick/pause hint."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    colour = _ON if enabled else _OFF
    d.ellipse((4, 4, size - 4, size - 4), fill=colour)
    # A big "A" to signal "autocorrect".
    d.line((22, 44, 32, 20), fill="white", width=4)
    d.line((32, 20, 42, 44), fill="white", width=4)
    d.line((26, 36, 38, 36), fill="white", width=4)
    if not enabled:
        # Pause bars overlaid when disabled.
        d.rectangle((26, 48, 30, 58), fill="white")
        d.rectangle((34, 48, 38, 58), fill="white")
    return img


class Tray:
    def __init__(self, listener: SpellFixListener) -> None:
        self.listener = listener
        self.icon: Optional[pystray.Icon] = None
        self._build()

    def _build(self) -> None:
        menu = pystray.Menu(
            pystray.MenuItem(
                # Unticking this pauses everything (same as Ctrl+Alt+P).
                "On  (uncheck to pause)",
                self._on_toggle,
                checked=lambda item: self.listener.enabled,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Suggest only (just tell me)",
                self._on_mode_suggest,
                checked=lambda item: self.listener.mode == "suggest",
                radio=True,
            ),
            pystray.MenuItem(
                "Auto-correct (fix it for me)",
                self._on_mode_auto,
                checked=lambda item: self.listener.mode == "auto",
                radio=True,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Undo last fix", self._on_undo),
            pystray.MenuItem("Open settings folder", self._on_open_folder),
            pystray.MenuItem("Quit", self._on_quit),
        )
        self.icon = pystray.Icon(
            cfg.APP_NAME,
            _make_image(self.listener.enabled),
            cfg.APP_NAME,
            menu,
        )

    # -- menu actions --------------------------------------------------------

    def _on_toggle(self, icon, item) -> None:
        self.listener.toggle_enabled()

    def _on_undo(self, icon, item) -> None:
        self.listener.undo_last()

    def _on_mode_suggest(self, icon, item) -> None:
        self.listener.set_mode("suggest")

    def _on_mode_auto(self, icon, item) -> None:
        self.listener.set_mode("auto")

    def _on_open_folder(self, icon, item) -> None:
        path = str(cfg.get_config_dir())
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass

    def _on_quit(self, icon, item) -> None:
        self.listener.stop()
        if self.icon is not None:
            self.icon.stop()

    # -- callbacks from the listener ----------------------------------------

    def on_state_change(self, enabled: bool) -> None:
        if self.icon is not None:
            self.icon.icon = _make_image(enabled)
            state = f"{self.listener.mode} mode" if enabled else "PAUSED"
            self.icon.title = f"{cfg.APP_NAME} — {state}"
            # Confirm the change visibly: the tray icon is easy to miss.
            try:
                self.icon.notify(
                    "Paused. Press Ctrl+Alt+P to resume."
                    if not enabled
                    else "Resumed — checking your spelling again.",
                    cfg.APP_NAME,
                )
            except Exception:
                pass

    def on_correction(self, original: str, corrected: str) -> None:
        if self.icon is not None:
            try:
                self.icon.notify(f"{original} → {corrected}", cfg.APP_NAME)
            except Exception:
                pass

    def on_suggestion(self, original: str, corrected: str) -> None:
        """Suggest mode: pop a notification instead of editing the text."""
        if self.icon is not None:
            self.icon.title = f"{cfg.APP_NAME}: {original} \u2192 {corrected}?"
            try:
                self.icon.notify(
                    f"{original}  \u2192  {corrected}",
                    f"{cfg.APP_NAME}: did you mean?",
                )
            except Exception:
                pass

    # -- lifecycle -----------------------------------------------------------

    def run(self) -> None:
        if self.icon is not None:
            self.icon.run()
