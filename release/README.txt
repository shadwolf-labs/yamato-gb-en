Uchuu Senkan Yamato (Game Boy) - English translation
by shadwolf-labs
Version 1.0 (2026-11-26)

WHAT YOU NEED
- The No-Intro dump of the game (the only known dump):
    Uchuu Senkan Yamato (Japan).gb  262,144 bytes  CRC32 5bf747f8  MD5 cee4efe750f6bb6ad685a9d1d912a1ca
- An xdelta patcher: Delta Patcher (tested), xdelta3, xdeltaUI, or Rom Patcher JS (in a web browser).
- To play: any Game Boy emulator, or a flash cart that supports MBC1.

Every patcher above checks the file before patching. If it says the file is "not the right one" or reports a
checksum error, your file is not the dump this patch is for. Nothing is changed when that happens.

HOW TO PATCH
1. Make a copy of "Uchuu Senkan Yamato (Japan).gb" (keep your original).
2. Apply "Uchuu Senkan Yamato (Japan).xdelta" to the copy.
   Delta Patcher patches the file in place. With xdelta3 on the command line:
     xdelta3 -d -s "Uchuu Senkan Yamato (Japan).gb" "Uchuu Senkan Yamato (Japan).xdelta" "Uchuu Senkan Yamato (English).gb"
3. Load the patched .gb in your emulator.

Patched result:
    524,288 bytes  CRC32 285c9902  MD5 1101c60a881b4ca3ab9edc375e2a359c
(The patched ROM is twice the size of the original; the extra space holds the English text and graphics.)

WHAT IS TRANSLATED
The title logo and opening narration, all story dialogue and briefings, the enemy database, encounter screens,
stage title plates and status panels, the battle display, game over and password messages, and the ending card.

NOTES
- Start pauses the game during battles, as in the original.

VERSION HISTORY
1.0 (2026-11-26)  First release.
