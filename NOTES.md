# Uchuu Senkan Yamato (Game Boy, 1996) — translation analysis

ROM: `Uchuu Senkan Yamato (Japan).gb`
- 262,144 bytes (256 KB), MBC1 (cart type $01), no save RAM, DMG only (no SGB/CGB flags)
- MD5 `cee4efe750f6bb6ad685a9d1d912a1ca`  SHA-1 `574cfb77817d3466672a9b39e6e8d467295ffd66`  CRC32 `5BF747F8`
- Header title `YAMATO`, licensee $93

## Space
Almost every bank is full (bank 1: 240 free bytes; banks 10/12/13: <160). Largest free: bank 14 (~9.9 KB), bank 6 (~5.4 KB).
MBC1 supports up to 2 MB, so the plan is to **expand to 512 KB** (header byte $148: $03 -> $04) and put the English
text, fonts and any new code into banks 16-31. That removes the space problem completely.

## How the game draws text
There is **no single font**. Each scene loads its own small set of 8x8 kana glyphs, in the order the characters first
appear in that scene's text, and the text bytes are simply tile numbers. Glyph blocks are stored as
`[VRAM dest lo/hi][length lo/hi][1bpp-in-2bpp tile data]` and copied by `$039F` (`de` = block pointer).

Key routines (bank 0):
| Address | Purpose |
|---|---|
| `rst $00` -> `$2078` | switch ROM bank (a = bank) ; `rst $08` restores previous bank |
| `$0221` | write one tile to VRAM (waits for STAT mode) |
| `$02F9` | draw a rows x cols tile grid (`de` -> [rows][cols][tiles…]) |
| `$039F` | load a glyph/graphics block to VRAM |
| `$16F0` / `$26C6` | start a dialogue scene: picks message, loads its glyph block |
| `$19D8` -> `$19E0` | **dialogue printer** (typewriter, one tile per tick with sound) |

## 1. Story dialogue (main job) — bank 1
- Message pointer table: bank 1 `$4559`, **116 messages** (0-115), text at `$44AD-$527A` (~3.5 KB).
- Message -> glyph-block index: bank 1 `$5292 + (msg-4)`; block pointer table: bank 1 `$527A` (11 dialogue blocks
  at `$5302…$77EA`, 64 tiles each max, loaded to tiles $C0-$FF).
- Scene -> first message: bank 1 `$4226` (by stage) and `$7E7C` (event list).
- Message format: `[VRAM addr]` then bytes:
  - `00` end · `01 aaaa nnnn vv bbbb` clear box (fill) then set cursor · `02 aaaa` set cursor (new line)
  - `03`/`04`/`05` print digit from `$D20C-$D20E` (days remaining) · `06 nn` set typing delay
  - `$7C-$7F` blank tiles (no sound) · anything else = glyph tile
- Text window: BG map `$9C00` (window layer); lines start at column 6 (`$9C26`, `$9C47`, `$9C67`, `$9C87`, `$9CA7`)
  because a 4x4 portrait sits at the left. **Usable line width ≈ 13-14 tiles, 3-5 lines.**
- Digits 0-9 live permanently at tiles $F6-$FF (bank 15 `$405C`).
- Exceptions: messages 0-3 and 69 (warp training stage) use bank 4 block `$5EE6`; message 49 ("days until Earth's
  destruction") uses the full font in bank 13; messages 51-54, 95, 96, 100 are the **opening prologue** (main BG at
  `$9962`, double line spacing, ~18 chars per line). Their font is glyph block 11 (`$7BAE`): 81 tiles to $8800, stored
  1bpp at 8 bytes/tile and inverted (white text on black, BGP `$6C`). Confirmed in Gearboy: message 51 prints at power-on.
- Total: ~2,050 kana in the dialogue. Full decode: `script/dialogue_jp.txt`.

## 2. Enemy database / Yamato status — bank 15
- Table at bank 15 `$4000`: 23 entries of (glyph block, grid). Grids are `06 0F` (6 rows x 15) + 90 tile bytes.
- Contents: Yamato status (ダメージ％ / エネルギー％ / のこり◯にち) and ~18 enemy profiles (name + ぶきデータ weapon list
  or a short description). Decode: `script/database_jp.txt`.

## 3. Encounter name plates — bank 3
- Glyph block bank 3 `$5BA1`; 1x14 grids from `$6007` (ガミラスせんとうき, シュルツかん, ドメルかん…). `script/encounter_names_jp.txt`.

## 4. Fixed full kana font — bank 13 `$7A54`
- 86 tiles to $8AA0 (tiles $AA-$FF): complete hiragana/katakana + digits. Used by the "days remaining" screen and others.

## 5. Graphics text
- Title: 「Aボタンでスタートします」 (bank 15 `$60A0` glyphs). Stage name plates (6 x 10 pre-drawn tiles, bank 15 `$623A-$656E`).
- Ending card: 16x16 kanji drawn vertically (bank 11 `$6B00`/`$6E84`, layouts `$7579`/`$75AB`):
  「西暦二二〇〇年 九月六日 ヤマト生還」「宇宙は何事もなかったかの如く平和な時を息づいていた。」
- Title logo / "GAME OVER" etc. are graphics; GAME OVER is already English.
- Password/entry grid in bank 5 (`$6D14`) — to check.

## Proposed approach (same as the PC Engine projects)
1. Expand ROM to 512 KB; move dialogue table + text + glyph blocks to new banks (the printer switches bank with
   `ld a,$01 / rst $00` at `$19D8`, `$172D`, `$1735`, `$26D2` — repoint these).
2. English font: because text bytes are just tile numbers and each scene already gets its own tile set, the build
   tool can generate a per-scene English glyph set automatically (same mechanism the game uses). Two options:
   - fixed 8x8 font: simplest, but only ~13 characters per line;
   - **variable-width font pre-rendered per scene** (recommended): ~22-26 characters per line in the same box,
     no new runtime code, the typewriter just reveals ~2 letters per tick.
3. Re-encode database grids, name plates, title text, stage plates, ending card as English tiles.
4. Insert with a Python build script, produce an xdelta patch against the No-Intro ROM (CRC32 5BF747F8).

## Tooling notes
- Testing/debugging with Gearboy 3.8.22 (MCP extension installed in Claude Desktop).

## Build status (test 01)
`tools/build.py <original.gb> <out.gb>`:
- ROM expanded to 512 KB; new data in bank $10; new bank-0 code at $3E00 (hooks save/restore $D242/$D243).
- Title: English logo (Lato Black Italic, white + black outline + dark shadow) on rows 1-7, copyright moved up one row,
  "Translation by shadwolf-labs" on row 17 in the pixel font. Extra tiles ($51-$7B, $D1-$FF) loaded by a hook on
  bank 5 $674F. 136 of 150 tile slots used.
- Opening: hook at $2317 loads a pre-drawn tile set (pixel font) for each of the 7 messages from bank $10 just before
  it prints; the intro clears the text area (tile $7E) before each message, so the swap is invisible.

## Build status (test 02) - all text translated
- Messages: printer now reads bank $11 ($19D9 -> $11, table $4000). Every message re-encoded there.
- Printer hook at $19ED: per message, clears the text area and loads its pre-drawn tile block (banks $12+) into
  the tile range its scene's original font used (table in bank $10, 6 bytes/message). Original Japanese font loads
  at $176B and $2708 removed (the $26C6 path loaded them after the printer had started).
- Long messages get extra pages: pause $B4 frames then a box clear (the game's own 01 code).
- Database (bank 15): grids rewritten in place; hook at $0A3A loads a per-entry tile block (table in bank 0, keyed
  by $D20B). Numbers stay in the cells the game writes them to; "x" before enemy counts.
- Encounter (bank 3): "Black Tiger" label in the font block; enemy name tiles loaded by a hook at $4503 (index from
  the name grid address $6007+16n).
- Stage plates / "Press A to start." ($1DDA) / "Commence attack!" (bank 15 $668C row 2): in place.
- Password message ($7E, strings at $1897/$18AD, tiles $B3-$CE of bank 5 $67AF). Password alphabet was already A-Z 0-9.
- Ending card (bank 11): English drawn as 16x16 cells through the original layout tables.

## Sweep for remaining Japanese (after test 02)
- Scanned the built ROM for every known kana glyph (1bpp/2bpp, any offset, runs of 3+): remaining hits are only
  data that is no longer displayed: old per-scene dialogue fonts + narration font (bank 1; loads removed or
  overwritten by the English tiles before printing), old message text (bank 1), old database fonts (bank 15), unused
  kana left in the encounter/warp/password/bank-13 font blocks.
- Found and translated three more items: stage panel left labels 『ヤマト』/『ブラックタイガー』 (bank 15 blocks $5C70,
  $5B8C) and the hidden debug screen's day-counter toggle 「へる/へらない」 -> "Normal"/"Frozen" (mode 9, $24B2/$24B6).
- No compressed data: no bank has compressed-like byte statistics (banks 0/7/$0A are code, the rest raw graphics,
  maps and sound). Kanji graphics checked visually: only the title logo and ending card (both done).
- Already English in the original: NEW GAME / CONTINUE, (c) lines, PAUSE, GAME OVER, VS, password alphabet.
- Battle HUD (found by the user): weapon label table at bank 0 $2D64 (5 x 11 tiles, drawn at $9C85; index $CF29:
  0 = Wave-Motion Gun, 3 = blank for blinking, 4 = firing; 1/2 are leftover/debug data). Glyphs were stored as
  colour 2 on colour 3 (one plane solid), which the kana scan did not test. Now "Wave-Motion Gun" / "Fire!" using
  tiles $19-$1F, $6B and $75 (freed: the battle window layout bank 3 $6A63 used $75 only as blank filler, same as $63).
  Hook at $2D5B swaps the tiles per label, only when the label changes (it runs every frame; reloading every
  frame slowed the end-of-battle transition and the time between shots). The guard brings $2D3D
  down from ~41,000 to ~3,100 cycles per frame, Start pauses/unpauses the battle as in the original (pause is
  battle-only in the original too: $2954 requires $C11B=1 and $C131=1).

## Release 1.0 (2026-11-26)
- ROM matches the only No-Intro entry "Uchuu Senkan Yamato (Japan)" (CRC32 5BF747F8). Patched: 524,288 bytes,
  CRC32 285C9902, MD5 1101c60a881b4ca3ab9edc375e2a359c. Patch made with tools/vcdiff.py (VCDIFF / xdelta3 format).
