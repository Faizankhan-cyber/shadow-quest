"""Global settings, constants, controls, and world metadata for Shadow Quest."""
from pathlib import Path

# Display & Performance
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "SHADOW QUEST — Dark Fantasy Adventure"

# Paths
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SPRITES_DIR = ASSETS_DIR / "sprites"
IMAGES_DIR = ASSETS_DIR / "images"
BACKGROUNDS_DIR = ASSETS_DIR / "backgrounds"
SOUNDS_DIR = ASSETS_DIR / "sounds"
SAVES_DIR = BASE_DIR / "saves"
SAVE_FILE = SAVES_DIR / "save_data.json"

# Tile & World Dimensions
TILE_SIZE = 48

# Player Physics (frame-independent, units in pixels/sec)
GRAVITY = 1580.0
MAX_FALL_SPEED = 920.0
PLAYER_WALK_SPEED = 240.0
PLAYER_RUN_SPEED = 350.0
PLAYER_ACCEL = 2200.0
PLAYER_FRICTION = 2000.0
JUMP_VELOCITY = -620.0
DOUBLE_JUMP_VELOCITY = -560.0
COYOTE_TIME = 0.11
JUMP_BUFFER_TIME = 0.12

# Player Stats
PLAYER_MAX_HP = 100
PLAYER_MAX_MAGIC = 100
MAGIC_REGEN_RATE = 9.0          # per second
MAGIC_SPELL_COST = 25
MAGIC_COOLDOWN = 0.45
SWORD_COOLDOWN = 0.32
SWORD_DAMAGE = 24
MAGIC_DAMAGE = 32
POTION_HEAL = 45
INVULN_DURATION = 0.85

# Dark Fantasy UI Palette
COLOR_BG_DARK = (11, 12, 18)
COLOR_PANEL = (20, 22, 34)
COLOR_PANEL_BORDER = (78, 86, 122)
COLOR_PANEL_GOLD = (188, 152, 86)
COLOR_TEXT = (232, 234, 244)
COLOR_TEXT_DIM = (150, 156, 178)
COLOR_CYAN = (72, 224, 255)
COLOR_CYAN_DARK = (26, 98, 134)
COLOR_CRIMSON = (208, 48, 66)
COLOR_CRIMSON_DARK = (102, 20, 32)
COLOR_GOLD = (242, 196, 86)
COLOR_EMERALD = (74, 214, 128)
COLOR_PURPLE = (168, 92, 246)

# Controls Legend
CONTROLS_HELP = [
    ("A / D or Arrows", "Move (Hold Shift to Sprint)"),
    ("Space", "Jump / Double Jump"),
    ("LMB or J", "Sword Attack"),
    ("RMB or K", "Arcane Bolt (Magic)"),
    ("Q", "Drink Health Potion"),
    ("ESC", "Pause Menu"),
]

# Four Unique Worlds Metadata
WORLDS = [
    {
        "id": 1,
        "key": "forest",
        "name": "Enchanted Forest",
        "subtitle": "Grove of the Ancient Roots",
        "boss_name": "Forest Guardian",
        "accent": (78, 216, 124),
        "sky_top": (8, 18, 16),
        "sky_bottom": (18, 42, 34),
        "fog_color": (38, 92, 66),
        "ambient_tint": (12, 36, 26),
        "description": "Giant ancient trees, glowing mushrooms, hanging vines, and cursed ruins.",
    },
    {
        "id": 2,
        "key": "castle",
        "name": "Forgotten Castle",
        "subtitle": "Halls of the Broken Crown",
        "boss_name": "Cursed Knight",
        "accent": (214, 86, 92),
        "sky_top": (12, 14, 26),
        "sky_bottom": (30, 32, 52),
        "fog_color": (56, 62, 88),
        "ambient_tint": (22, 20, 36),
        "description": "Moonlit gothic battlements, flickering torches, rusted chains, and stone towers.",
    },
    {
        "id": 3,
        "key": "caverns",
        "name": "Crystal Caverns",
        "subtitle": "Abyss of Resonance",
        "boss_name": "Crystal Beast",
        "accent": (172, 102, 255),
        "sky_top": (10, 10, 28),
        "sky_bottom": (32, 18, 60),
        "fog_color": (86, 52, 148),
        "ambient_tint": (26, 14, 48),
        "description": "Subterranean lakes, luminous purple crystals, and echoing arcane shafts.",
    },
    {
        "id": 4,
        "key": "fortress",
        "name": "Shadow Fortress",
        "subtitle": "Citadel of the Eclipse",
        "boss_name": "Shadow Lord",
        "accent": (244, 68, 68),
        "sky_top": (24, 6, 12),
        "sky_bottom": (64, 14, 22),
        "fog_color": (126, 26, 36),
        "ambient_tint": (42, 10, 16),
        "description": "Crimson storm skies, molten lava chasms, floating bastions, and dark energy.",
    },
]
