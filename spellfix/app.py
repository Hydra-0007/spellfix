"""Application entry point — wires config, corrector, listener and tray.

Run it with either:

    python -m spellfix          (uses spellfix/__main__.py)
    python -m spellfix.app
"""

from __future__ import annotations

from . import config as cfg
from .corrector import Corrector, CorrectorConfig
from .listener import SpellFixListener


def build_corrector(config: dict) -> Corrector:
    corr_cfg = CorrectorConfig(
        max_edit_distance=int(config.get("max_edit_distance", 2)),
        min_word_length=int(config.get("min_word_length", 3)),
        long_word_length=int(config.get("long_word_length", 7)),
    )
    return Corrector(config=corr_cfg, user_words=cfg.load_user_words())


def main() -> None:
    config = cfg.load_config()
    corrector = build_corrector(config)
    listener = SpellFixListener(corrector, config)

    # Import the tray lazily so the heavy GUI deps are only needed at runtime.
    from .tray import Tray

    tray = Tray(listener)
    listener.on_state_change = tray.on_state_change
    listener.on_correction = tray.on_correction
    listener.on_suggestion = tray.on_suggestion

    listener.start()
    try:
        tray.run()  # blocks until the user picks Quit
    finally:
        listener.stop()


if __name__ == "__main__":
    main()
