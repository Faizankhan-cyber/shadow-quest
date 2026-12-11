# SHADOW QUEST — Dark Fantasy Adventure

A 2D dark-fantasy action platformer featuring **The Night Wanderer**, four unique realms, custom pixel-art sprite sheets, multi-layer parallax environments, arcane combat, and four multi-phase boss fights.

- **Play Online (Vercel Web Edition):** https://shadow-quest-one.vercel.app
- **Desktop Edition:** Python 3.14 + `pygame-ce`

---

## Features

- **The Night Wanderer** — Original hooded dark-fantasy warrior with glowing cyan eyes, flowing cloak, silver sword, subtle arcane aura, and 8 animations (`idle`, `walk`, `run`, `jump`, `fall`, `attack`, `hurt`, `death`).
- **Responsive Platforming** — Walking, sprinting, jumping, double jumping, coyote time, jump buffering, and smooth lookahead camera with screen shake.
- **Melee & Arcane Combat** — Fast sword slashes, regenerating magic energy for glowing Arcane Bolts, hit sparks, floating damage numbers, and temporary **Shadow Surge** power-ups.
- **Four Distinct Worlds & Bosses** — Unique tilesets, parallax layers, animated props, environmental hazards, world-specific enemies, and multi-pattern boss arenas.
- **Progression & Auto-Save** — Level Select screen with Locked / Unlocked / Completed states, boss-defeat unlocking, coin tracking, and replayability.
- **Lightweight Performance** — Built to run smoothly at 60 FPS even on 4 GB RAM Windows laptops.

---

## The Four Realms

| World | Realm | Atmosphere & Enemies | Boss |
| :--- | :--- | :--- | :--- |
| **1** | **Enchanted Forest** | Ancient trees, glowing mushrooms, hanging vines, ruins · *Root Stalker, Forest Wisp* | **Forest Guardian** |
| **2** | **Forgotten Castle** | Moonlit gothic towers, torches, chains, banners · *Skeleton Guard, Gargoyle* | **Cursed Knight** |
| **3** | **Crystal Caverns** | Luminous purple/blue crystals, subterranean lakes · *Crystal Golem, Shard Bat* | **Crystal Beast** |
| **4** | **Shadow Fortress** | Crimson storm sky, molten lava, floating obsidian bastions · *Hell Knight, Shadow Wraith* | **Shadow Lord** *(Final Boss)* |

---

## Controls

| Input | Action |
| :--- | :--- |
| `A` / `D` or `←` / `→` | Move |
| `Shift` | Sprint |
| `Space` (or `W` / `↑`) | Jump / Double Jump |
| `Left Click` or `J` | Sword Attack |
| `Right Click` or `K` | Arcane Bolt (Magic) |
| `Q` | Drink Health Potion |
| `ESC` | Pause Menu |

---

## Run Locally (Desktop — Python + Pygame-ce)

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- `pygame-ce` and `numpy`

### Setup & Launch
```bash
git clone https://github.com/Faizankhan-cyber/shadow-quest.git
cd shadow-quest
pip install -r requirements.txt
python run_game.py
```

---

## Project Structure

```text
shadow-quest/
├── run_game.py               # Desktop launcher
├── index.html                # Browser Web Edition entry point
├── vercel.json               # Vercel static deployment config
├── requirements.txt          # Python dependencies
├── web/                      # HTML5 Canvas Web Edition (shares assets)
│   ├── game.js
│   └── style.css
└── shadow_quest/             # Python + Pygame-ce Desktop Edition
    ├── main.py               # Game loop & state machine
    ├── settings.py           # Constants, physics, controls, world metadata
    ├── player.py             # The Night Wanderer
    ├── enemies.py            # 8 world-specific enemy types
    ├── bosses.py             # 4 multi-phase boss fights
    ├── levels.py             # 4 handcrafted worlds & parallax/props
    ├── collectibles.py       # Coins, potions, magic orbs, power-ups
    ├── camera.py             # Smooth camera & screen shake
    ├── effects.py            # Particles, projectiles, floating combat text
    ├── ui.py                 # Menus, HUD, pause, victory & game-over screens
    ├── save_system.py        # Automatic JSON save/load
    ├── asset_generator.py    # Pixel-art sprite sheet & WAV audio generator
    ├── assets_loader.py      # Runtime asset cache
    └── assets/               # Generated sprites, tiles, backgrounds & sounds
```
