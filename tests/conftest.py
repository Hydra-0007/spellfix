"""Shared test setup.

The app persists settings to the real per-user config folder. Tests must never
touch it, so every test gets a throwaway directory instead.
"""

import pytest

import spellfix.config as C


@pytest.fixture(autouse=True)
def isolated_config_dir(tmp_path, monkeypatch):
    """Redirect the config/dictionary folder to a temp dir for every test."""
    monkeypatch.setattr(C, "get_config_dir", lambda: tmp_path)
    return tmp_path
