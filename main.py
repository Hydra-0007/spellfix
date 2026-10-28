"""Top-level entry point.

Uses an absolute import so it works both when double-clicked / frozen by
PyInstaller and when run with `python main.py`. (`python -m spellfix` also
works via spellfix/__main__.py.)
"""

from spellfix.app import main

if __name__ == "__main__":
    main()
