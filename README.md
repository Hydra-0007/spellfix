# SpellFix

A lightweight **background spell-checker for Windows**. It quietly watches what
you type in *any* app — Chrome, WhatsApp, Word, Notepad, Slack — and when you
finish a word with a space or punctuation, it spots obvious typos and tells you
the right spelling. Like the autocorrect on your phone, but for your whole
laptop — and you decide how much it does.

```
You type:   i wnat to fix my speeling mistak
It tells:   speeling → spelling?     mistak → mistake?
```

It can work in **two ways** (switch any time from the tray icon):

- 🟡 **Suggest only** *(default)* — never changes your text, just shows a small
  popup with the correct word. You stay in full control.
- 🟢 **Auto-correct** — fixes the typo for you as you type.

It lives as a small icon in your system tray. No window, no clutter.

---

## Features

- **Works everywhere** you type, not just in one app.
- **Two modes** — *suggest only* (just tell me) or *auto-correct* (fix it).
  Toggle live from the tray icon.
- **Fast & offline** — uses a local 82,000-word frequency dictionary
  ([SymSpell](https://github.com/wolfgarbe/SymSpell)). Nothing is sent to the
  internet.
- **Keeps your capitalisation** — `Teh → The`, `TEH → THE`.
- **Accept a suggestion** with `Ctrl+Alt+F8`, or **undo** an auto-fix with
  `Ctrl+Alt+Z` (the word is then left alone for the rest of the session).
- **Personal dictionary** — names, slang and short forms you add are never
  changed.
- **Leaves risky things alone** — numbers, `code123`, URLs, emails,
  contractions and very short words are never touched.
- **Pause anytime** with `Ctrl+Alt+P` or from the tray menu — and it stays
  paused until you say otherwise.
- **Per-app disable** — turn it off automatically in games, terminals or your
  code editor.
- **Clean uninstall** — one script removes everything, no leftovers.

## Privacy

This tool can see your keystrokes, so it is built to be trustworthy:

- It runs **100% offline**. There is no network code.
- It **stores nothing** you type. Only the single word you are *currently*
  typing is held in memory, and it is discarded the moment you press space.
- All of the code is in this repo for you to read.

---

## Quick start (easiest — needs Python)

1. **Install Python 3.9+** from the
   [official site](https://www.python.org/downloads/windows/).
   During setup, tick **“Add python.exe to PATH.”**
2. Download this project (green **Code → Download ZIP** button) and unzip it.
3. Double-click **`run.bat`** to just try it now, or **`install.bat`** to also
   have it start automatically every time you log in.
   The first run creates a private environment and installs the libraries
   (takes a minute). After that it starts instantly.
4. Look for the **green “A” icon** in your system tray (bottom-right, near the
   clock). You’re ready — start typing anywhere!

## Build a standalone app (no Python needed to run)

Prefer a single file you can double-click, with no Python install?

1. Double-click **`build.bat`**.
2. When it finishes, your app is at **`dist\SpellFix.exe`**.
   Double-click that to run it. You can move it anywhere, even to another PC.

## Start automatically when you log in

Just double-click **`install.bat`**. It sets everything up, adds SpellFix to
your Windows startup, and launches it. From then on it starts quietly each time
you log in.

*(Prefer to do it by hand? Press `Win + R`, type `shell:startup`, press Enter,
and drop a shortcut to `run.bat` in that folder.)*

---

## Pause it

Three ways, pick whichever is handy:

| How | What happens |
|---|---|
| Press **`Ctrl+Alt+P`** | Pauses instantly, anywhere. Press again to resume. |
| Tray icon → untick **On** | Same thing, from the menu. |
| Tray icon → **Quit** | Closes it completely until you start it again. |

While paused the icon turns **grey** and nothing you type is checked at all.
Your choice is remembered, so if you pause and restart your PC it stays paused
until you turn it back on.

> Handy for games, screen sharing, or typing passwords.

---

## Uninstall it

Double-click **`uninstall.bat`**. It will:

1. Stop SpellFix if it's running (the tray icon disappears).
2. Remove it from Windows startup, so it won't come back.
3. Ask whether to delete your settings and personal word list — say **no** to
   keep them for next time.
4. Delete the installed libraries and build files.

Then just delete the project folder itself, and it's completely gone.

**Nothing is left behind.** SpellFix never writes to the Windows registry or to
system folders — it only ever touches its own folder, its settings folder
(`%APPDATA%\SpellFix`), and the one startup shortcut.

*Removing it fully by hand instead:* right-click the tray icon → **Quit**, then
delete the startup shortcut (`Win+R` → `shell:startup`), the settings folder
(`Win+R` → `%APPDATA%\SpellFix`), and the project folder.

---

## How to use it

Right-click the tray icon to choose how it behaves:

- **Suggest only (just tell me)** — *default.* When you mistype a word, a small
  popup shows the right spelling (e.g. `speeling → spelling?`). Your text is
  **not** changed. If you want to apply that suggestion, press **`Ctrl+Alt+F8`**
  right after. Otherwise just keep typing and it disappears.
- **Auto-correct (fix it for me)** — the typo is replaced automatically as you
  type. Made a wrong fix? Press **`Ctrl+Alt+Z`** to undo and protect that word.

| Action | How |
|---|---|
| Switch suggest ↔ auto | Tray menu → pick a mode |
| Accept the shown suggestion | `Ctrl+Alt+F8` (suggest mode) |
| Undo the last auto-fix | `Ctrl+Alt+Z` (auto mode) |
| Pause / resume everything | `Ctrl+Alt+P`, or tray menu → untick **On** |
| Open your settings folder | Tray menu → **Open settings folder** |
| Quit completely | Tray menu → **Quit** |
| Uninstall | Run **`uninstall.bat`** |

The tray icon is **green when on** and **grey when paused**.

---

## Settings

Your settings live in **`%APPDATA%\SpellFix\`** (tray menu → *Open settings
folder* takes you there). Two files:

### `config.json`

```json
{
  "enabled": true,
  "mode": "suggest",
  "terminators": ".,!?;:",
  "correct_on_enter": false,
  "inject_delay": 0.02,
  "disabled_apps": ["code.exe", "game", "terminal"],
  "hotkey_toggle": "<ctrl>+<alt>+p",
  "hotkey_undo": "<ctrl>+<alt>+z",
  "hotkey_accept": "<ctrl>+<alt>+<f8>",
  "min_word_length": 3,
  "long_word_length": 7,
  "max_edit_distance": 2,
  "notify_on_correct": false
}
```

| Key | What it does |
|---|---|
| `mode` | `"suggest"` (just tell me) or `"auto"` (fix it). Also switchable from the tray. |
| `hotkey_accept` | Key to apply the shown suggestion in suggest mode. |
| `terminators` | Punctuation that triggers a check (space always does). |
| `correct_on_enter` | Fix the word when you press Enter. Off by default so it never changes a chat message as you send it. |
| `inject_delay` | Tiny pause before rewriting. If a fix ever eats a neighbouring letter, raise to `0.03`–`0.05`. |
| `disabled_apps` | If the active window’s title contains any of these words, correction pauses for that app. |
| `min_word_length` | Words shorter than this are never corrected. |
| `long_word_length` | Two-letter-change fixes are only trusted on words at least this long. |
| `notify_on_correct` | Show a small popup for each fix (handy while testing). |

### `user_dictionary.txt`

One word per line. Anything here is **never** auto-corrected — great for names,
brands, gamer tags, or Hinglish/short forms. (`Ctrl+Alt+Z` adds words here for
you automatically whenever you undo a fix.)

```
# SpellFix personal dictionary
kiro
myusername
pls
```

---

## How it decides what to fix

It only flags a word (or fixes it, in auto mode) when it is reasonably
confident:

1. The token must be plain letters (optionally with an apostrophe). Anything
   with a digit, `@`, `/`, etc. is skipped → URLs, emails and `abc123` are safe.
2. If the word is already in the dictionary, it’s left alone.
3. Very short words are left alone (too ambiguous).
4. A 2-edit correction is only accepted on longer words.
5. Apostrophe words (contractions) are skipped by default.

For a genuinely ambiguous typo (e.g. `wnat` could be `want` or `what`) it picks
the most common word. If that’s not what you meant, `Ctrl+Alt+Z` fixes it and
remembers your choice.

---

## Limitations (please read)

- **Password fields:** Windows does not let apps reliably tell that a box is a
  password field, so SpellFix cannot auto-detect them. In the default
  **suggest** mode this is a non-issue — your text is never edited, at most a
  popup appears. In **auto** mode, if you’re worried, **pause with
  `Ctrl+Alt+P`** before typing secrets, or add the app to `disabled_apps`.
- **Antivirus / SmartScreen warning:** because it watches the keyboard, your
  antivirus or Windows SmartScreen may warn the first time (especially the
  `.exe`). This is expected for this kind of tool. All the source is here for
  review; if you build the `.exe` yourself you know exactly what’s in it.
- **One language:** English only, as requested.
- **One word at a time:** it can’t split `alot` into `a lot` (two words).

---

## For developers

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements-dev.txt

python -m pytest tests/ -q    # run the tests
python -m spellfix            # run from source
```

The correction logic in `spellfix/corrector.py` has **no OS/GUI dependencies**,
so the test suite runs anywhere (including CI).

### Project layout

```
spellfix/
  corrector.py   # pure spell-correction logic (fully unit-tested)
  config.py      # settings + personal dictionary (stored in %APPDATA%)
  listener.py    # keyboard engine: watch typing, rewrite words (pynput)
  tray.py        # system-tray icon & menu (pystray + pillow)
  app.py         # wires everything together
tests/
  test_corrector.py
tests/
  conftest.py      # redirects settings to a temp dir during tests
main.py          # entry point (used by the .bat files)
run.bat          # set up + run once, now
install.bat      # set up + run at every login
uninstall.bat    # stop it, remove from startup, clean up
build.bat        # build a standalone SpellFix.exe
```

## License

All rights reserved. See [LICENSE](LICENSE).
