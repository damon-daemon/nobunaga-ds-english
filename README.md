# Nobunaga no Yabou DS — English Translation

A fan translation of **Nobunaga no Yabou DS** (信長の野望DS, Koei, 2006) for the Nintendo DS into
English. It is the DS version of *Reppuuden with Power-Up Kit*, the eighth *Nobunaga's Ambition*: you
lead a clan in Sengoku-era Japan, develop your castles and the land around them, win over officers and
princesses, and fight to unify the country. The game was only released in Japan.

> **This is a full machine translation.** All of the game's text was translated from
> Japanese by an AI model, not by a human translator, and it has not been
> proofread by a fluent Japanese speaker. Expect occasional mistranslations, awkward
> phrasing and inconsistent terms. Corrections are welcome.

> **Beta.** Versions 0.9.x are beta releases: the whole game is in English, and the menus, events and
> field, naval and siege battles have been checked in an emulator, but the game has not been played from
> start to end and the endings have not been seen. Save often, and please report text that is cut off,
> overlaps or reads wrongly (a screenshot helps).

This repository contains the English text and the tools that build the patch.
It does **not** contain the game, any of its data, or the Japanese script — you need
your own copy of the game.

## Screenshots

| | | |
|:-:|:-:|:-:|
| ![Title screen](docs/screenshots/01_title.png) | ![Main menu](docs/screenshots/02_main_menu.png) | ![Scenario select](docs/screenshots/03_scenario_select.png) |
| Title screen | Main menu | Scenario select |
| ![Clan select](docs/screenshots/04_clan_select.png) | ![Strategy map](docs/screenshots/05_map_menu.png) | ![Event](docs/screenshots/06_event.png) |
| Clan select | Strategy map | Historical event |
| ![Siege](docs/screenshots/07_siege.png) | ![Officer list](docs/screenshots/08_officer_list.png) | ![Officer biography](docs/screenshots/09_biography.png) |
| Siege | Officer list | Officer biography |

## What's translated

- All in-game text: dialogue and events, notices, menus, lists, help lines, hint pages, the glossary,
  the tutorial, the settings and save screens, New Daimyo mode, the officer and treasure editor, and
  the officer biographies
- Names: officers, princesses, clans, castles, provinces, treasures, court titles and offices
- Graphics: menu buttons, headings, scenario list, information and battle panels, troop types,
  seasons, and the 60 tutorial screenshots with lettering, redrawn at build time
- A proportional English font with word wrap
- The name entry of the editor opens on the Latin letters; the game's title in the DS menu is in
  English

Not translated: the title logo (kept as the original artwork) and the Japanese text inside the
intro movie.

## Applying the patch (players)

1. Download the release zip (`Nobunaga_no_Yabou_DS_English_v<version>.zip`) from the Releases
   page. It contains the patch, `nobunaga_ds_en_v<version>.xdelta`, and a README.txt.
2. You need an unmodified dump of the Japanese game, **Rev 1** (game code `ANBJ`). Other
   revisions do not work:

   | | |
   |---|---|
   | Size  | 67,108,864 bytes |
   | CRC32 | `81DDA03A` |
   | MD5   | `8bc69d405cf75d5a8f5b8976696df2d2` |
   | SHA-1 | `39c7a91572d3ab8c541a76e3493b4f08597ba627` |

3. Apply it with an xdelta tool, e.g. [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher)
   or the command line:

   ```
   xdelta3 -d -s nobunaga_ds.nds nobunaga_ds_en_v<version>.xdelta nobunaga_ds_en_v<version>.nds
   ```

## Building from source

Requirements: Python 3.10+, `xdelta3`, and one font for the redrawn graphics:

| Font file | Usual package |
|---|---|
| `NotoSerif-CondensedBlack.ttf` | Arch: `noto-fonts-extra` · Debian/Ubuntu: `fonts-noto-extra` |

It is found by file name in the system's font folders, or in a folder `fonts/` in the repository.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp /path/to/your/dump.nds nobunaga_ds.nds          # must match the checksums above
.venv/bin/python tools/build.py                    # writes build/nobunaga_ds_en.nds + .xdelta
```

`tools/build.py` checks the ROM's SHA-1 and the English text, unpacks the ROM into `work/` on its
first run, and redraws the graphics from the ROM's own pictures. `build/` and `work/` are never
committed. The same ROM, sources, font and library versions give a byte-identical patch.

To make a release package, run `.venv/bin/python tools/package.py <version>` after building:
it writes `release/Nobunaga_no_Yabou_DS_English_v<version>.zip` with the versioned xdelta patch
and a plain-text README.txt (notice, patching instructions, clean and patched ROM checksums, known
issues, credits). The ROM itself is never packaged.

## Repository layout

| Path | Contents |
|---|---|
| `tl/msg/NN.txt` | English for the message file, one file per block |
| `tl/progstr/*.txt` | English for the strings in the game program, by address |
| `tl/names/*.json` | English officer, castle, province, treasure and title names |
| `tools/build.py` | Builds the patched ROM and the patch |
| `tools/tl.py`, `progstr.py` | Read, check and show translations (messages, program strings) |
| `tools/msgfile.py`, `text.py`, `pics.py`, `extract.py`, `picuse.py` | Message, text and picture formats; unpacking |
| `tools/patch.py`, `font.py` | Changes to the program: proportional letters, word wrap, memory, layout |
| `tools/names.py`, `namedict.py`, `genames.py`, `nameentry.py` | English names while drawing; generated names; name entry |
| `tools/draw.py`, `tutshots.py`, `pixfont.py`, `tinyfont.py`, `fonts.py` | Redraw English into the game's pictures |
| `tools/overflow.py`, `hooktest.py`, `loadtest.py` | Checks: buffer sizes, the text hooks, every message lookup |
| `tools/package.py` | Makes the release zip (patch + README.txt with checksums) |
| `tools/emu/` | Development helpers (headless melonDS automation) |
| other `tools/*.py` | Development helpers (disassembly, layout surveys) |
| `docs/screenshots/` | README screenshots |

## Known issues

- Machine translation: some lines will read oddly, and terms may vary between messages.
- Many labels and names are abbreviated to fit the original boxes (for example "Pres.", "Diplo.",
  "Cmd.").
- Not seen in game yet: the endings, ironclads in battle, officers made in the editor inside a
  running game, and the Rebellion and Successor starts of New Daimyo mode.
- Very large sieges (more than 10 units on each side) use almost all of the DS's memory. One was
  played for eight turns without trouble on an earlier build, but save before you start one.
- In Create Clan (New Daimyo mode) the label "New Daimyo" touches the chosen officer's name.
- Officer names made in the editor hold up to 8 letters for each half, treasure names 12.
- Tested in melonDS only, not on a real console.

Please report bugs and mistranslations as
[GitHub issues](https://github.com/damon-daemon/nobunaga-ds-english/issues), with a screenshot and
where it happened.

## Credits

- Translation and hacking: [damon-daemon](https://github.com/damon-daemon)
- Nobunaga no Yabou DS © Koei Tecmo. This is an unofficial fan project, not affiliated with or
  endorsed by Koei Tecmo. Please support the official releases.

## License

The tools, documentation and English translation text in this repository
are released under the [MIT License](LICENSE). This covers only original work in
this repository: the game itself and all of its content (code, Japanese text,
graphics, audio) are copyright Koei Tecmo and are not included or licensed here.
