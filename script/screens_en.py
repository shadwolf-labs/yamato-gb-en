# English for the fixed screens.

# Enemy database / Yamato status (bank 15 table $4000). Each entry: list of (row, col, text) on the 6-row grid
# (col 1 = first text column). Cells the game fills with numbers are left blank by the build:
#   entry 0: rows 2/3/4, cols 7-9 (damage, energy, days); entry 1: row 1 col 3 (squadron no.);
#   most enemy entries: row 1 cols 11-12 (count). 'x' before the count stands for the original 機.
DATABASE = {
    0: [(0, 1, "Yamato"), (2, 1, "Damage"), (2, 10, "%"), (3, 1, "Energy"), (3, 10, "%"), (4, 1, "Days left")],
    1: [(0, 1, "Black Tiger"), (1, 1, "No."), (1, 4, "Squadron"), (1, 10, "x"),
        (3, 1, "Attack craft with"), (4, 1, "6 pulse laser guns.")],
    2: [(0, 1, "Gamilas Fighter"), (1, 10, "x"), (2, 1, "Weapons:"), (3, 1, "Space mines"), (4, 1, "Quad missiles")],
    3: [(0, 1, "Gamilas Bomber"), (1, 10, "x"), (2, 1, "Weapons:"), (3, 1, "Bombs"),
        (4, 1, "Small anti-ship missiles"), (5, 1, "Pulse lasers")],
    4: [(0, 1, "Destroyer-class"), (1, 1, "Destroyer"), (1, 10, "x"), (3, 1, "Weapons:"),
        (4, 1, "Triple phaser guns")],
    5: [(0, 1, "Giant Missile"), (2, 1, "1000m x 500m."), (3, 1, "Gamilas' largest.")],
    6: [(0, 1, "Fast Carrier"), (2, 1, "Weapons:"), (3, 1, "Rapid-fire missiles"), (4, 1, "Recon planes"),
        (5, 1, "Fighters")],
    8: [(0, 1, "Schulz's Ship"), (2, 1, "Weapons:"), (3, 1, "Twin phaser guns")],
    10: [(0, 1, "Destroyer-class"), (1, 1, "Missile Ship"), (1, 10, "x"), (3, 1, "A destroyer that fires"),
         (4, 1, "large missiles.")],
    11: [(0, 1, "Ceiling Missile"), (2, 1, "Large missiles placed"), (3, 1, "to defend planet"), (4, 1, "Gamilas.")],
    13: [(0, 1, "Baranodon"), (2, 1, "A native creature of"), (3, 1, "Balan. Brain waves"), (4, 1, "make two merge.")],
    14: [(0, 1, "Gale's Ship"), (2, 1, "Equipped with a system"), (3, 1, "to control Baranodon"),
         (4, 1, "at will.")],
    16: [(0, 1, "Battle Carrier"), (2, 1, "Weapons:"), (3, 1, "Multi phaser guns"), (4, 1, "Missiles"),
         (5, 1, "Main guns")],
    17: [(0, 1, "Domelaze II"), (2, 1, "Equipped with an"), (3, 1, "instant matter"), (4, 1, "transporter.")],
    18: [(0, 1, "Gamilas Torpedo Bomber"), (1, 10, "x"), (2, 1, "Weapons:"), (3, 1, "Space torpedoes"),
         (4, 1, "Quad pulse lasers")],
    19: [(0, 1, "Dessler's Ship"), (2, 1, "Flagship with the"), (3, 1, "Dessler Cannon, a"),
         (4, 1, "wave-motion gun.")],
    21: [(0, 1, "Multi-Deck Carrier"), (2, 1, "Carries fighters,"), (3, 1, "torpedo bombers and"),
         (4, 1, "dive bombers.")],
    22: [(0, 1, "Space Mines"), (2, 1, "Gamilas' last line of"), (3, 1, "defense: they surround"),
         (4, 1, "approaching ships.")],
}
# entries sharing a grid with another entry
DATABASE[7] = DATABASE[2]
DATABASE[15] = DATABASE[14]
DATABASE[20] = DATABASE[11]

# Encounter screen name plates (bank 3, 1x14 grids at $6007 + 16*n) and the fixed label.
ENCOUNTER = ["Gamilas Fighter", "Gamilas Bomber", "Destroyer", "Fast Carrier", "Gamilas Torpedo Bomber",
             "Schulz's Ship", "Battle Carrier", "Triple-Deck Carrier", "Domel's Ship"]
BLACK_TIGER = "Black Tiger"

# Stage name plates (bank 15 $623A.., 10 tiles each)
STAGE_PLATES = ["Gamilas Base", "Drill Missile", "Domel", "Artificial Sun", "Undersea Volcano",
                "Dessler Cannon"]

# Stage start prompt (dialogue box) and the map's battle-start text
PROMPT = "Press A to start."
ATTACK = "Commence attack!"

# Password message (shown after GAME OVER): line 1, line 2 before the 8 password characters, line after
PASSWORD = ("Here's your", "password:", "Don't forget it!")

# Ending card (two pages; was vertical kanji)
ENDING = [
    ["September 6, 2200 A.D.", "", "The Yamato returns."],
    ["The universe breathed", "peacefully, as if", "nothing had ever", "happened."],
]

# Stage panel left label ("[Yamato] VS [enemy]"): bank 15 blocks $5C70 (Yamato) and $5B8C (Black Tiger)
PANEL_LABELS = {0x5C70: "Yamato", 0x5B8C: "Black Tiger"}

# Hidden debug screen (mode 9): day counter toggle (was 減る / 減らない), 4 tiles each
DEBUG_TOGGLE = ("Normal", "Frozen")

# Yamato battle HUD weapon label (table at bank 0 $2D64): entry 0 = selected weapon, entry 4 = firing
BATTLE_WEAPON = "Wave-Motion Gun"
BATTLE_FIRE = "Fire!"
