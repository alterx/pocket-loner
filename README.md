# Pocket Loner

An offline solo role-playing journal built on the [Loner](https://zotiquestgames.itch.io/loner) tabletop rules, in English and Spanish. No AI, no account, no server: your stories stay on your device.

**Play it:** https://alterx.github.io/pocket-loner/ (install it from the menu → App, or Share → Add to Home Screen on iPhone).

Each scene is dealt as cards taped into a paper journal: where you are, who is there, and the trouble. You write what happens; the felt dice tray rolls Chance and Risk dice for yes/no oracle answers, and the app tracks the Twist counter, Luck conflicts and faction clocks, and remembers the people and places you meet. Journals export as Markdown or [Lonelog](https://zotiquestgames.itch.io/) notation.

## Build

The app is one HTML file. `build.py` embeds the 30 adventure packs (English and Spanish) from the sibling `aigm` project into `dist/`:

```bash
../aigm/.venv/bin/python build.py
```

`icons.py` redraws the app icons into `src/` (needs Pillow). `deploy.sh` builds and publishes `dist/` to the `gh-pages` branch.

## Credits

Rules, core tables and adventure packs: **Loner** by Roberto Bisceglie / Zotiquest Games, used under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Lonelog notation by Roberto Bisceglie. Spanish translations of the packs and rules, and the "anywhere" tables, are this project's own and are shared under the same license.
