# Elite Dangerous Bindings Setup

You can open Control Room, browse routes and use **Track only** without a `.binds` file.

Once you [acknowledge the Terms of Use warning](getting-started.md#the-first-time-you-send-keys-to-elite), Control Room checks your active Elite keyboard bindings before each routine or command that sends keys. It checks only the actions that operation needs. If a binding is missing or unusable, Control Room lists the affected actions and explains why it cannot start. Fix the bindings on the machine running Elite and try again.

For galaxy-map navigation, also check the arrow keys below. A key can be bound and still move the camera instead of the menu cursor.

On a Steam Deck (or any controller preset), `tools/deck_keymap.py` covers both steps for you: see [install.md](install.md#steam-deck--linux).

## Contents

- [1. Arrow-Key Secondaries on the Menu Cursor (Required)](#1-arrow-key-secondaries-on-the-menu-cursor-required)
- [2. A Complete `.binds` File](#2-a-complete-binds-file)

## 1. Arrow-Key Secondaries on the Menu Cursor (Required)

Elite's galaxy map and menu navigation must have **arrow-key secondary bindings** on these four actions:

| Action     | Secondary key |
|------------|---------------|
| `UI_Up`    | Up Arrow      |
| `UI_Down`  | Down Arrow    |
| `UI_Left`  | Left Arrow    |
| `UI_Right` | Right Arrow   |

**Why:** on the default Elite bindings, `W A S D` is bound to pan the galaxy map view, not to move the menu cursor. If EDControlRoom uses `W A S D` for menu nav it will scroll the map instead of picking items, so it needs a separate arrow-key path that only moves the cursor.

**How to set it:** in Elite go to Options -> Controls -> UI Mode. For each of the four actions above, click the empty **secondary** slot and press the matching arrow key. Keep whatever you have on the primary slot.

Without these secondaries, `dest`, `home`, and the galaxy-map portion of `haul` will misnavigate the menus.

Control Room startup and `uv run python3 -m tools.check_bindings` now warn when a resolved menu direction key (including its modifier) also controls a galaxy-map camera button. These warnings suggest an arrow-key binding; they do not block routines, change key selection, or turn an otherwise OK bindings check into a failure (`--json` includes them in `warnings`).

## 2. A Complete `.binds` File

EDControlRoom needs to find your active bindings file so it can look up action keys. Auto-detection covers standard installs (macOS CrossOver, Windows Frontier launcher, Steam / Proton). If it does not find yours, set `paths.bindings_file` explicitly in a repo-root `config.toml`.

To inspect, back up, or apply a shipped bindings preset, see [../operators/bindings-files.md](../operators/bindings-files.md).

Next: [getting-started.md](getting-started.md).
