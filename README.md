# Uchuu Senkan Yamato (Game Boy) — English Translation

A complete English fan translation of *Uchuu Senkan Yamato* (宇宙戦艦ヤマト, Bec, 1992, DMG-YAJ) for the
Game Boy, by **shadwolf-labs**.

**Current version: 1.0** (26 November 2026). Download it from [Releases](../../releases/latest) or the [`release/`](release/) folder.

## Screenshots

![Original Japanese title screen next to the English title screen](screenshots/title_comparison.png)

![The opening narration, a story scene and the battle screen in English](screenshots/gameplay.png)

## Translated

- Title logo and the opening narration
- All story dialogue, briefings and in-mission messages
- The enemy database, encounter screens and enemy names
- Stage title plates, prompts and status panels
- Battle display ("Wave-Motion Gun" / "Fire!")
- Game over and password messages
- The ending card

Names follow the Star Blazers dub where they match (Dessler, Wave-Motion Gun, Cosmo DNA), the same as the
[PC Engine translation](https://github.com/shadwolf-labs/yamato-pce-en).

## Patching

Download `Uchuu Senkan Yamato (Japan).xdelta` and `README.txt` from [`release/`](release/) and apply the patch to
the No-Intro dump of the game:

    Uchuu Senkan Yamato (Japan).gb   262,144 bytes   CRC32 5bf747f8   MD5 cee4efe750f6bb6ad685a9d1d912a1ca

This is the only known dump of the game. Use any xdelta patcher: Delta Patcher, xdelta3, xdeltaUI, or
[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) in a web browser. `release/README.txt` has
step-by-step instructions and the checksum of the patched ROM. The patch was tested with
[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher), which refuses to patch a file that doesn't match.

The patched ROM is 512 KB (the original is 256 KB; the extra space holds the English text and graphics). It runs in
any Game Boy emulator, and on flash carts that support MBC1.

## Notes

- Start pauses the game during battles, as in the original.

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3 and Pillow).
No game data is included in this repository.

1. Put the Lato Black Italic font (`Lato-BlackItalic.ttf`, free from Google Fonts) in `tools/fonts/`. It is
   used for the title logo.
2. `python3 tools/build.py "Uchuu Senkan Yamato (Japan).gb" "Uchuu Senkan Yamato (English).gb"`
3. Optional: `python3 tools/vcdiff.py make original.gb patched.gb patch.xdelta` makes the xdelta patch.

The English script is in [`script/`](script/). [`NOTES.md`](NOTES.md) describes the game's formats and how the
translation is put in.

## Credits

Translation and hacking: shadwolf-labs.
*Uchuu Senkan Yamato* © Yoshinobu Nishizaki / Bec 1992. This is an unofficial fan project, not affiliated
with the rights holders. Please own the original game.

## Version history

- **1.0** (2026-11-26): first release.
