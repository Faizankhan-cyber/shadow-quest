"""Procedural pixel-art sprite sheet, tile, parallax background, and audio asset generator.

Generates cohesive dark-fantasy PNG sprite sheets, world tiles, parallax layers,
and synthesized WAV sound effects / ambient tracks into shadow_quest/assets/.
Runs once (cached via asset_version.txt) so startup stays fast on 4 GB RAM laptops.
"""
from __future__ import annotations

import math
import random
import wave
from pathlib import Path

import numpy as np
import pygame

from shadow_quest.settings import (
    ASSETS_DIR,
    BACKGROUNDS_DIR,
    IMAGES_DIR,
    SOUNDS_DIR,
    SPRITES_DIR,
    TILE_SIZE,
)

ASSET_VERSION = "1.0.0"


def _ensure_dirs() -> None:
    for d in (ASSETS_DIR, SPRITES_DIR, IMAGES_DIR, BACKGROUNDS_DIR, SOUNDS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def _scale_pixel_art(surf: pygame.Surface, scale: int = 2) -> pygame.Surface:
    return pygame.transform.scale(surf, (surf.get_width() * scale, surf.get_height() * scale))


def _draw_glow(surf: pygame.Surface, cx: int, cy: int, radius: int, color: tuple[int, int, int], max_alpha: int = 120) -> None:
    glow = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
    for r in range(radius, 0, -1):
        alpha = int(max_alpha * ((1.0 - r / radius) ** 1.8))
        pygame.draw.circle(glow, (*color, alpha), (radius + 1, radius + 1), r)
    surf.blit(glow, (cx - radius - 1, cy - radius - 1))


# ---------------------------------------------------------------------------
# 1. PLAYER SPRITE SHEET — THE NIGHT WANDERER
# Rows (8 states, 6 frames each -> 48x48 pixel art scaled 2x -> 96x96 per frame)
# Row 0: idle (4 frames)
# Row 1: walk (6 frames)
# Row 2: run (6 frames)
# Row 3: jump (3 frames)
# Row 4: fall (3 frames)
# Row 5: attack (5 frames)
# Row 6: hurt (3 frames)
# Row 7: death (6 frames)
# ---------------------------------------------------------------------------

def _draw_night_wanderer_frame(state: str, frame: int) -> pygame.Surface:
    """Draw a single 48x48 pixel-art frame of The Night Wanderer, then scale 2x to 96x96."""
    w, h = 48, 48
    s = pygame.Surface((w, h), pygame.SRCALPHA)

    # Palette
    outline = (10, 11, 18)
    cloak_dark = (22, 24, 38)
    cloak_mid = (36, 40, 62)
    cloak_light = (56, 62, 92)
    armor_dark = (42, 48, 66)
    armor_mid = (72, 82, 108)
    armor_hi = (118, 134, 168)
    hood_shadow = (10, 12, 22)
    eye_cyan = (88, 242, 255)
    aura_cyan = (52, 198, 255)
    sword_dark = (116, 128, 152)
    sword_mid = (188, 204, 228)
    sword_hi = (238, 246, 255)
    hilt_gold = (196, 158, 84)
    boot_col = (26, 28, 40)

    # Compute pose parameters
    bob = 0
    lean = 0
    cloak_sway = 0
    leg_l = 0
    leg_r = 0
    sword_angle = -25  # idle resting back/side
    sword_swing = -1
    hurt_flash = False
    death_prog = 0.0

    if state == "idle":
        bob = [0, 1, 1, 0][frame % 4]
        cloak_sway = [-1, 0, 1, 0][frame % 4]
        sword_angle = -20 + [0, 2, 1, -1][frame % 4]
    elif state == "walk":
        cycle = [0, 1, 2, 1, 0, -1][frame % 6]
        bob = 0 if frame % 3 != 1 else -1
        leg_l = [-3, -1, 2, 3, 1, -2][frame % 6]
        leg_r = [3, 1, -2, -3, -1, 2][frame % 6]
        cloak_sway = -2 - (cycle // 2)
        sword_angle = -25 + cycle * 4
    elif state == "run":
        lean = 3
        bob = [-1, 0, 1, -1, 0, 1][frame % 6]
        leg_l = [-5, -2, 3, 5, 2, -3][frame % 6]
        leg_r = [5, 2, -3, -5, -2, 3][frame % 6]
        cloak_sway = -5 - (frame % 2)
        sword_angle = -48 + (frame % 3) * 4
    elif state == "jump":
        bob = -2
        lean = 1
        leg_l = -2
        leg_r = 3
        cloak_sway = -3 + frame
        sword_angle = -35
    elif state == "fall":
        bob = -1
        lean = -1
        leg_l = 2
        leg_r = -2
        cloak_sway = -5 - (frame % 2)
        sword_angle = -55
    elif state == "attack":
        lean = [0, 2, 4, 3, 1][frame % 5]
        cloak_sway = [-2, -4, -6, -4, -2][frame % 5]
        sword_swing = frame % 5
        leg_l = -3
        leg_r = 3
    elif state == "hurt":
        lean = -3 + frame
        bob = 1
        cloak_sway = 3
        hurt_flash = (frame % 2 == 0)
        sword_angle = -60
    elif state == "death":
        death_prog = min(1.0, frame / 5.0)
        lean = int(-6 * death_prog)
        bob = int(14 * death_prog)
        cloak_sway = int(5 * death_prog)

    cx = 22 + lean
    base_y = 43

    # Subtle magical blue aura behind warrior (dimmed when dying)
    aura_alpha = int(52 * (1.0 - death_prog))
    if aura_alpha > 8:
        aura_r = 13 + (frame % 2)
        _draw_glow(s, cx, 26 + bob, aura_r, aura_cyan, aura_alpha)

    if state == "death" and frame >= 4:
        # Fallen cloak & sword on ground
        pygame.draw.ellipse(s, outline, (8, 36, 30, 10))
        pygame.draw.ellipse(s, cloak_dark, (9, 37, 28, 8))
        pygame.draw.ellipse(s, cloak_mid, (12, 38, 18, 5))
        # Fallen silver sword
        pygame.draw.line(s, sword_mid, (26, 42), (43, 40), 2)
        pygame.draw.line(s, hilt_gold, (24, 40), (27, 44), 2)
        if frame == 4:
            # Fading cyan eye glint
            s.set_at((15, 39), (60, 180, 220))
        return _scale_pixel_art(s, 2)

    # Flowing cloak back layer
    cloak_pts = [
        (cx - 5, 16 + bob),
        (cx + 4, 16 + bob),
        (cx + 5 + cloak_sway // 2, 34 + bob),
        (cx - 4 + cloak_sway, 39 + bob),
        (cx - 10 + cloak_sway, 37 + bob),
        (cx - 9 + cloak_sway // 2, 24 + bob),
    ]
    pygame.draw.polygon(s, outline, [(x - 1, y) for x, y in cloak_pts])
    pygame.draw.polygon(s, cloak_dark, cloak_pts)
    # Cloak highlights & tattered hem
    pygame.draw.polygon(
        s,
        cloak_mid,
        [
            (cx - 4, 18 + bob),
            (cx + 1, 18 + bob),
            (cx - 1 + cloak_sway // 2, 34 + bob),
            (cx - 7 + cloak_sway, 35 + bob),
        ],
    )
    pygame.draw.line(s, cloak_light, (cx - 4, 19 + bob), (cx - 6 + cloak_sway // 2, 31 + bob), 1)

    # Legs & armored boots
    hip_y = 32 + bob
    # Back leg
    bx_foot = cx - 2 + leg_l
    pygame.draw.line(s, outline, (cx - 2, hip_y), (bx_foot, base_y - 2), 4)
    pygame.draw.line(s, armor_dark, (cx - 2, hip_y), (bx_foot, base_y - 2), 2)
    pygame.draw.rect(s, boot_col, (bx_foot - 2, base_y - 3, 5, 3))
    # Front leg
    fx_foot = cx + 2 + leg_r
    pygame.draw.line(s, outline, (cx + 2, hip_y), (fx_foot, base_y - 2), 4)
    pygame.draw.line(s, armor_mid, (cx + 2, hip_y), (fx_foot, base_y - 2), 2)
    pygame.draw.rect(s, armor_dark, (fx_foot - 2, base_y - 3, 5, 3))
    s.set_at((fx_foot + 1, base_y - 3), armor_hi)

    # Armored torso & shoulder pauldron
    torso_rect = pygame.Rect(cx - 5, 19 + bob, 10, 14)
    pygame.draw.rect(s, outline, torso_rect.inflate(2, 2))
    pygame.draw.rect(s, armor_dark, torso_rect)
    pygame.draw.rect(s, armor_mid, (cx - 3, 20 + bob, 6, 10))
    # Chest rune / belt detail
    pygame.draw.line(s, armor_hi, (cx - 2, 21 + bob), (cx + 2, 21 + bob), 1)
    pygame.draw.rect(s, hilt_gold, (cx - 4, 30 + bob, 8, 2))
    s.set_at((cx, 25 + bob), eye_cyan)  # subtle cyan core rune on armor
    # Shoulder pauldron
    pygame.draw.ellipse(s, outline, (cx - 7, 17 + bob, 8, 6))
    pygame.draw.ellipse(s, armor_mid, (cx - 6, 18 + bob, 6, 4))
    pygame.draw.line(s, armor_hi, (cx - 5, 18 + bob), (cx - 2, 18 + bob), 1)

    # Cloak scarf / cowl collar
    pygame.draw.polygon(
        s,
        cloak_mid,
        [(cx - 6, 17 + bob), (cx + 6, 17 + bob), (cx + 4, 21 + bob), (cx - 5, 21 + bob)],
    )

    # Black Hood & Glowing Cyan Eyes
    hood_pts = [
        (cx - 6, 17 + bob),
        (cx - 7, 11 + bob),
        (cx - 3, 7 + bob),
        (cx + 3, 7 + bob),
        (cx + 6, 11 + bob),
        (cx + 5, 17 + bob),
    ]
    pygame.draw.polygon(s, outline, [(x, y) for x, y in hood_pts])
    pygame.draw.polygon(s, cloak_dark, [(x, y) for x, y in hood_pts])
    pygame.draw.line(s, cloak_light, (cx - 3, 8 + bob), (cx + 2, 8 + bob), 1)
    pygame.draw.line(s, cloak_mid, (cx - 5, 11 + bob), (cx - 4, 16 + bob), 1)
    # Deep shadow inside hood
    pygame.draw.rect(s, hood_shadow, (cx - 2, 11 + bob, 7, 6))
    # Glowing cyan-blue eyes
    s.set_at((cx + 1, 13 + bob), eye_cyan)
    s.set_at((cx + 2, 13 + bob), (200, 255, 255))
    s.set_at((cx + 4, 13 + bob), eye_cyan)
    _draw_glow(s, cx + 2, 13 + bob, 4, eye_cyan, 90)

    # Silver Sword & Arm
    hand_x = cx + 4
    hand_y = 25 + bob
    if sword_swing >= 0:
        # Dynamic 5-frame sword slash arc
        angles = [125, 55, -5, -45, -25]
        ang = math.radians(angles[sword_swing])
        length = 17
        tip_x = int(hand_x + math.cos(ang) * length)
        tip_y = int(hand_y - math.sin(ang) * length)
        # Draw glowing slash crescent on active frames (1, 2, 3)
        if sword_swing in (1, 2, 3):
            arc_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            arc_rect = pygame.Rect(cx - 6, 6 + bob, 32, 32)
            start_a = -0.9 if sword_swing >= 2 else 0.1
            end_a = 1.35 if sword_swing <= 2 else 0.35
            pygame.draw.arc(arc_surf, (72, 224, 255, 170), arc_rect, start_a, end_a, 4)
            pygame.draw.arc(arc_surf, (220, 250, 255, 210), arc_rect.inflate(-3, -3), start_a, end_a, 2)
            s.blit(arc_surf, (0, 0))
        # Blade
        pygame.draw.line(s, outline, (hand_x, hand_y), (tip_x, tip_y), 4)
        pygame.draw.line(s, sword_mid, (hand_x, hand_y), (tip_x, tip_y), 2)
        pygame.draw.line(s, sword_hi, (hand_x, hand_y), (tip_x, tip_y), 1)
        # Crossguard
        gx = int(hand_x + math.cos(ang) * 3)
        gy = int(hand_y - math.sin(ang) * 3)
        px = int(-math.sin(ang) * 3)
        py = int(-math.cos(ang) * 3)
        pygame.draw.line(s, hilt_gold, (gx - px, gy - py), (gx + px, gy + py), 2)
    else:
        ang = math.radians(sword_angle)
        length = 15
        tip_x = int(hand_x + math.cos(ang) * length)
        tip_y = int(hand_y - math.sin(ang) * length)
        pygame.draw.line(s, outline, (hand_x, hand_y), (tip_x, tip_y), 3)
        pygame.draw.line(s, sword_dark, (hand_x, hand_y), (tip_x, tip_y), 2)
        pygame.draw.line(s, sword_hi, (hand_x, hand_y), (tip_x, tip_y), 1)
        pygame.draw.circle(s, hilt_gold, (hand_x + 1, hand_y), 2)

    # Hurt flash tint
    if hurt_flash:
        flash = pygame.Surface((w, h), pygame.SRCALPHA)
        flash.fill((255, 80, 90, 120))
        s.blit(flash, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)

    return _scale_pixel_art(s, 2)


def generate_player_spritesheet() -> None:
    states = [
        ("idle", 4),
        ("walk", 6),
        ("run", 6),
        ("jump", 3),
        ("fall", 3),
        ("attack", 5),
        ("hurt", 3),
        ("death", 6),
    ]
    fw, fh = 96, 96
    cols = 6
    rows = len(states)
    sheet = pygame.Surface((fw * cols, fh * rows), pygame.SRCALPHA)
    for r, (state, count) in enumerate(states):
        for c in range(count):
            frame_surf = _draw_night_wanderer_frame(state, c)
            sheet.blit(frame_surf, (c * fw, r * fh))
    pygame.image.save(sheet, str(SPRITES_DIR / "player_sheet.png"))


# ---------------------------------------------------------------------------
# 2. ENEMY SPRITESHEETS (8 unique enemies — 2 per world, 4 frames each)
# Frame size: 36x36 pixel art scaled 2x -> 72x72
# ---------------------------------------------------------------------------

def _draw_enemy_frame(kind: str, frame: int) -> pygame.Surface:
    w, h = 36, 36
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    bob = [0, -1, 0, 1][frame % 4]
    step = [-2, 0, 2, 0][frame % 4]
    wing = [-4, 1, 4, 1][frame % 4]
    outline = (10, 10, 16)

    if kind == "root_stalker":
        # Forest melee monster: gnarled wooden humanoid with glowing green eyes & mossy horns
        _draw_glow(s, 18, 16 + bob, 11, (64, 210, 110), 45)
        # Legs
        pygame.draw.line(s, (42, 28, 18), (15, 24), (13 + step, 33), 3)
        pygame.draw.line(s, (58, 38, 24), (21, 24), (23 - step, 33), 3)
        # Bark torso
        pygame.draw.polygon(s, outline, [(10, 11 + bob), (26, 11 + bob), (24, 26 + bob), (12, 26 + bob)])
        pygame.draw.polygon(s, (66, 44, 28), [(11, 12 + bob), (25, 12 + bob), (23, 25 + bob), (13, 25 + bob)])
        pygame.draw.line(s, (96, 66, 42), (14, 13 + bob), (15, 24 + bob), 2)
        # Mossy branch horns
        pygame.draw.line(s, (54, 36, 22), (12, 11 + bob), (8, 5 + bob), 2)
        pygame.draw.line(s, (54, 36, 22), (24, 11 + bob), (28, 5 + bob), 2)
        pygame.draw.circle(s, (62, 168, 88), (18, 10 + bob), 4)
        # Clawed branch arms
        pygame.draw.line(s, (58, 38, 24), (11, 16 + bob), (6, 21 + bob - step // 2), 2)
        pygame.draw.line(s, (58, 38, 24), (25, 16 + bob), (30, 21 + bob + step // 2), 2)
        # Glowing green eyes
        s.set_at((16, 16 + bob), (120, 255, 140))
        s.set_at((20, 16 + bob), (120, 255, 140))
        s.set_at((21, 16 + bob), (210, 255, 220))

    elif kind == "forest_wisp":
        # Forest floating spore/wisp spirit with tendrils & glowing emerald core
        _draw_glow(s, 18, 16 + bob * 2, 13, (78, 236, 138), 85)
        # Tendrils
        for dx in (-4, 0, 4):
            pygame.draw.line(s, (42, 132, 78), (18 + dx, 20 + bob * 2), (18 + dx + step // 2, 29 + bob), 2)
        # Hooded spirit body
        pygame.draw.circle(s, (24, 58, 42), (18, 16 + bob * 2), 7)
        pygame.draw.circle(s, (52, 168, 102), (18, 15 + bob * 2), 5)
        pygame.draw.circle(s, (168, 255, 198), (19, 14 + bob * 2), 2)
        s.set_at((17, 15 + bob * 2), (12, 30, 22))
        s.set_at((21, 15 + bob * 2), (12, 30, 22))

    elif kind == "skeleton_guard":
        # Castle armored skeleton warrior with rusty shield & blade
        # Legs
        pygame.draw.line(s, (196, 190, 178), (15, 24), (13 + step, 33), 2)
        pygame.draw.line(s, (196, 190, 178), (21, 24), (23 - step, 33), 2)
        # Rusted chestplate & tattered red cape
        pygame.draw.polygon(s, (96, 24, 34), [(10, 14 + bob), (16, 14 + bob), (12, 28 + bob), (7, 27 + bob)])
        pygame.draw.rect(s, outline, (13, 14 + bob, 10, 11))
        pygame.draw.rect(s, (88, 86, 98), (14, 15 + bob, 8, 9))
        pygame.draw.line(s, (148, 82, 54), (15, 17 + bob), (21, 21 + bob), 1)  # rust streak
        # Skull + iron helm
        pygame.draw.circle(s, (212, 206, 192), (18, 10 + bob), 5)
        pygame.draw.arc(s, (74, 78, 94), (12, 4 + bob, 12, 10), 0.1, 3.0, 3)
        # Glowing red eyes
        s.set_at((17, 10 + bob), (255, 58, 68))
        s.set_at((20, 10 + bob), (255, 58, 68))
        # Rusty sword
        pygame.draw.line(s, (176, 182, 194), (23, 20 + bob), (32, 12 + bob + step // 2), 2)
        pygame.draw.line(s, (146, 98, 52), (21, 18 + bob), (25, 22 + bob), 2)

    elif kind == "gargoyle":
        # Castle winged stone demon with glowing crimson eyes
        _draw_glow(s, 18, 16 + bob, 10, (210, 56, 72), 45)
        # Bat wings
        pygame.draw.polygon(s, (46, 48, 64), [(14, 15 + bob), (4, 9 + wing), (7, 20 + bob)])
        pygame.draw.polygon(s, (46, 48, 64), [(22, 15 + bob), (32, 9 + wing), (29, 20 + bob)])
        pygame.draw.line(s, (82, 86, 108), (14, 15 + bob), (4, 9 + wing), 1)
        pygame.draw.line(s, (82, 86, 108), (22, 15 + bob), (32, 9 + wing), 1)
        # Stone body
        pygame.draw.ellipse(s, outline, (12, 12 + bob, 12, 15))
        pygame.draw.ellipse(s, (78, 82, 98), (13, 13 + bob, 10, 13))
        # Horns
        pygame.draw.line(s, (108, 112, 128), (15, 11 + bob), (12, 6 + bob), 2)
        pygame.draw.line(s, (108, 112, 128), (21, 11 + bob), (24, 6 + bob), 2)
        # Red eyes
        s.set_at((16, 15 + bob), (255, 64, 78))
        s.set_at((20, 15 + bob), (255, 64, 78))

    elif kind == "crystal_golem":
        # Caverns heavy crystal-armored brute
        _draw_glow(s, 18, 18 + bob, 13, (162, 84, 255), 55)
        # Thick legs
        pygame.draw.rect(s, (46, 38, 74), (12 + step // 2, 24, 5, 10))
        pygame.draw.rect(s, (46, 38, 74), (19 - step // 2, 24, 5, 10))
        # Stone & crystal torso
        pygame.draw.polygon(s, outline, [(9, 10 + bob), (27, 10 + bob), (25, 25 + bob), (11, 25 + bob)])
        pygame.draw.polygon(s, (62, 52, 96), [(10, 11 + bob), (26, 11 + bob), (24, 24 + bob), (12, 24 + bob)])
        # Glowing purple crystal spikes on shoulders & chest
        pygame.draw.polygon(s, (176, 98, 255), [(10, 11 + bob), (6, 4 + bob), (14, 10 + bob)])
        pygame.draw.polygon(s, (122, 198, 255), [(26, 11 + bob), (30, 4 + bob), (22, 10 + bob)])
        pygame.draw.polygon(s, (216, 168, 255), [(18, 14 + bob), (15, 19 + bob), (18, 23 + bob), (21, 19 + bob)])
        # Glowing eyes
        s.set_at((16, 13 + bob), (120, 236, 255))
        s.set_at((20, 13 + bob), (120, 236, 255))

    elif kind == "shard_bat":
        # Caverns flying crystal bat
        _draw_glow(s, 18, 17 + bob, 12, (132, 112, 255), 75)
        pygame.draw.polygon(s, (92, 54, 164), [(15, 16 + bob), (3, 10 + wing), (8, 22 + bob)])
        pygame.draw.polygon(s, (92, 54, 164), [(21, 16 + bob), (33, 10 + wing), (28, 22 + bob)])
        pygame.draw.polygon(s, (172, 118, 255), [(15, 16 + bob), (7, 13 + wing), (11, 19 + bob)])
        pygame.draw.polygon(s, (172, 118, 255), [(21, 16 + bob), (29, 13 + wing), (25, 19 + bob)])
        pygame.draw.polygon(s, (56, 36, 98), [(18, 11 + bob), (23, 17 + bob), (18, 23 + bob), (13, 17 + bob)])
        s.set_at((16, 16 + bob), (120, 245, 255))
        s.set_at((20, 16 + bob), (120, 245, 255))

    elif kind == "shadow_wraith":
        # Fortress hovering dark reaper with red eyes & shadow scythe
        _draw_glow(s, 18, 17 + bob * 2, 13, (226, 44, 62), 65)
        # Tattered dark robe
        pygame.draw.polygon(
            s,
            (18, 12, 24),
            [(18, 7 + bob), (25, 14 + bob), (24 + step // 2, 31 + bob), (12 - step // 2, 31 + bob), (11, 14 + bob)],
        )
        pygame.draw.polygon(s, (38, 20, 44), [(18, 9 + bob), (22, 15 + bob), (20, 28 + bob), (14, 28 + bob)])
        # Crimson eyes
        s.set_at((16, 13 + bob), (255, 54, 64))
        s.set_at((20, 13 + bob), (255, 54, 64))
        # Shadow blade
        pygame.draw.line(s, (88, 26, 38), (24, 24 + bob), (30, 8 + bob), 2)
        pygame.draw.arc(s, (242, 74, 86), (22, 5 + bob, 12, 10), 0.3, 2.7, 2)

    elif kind == "hell_knight":
        # Fortress obsidian-armored sentinel with molten fissures
        _draw_glow(s, 18, 18 + bob, 12, (255, 76, 48), 55)
        pygame.draw.rect(s, (26, 18, 26), (13 + step // 2, 24, 4, 10))
        pygame.draw.rect(s, (26, 18, 26), (19 - step // 2, 24, 4, 10))
        pygame.draw.rect(s, outline, (11, 11 + bob, 14, 15))
        pygame.draw.rect(s, (38, 26, 38), (12, 12 + bob, 12, 13))
        # Molten crack
        pygame.draw.line(s, (255, 92, 42), (16, 16 + bob), (20, 22 + bob), 2)
        # Horned helm
        pygame.draw.rect(s, (46, 32, 44), (13, 6 + bob, 10, 7))
        pygame.draw.line(s, (218, 66, 56), (13, 7 + bob), (9, 3 + bob), 2)
        pygame.draw.line(s, (218, 66, 56), (23, 7 + bob), (27, 3 + bob), 2)
        s.set_at((16, 10 + bob), (255, 80, 50))
        s.set_at((20, 10 + bob), (255, 80, 50))
        # Greatsword
        pygame.draw.line(s, (244, 78, 56), (25, 22 + bob), (33, 9 + bob), 2)

    return _scale_pixel_art(s, 2)


ENEMY_KINDS = [
    "root_stalker",
    "forest_wisp",
    "skeleton_guard",
    "gargoyle",
    "crystal_golem",
    "shard_bat",
    "shadow_wraith",
    "hell_knight",
]


def generate_enemy_spritesheet() -> None:
    fw, fh = 72, 72
    sheet = pygame.Surface((fw * 4, fh * len(ENEMY_KINDS)), pygame.SRCALPHA)
    for r, kind in enumerate(ENEMY_KINDS):
        for c in range(4):
            sheet.blit(_draw_enemy_frame(kind, c), (c * fw, r * fh))
    pygame.image.save(sheet, str(SPRITES_DIR / "enemies_sheet.png"))


# ---------------------------------------------------------------------------
# 3. BOSS SPRITESHEETS (4 unique bosses, 4 frames each: idle, idle2, windup, attack)
# Pixel art 72x72 scaled 2x -> 144x144 (Shadow Lord 84x84 -> 168x168)
# ---------------------------------------------------------------------------

def _draw_boss_frame(boss_key: str, frame: int) -> pygame.Surface:
    is_final = boss_key == "fortress"
    w, h = (84, 84) if is_final else (72, 72)
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    bob = [0, -2, -1, 1][frame % 4]
    attacking = frame in (2, 3)
    outline = (8, 8, 14)

    if boss_key == "forest":
        # FOREST GUARDIAN: Twisted ancient treant with branch arms, glowing green eyes & root tendrils
        _draw_glow(s, 36, 36 + bob, 28, (64, 224, 118), 65 if not attacking else 110)
        # Root legs
        for rx in (22, 30, 42, 50):
            pygame.draw.line(s, (46, 30, 18), (36, 52 + bob), (rx, 68), 5)
            pygame.draw.line(s, (74, 50, 30), (36, 52 + bob), (rx, 67), 2)
        # Twisted wooden trunk
        trunk = [(20, 22 + bob), (52, 22 + bob), (48, 56 + bob), (24, 56 + bob)]
        pygame.draw.polygon(s, outline, trunk)
        pygame.draw.polygon(s, (62, 40, 24), [(22, 24 + bob), (50, 24 + bob), (46, 54 + bob), (26, 54 + bob)])
        # Bark grain & glowing emerald runes
        for gx in (28, 36, 44):
            pygame.draw.line(s, (94, 64, 38), (gx, 26 + bob), (gx - 2, 52 + bob), 2)
        pygame.draw.polygon(s, (92, 248, 142), [(36, 36 + bob), (32, 43 + bob), (36, 49 + bob), (40, 43 + bob)])
        # Crown of branches & foliage
        pygame.draw.line(s, (56, 36, 22), (24, 22 + bob), (12, 8 + bob), 4)
        pygame.draw.line(s, (56, 36, 22), (48, 22 + bob), (60, 8 + bob), 4)
        pygame.draw.line(s, (56, 36, 22), (36, 20 + bob), (36, 6 + bob), 4)
        for lx, ly, lr in ((16, 12, 8), (36, 10, 11), (56, 12, 8), (26, 16, 8), (46, 16, 8)):
            pygame.draw.circle(s, (26, 78, 44), (lx, ly + bob), lr)
            pygame.draw.circle(s, (46, 134, 72), (lx - 1, ly - 1 + bob), lr - 3)
        # Branch arms
        arm_dy = -10 if frame == 2 else (8 if frame == 3 else 0)
        pygame.draw.line(s, (56, 36, 22), (22, 32 + bob), (6, 42 + bob + arm_dy), 5)
        pygame.draw.line(s, (56, 36, 22), (50, 32 + bob), (66, 42 + bob + arm_dy), 5)
        # Glowing green eyes
        pygame.draw.rect(s, (124, 255, 148), (28, 28 + bob, 5, 3))
        pygame.draw.rect(s, (124, 255, 148), (39, 28 + bob, 5, 3))
        _draw_glow(s, 36, 29 + bob, 10, (92, 255, 142), 80)

    elif boss_key == "castle":
        # CURSED KNIGHT: Towering rusted plate armor, crimson eyes, tattered cape, huge greatsword
        _draw_glow(s, 36, 34 + bob, 26, (214, 48, 66), 55 if not attacking else 105)
        # Tattered crimson cape
        pygame.draw.polygon(s, (78, 18, 28), [(22, 20 + bob), (50, 20 + bob), (56, 64), (16, 64)])
        # Armored greaves
        pygame.draw.rect(s, (54, 56, 70), (24, 48 + bob, 9, 20))
        pygame.draw.rect(s, (54, 56, 70), (39, 48 + bob, 9, 20))
        # Massive plate torso & pauldrons
        pygame.draw.rect(s, outline, (20, 20 + bob, 32, 30))
        pygame.draw.rect(s, (76, 78, 94), (22, 22 + bob, 28, 26))
        pygame.draw.line(s, (136, 74, 46), (24, 26 + bob), (44, 42 + bob), 3)  # rust
        pygame.draw.ellipse(s, (92, 94, 112), (12, 18 + bob, 16, 12))
        pygame.draw.ellipse(s, (92, 94, 112), (44, 18 + bob, 16, 12))
        # Crowned dark helm
        pygame.draw.rect(s, outline, (26, 7 + bob, 20, 15))
        pygame.draw.rect(s, (66, 68, 84), (28, 9 + bob, 16, 12))
        # Broken crown spikes
        for sx in (28, 34, 40):
            pygame.draw.polygon(s, (168, 134, 68), [(sx, 9 + bob), (sx + 2, 3 + bob), (sx + 4, 9 + bob)])
        # Visor slit + glowing red eyes
        pygame.draw.rect(s, (12, 10, 16), (29, 14 + bob, 14, 3))
        pygame.draw.rect(s, (255, 52, 68), (31, 14 + bob, 3, 2))
        pygame.draw.rect(s, (255, 52, 68), (38, 14 + bob, 3, 2))
        # Huge greatsword
        if frame == 2:
            # Raised overhead
            pygame.draw.line(s, (186, 194, 212), (50, 28 + bob), (56, 2), 5)
            pygame.draw.line(s, (242, 82, 92), (50, 28 + bob), (56, 2), 2)
        elif frame == 3:
            # Heavy slam forward
            pygame.draw.line(s, (186, 194, 212), (26, 36 + bob), (4, 56), 5)
            pygame.draw.line(s, (255, 92, 92), (26, 36 + bob), (4, 56), 2)
        else:
            pygame.draw.line(s, (166, 174, 194), (52, 34 + bob), (66, 12 + bob), 5)
            pygame.draw.line(s, (226, 232, 244), (52, 34 + bob), (66, 12 + bob), 2)

    elif boss_key == "caverns":
        # CRYSTAL BEAST: Hulking crystalline monster, purple arcane core, huge claws
        _draw_glow(s, 36, 36 + bob, 30, (176, 92, 255), 80 if not attacking else 135)
        # Crystal back spines
        spines = [
            [(22, 24 + bob), (12, 6 + bob), (30, 18 + bob)],
            [(36, 20 + bob), (36, 3 + bob), (44, 20 + bob)],
            [(50, 24 + bob), (60, 6 + bob), (42, 18 + bob)],
        ]
        for sp in spines:
            pygame.draw.polygon(s, (148, 76, 244), sp)
            pygame.draw.polygon(s, (214, 168, 255), [sp[0], sp[1], ((sp[0][0] + sp[2][0]) // 2, sp[2][1])])
        # Hulking rocky-crystal body
        body = [(16, 24 + bob), (56, 24 + bob), (60, 48 + bob), (48, 64), (24, 64), (12, 48 + bob)]
        pygame.draw.polygon(s, outline, body)
        pygame.draw.polygon(s, (56, 38, 96), [(x + (2 if x < 36 else -2), y) for x, y in body])
        # Glowing arcane core
        pygame.draw.polygon(s, (206, 134, 255), [(36, 34 + bob), (27, 45 + bob), (36, 55 + bob), (45, 45 + bob)])
        pygame.draw.polygon(s, (242, 224, 255), [(36, 39 + bob), (32, 45 + bob), (36, 50 + bob), (40, 45 + bob)])
        # Large crystal claws
        claw_shift = -6 if frame == 2 else (6 if frame == 3 else 0)
        pygame.draw.polygon(s, (124, 206, 255), [(14, 42 + bob), (3, 52 + bob + claw_shift), (16, 56 + bob)])
        pygame.draw.polygon(s, (124, 206, 255), [(58, 42 + bob), (69, 52 + bob + claw_shift), (56, 56 + bob)])
        # Fierce eyes
        pygame.draw.polygon(s, (118, 242, 255), [(25, 28 + bob), (33, 31 + bob), (27, 33 + bob)])
        pygame.draw.polygon(s, (118, 242, 255), [(47, 28 + bob), (39, 31 + bob), (45, 33 + bob)])

    else:
        # SHADOW LORD (Final Boss): Massive winged shadow overlord, dark armor, red eyes, eclipse halo
        _draw_glow(s, 42, 38 + bob, 36, (236, 36, 58), 85 if not attacking else 145)
        # Eclipse ring behind head
        pygame.draw.circle(s, (186, 28, 48), (42, 24 + bob), 18, 2)
        # Huge shadow wings
        wing_y = -8 if frame == 2 else (4 if frame == 3 else 0)
        pygame.draw.polygon(
            s,
            (22, 10, 26),
            [(30, 32 + bob), (4, 12 + bob + wing_y), (10, 44 + bob), (24, 52 + bob)],
        )
        pygame.draw.polygon(
            s,
            (22, 10, 26),
            [(54, 32 + bob), (80, 12 + bob + wing_y), (74, 44 + bob), (60, 52 + bob)],
        )
        pygame.draw.line(s, (188, 36, 56), (30, 32 + bob), (4, 12 + bob + wing_y), 2)
        pygame.draw.line(s, (188, 36, 56), (54, 32 + bob), (80, 12 + bob + wing_y), 2)
        # Floating shadow mantle & obsidian armor
        pygame.draw.polygon(s, outline, [(24, 24 + bob), (60, 24 + bob), (54, 76), (30, 76)])
        pygame.draw.polygon(s, (30, 18, 36), [(26, 26 + bob), (58, 26 + bob), (52, 72), (32, 72)])
        # Crimson armor ribs & core
        for ry in (36, 44, 52):
            pygame.draw.line(s, (164, 32, 52), (32, ry + bob), (52, ry + bob), 2)
        pygame.draw.circle(s, (255, 62, 72), (42, 42 + bob), 5)
        # Horned shadow crown
        pygame.draw.polygon(s, (18, 12, 24), [(32, 14 + bob), (52, 14 + bob), (50, 28 + bob), (34, 28 + bob)])
        pygame.draw.line(s, (226, 54, 68), (33, 16 + bob), (24, 4 + bob), 3)
        pygame.draw.line(s, (226, 54, 68), (51, 16 + bob), (60, 4 + bob), 3)
        # Glowing red eyes
        pygame.draw.rect(s, (255, 48, 62), (35, 20 + bob, 5, 3))
        pygame.draw.rect(s, (255, 48, 62), (44, 20 + bob, 5, 3))
        pygame.draw.rect(s, (255, 220, 220), (37, 21 + bob, 2, 1))
        pygame.draw.rect(s, (255, 220, 220), (46, 21 + bob, 2, 1))

    return _scale_pixel_art(s, 2)


def generate_boss_spritesheets() -> None:
    for boss_key in ("forest", "castle", "caverns", "fortress"):
        frames = [_draw_boss_frame(boss_key, i) for i in range(4)]
        fw, fh = frames[0].get_size()
        sheet = pygame.Surface((fw * 4, fh), pygame.SRCALPHA)
        for i, fr in enumerate(frames):
            sheet.blit(fr, (i * fw, 0))
        pygame.image.save(sheet, str(SPRITES_DIR / f"boss_{boss_key}.png"))


# ---------------------------------------------------------------------------
# 4. COLLECTIBLES SPRITESHEET (Coin, Health Potion, Magic Orb, Power-Up)
# 4 rows x 4 frames, 18x18 pixel art scaled 2x -> 36x36
# ---------------------------------------------------------------------------

def generate_collectibles_spritesheet() -> None:
    fw, fh = 36, 36
    sheet = pygame.Surface((fw * 4, fh * 4), pygame.SRCALPHA)

    for f in range(4):
        bob = [0, -1, 0, 1][f]

        # Row 0: Spinning Gold Coin
        c = pygame.Surface((18, 18), pygame.SRCALPHA)
        widths = [10, 7, 3, 7]
        cw = widths[f]
        _draw_glow(c, 9, 9, 8, (248, 200, 72), 65)
        pygame.draw.ellipse(c, (124, 86, 20), (9 - cw // 2 - 1, 3, cw + 2, 12))
        pygame.draw.ellipse(c, (242, 194, 68), (9 - cw // 2, 4, cw, 10))
        if cw >= 7:
            pygame.draw.line(c, (255, 242, 174), (8, 6), (8, 12), 1)
        sheet.blit(_scale_pixel_art(c, 2), (f * fw, 0))

        # Row 1: Crimson Health Potion
        p = pygame.Surface((18, 18), pygame.SRCALPHA)
        _draw_glow(p, 9, 10 + bob, 8, (226, 48, 72), 70)
        pygame.draw.rect(p, (148, 114, 72), (7, 2 + bob, 4, 3))
        pygame.draw.rect(p, (180, 198, 214), (6, 5 + bob, 6, 2))
        pygame.draw.circle(p, (58, 16, 26), (9, 11 + bob), 6)
        pygame.draw.circle(p, (218, 42, 66), (9, 11 + bob), 5)
        pygame.draw.circle(p, (255, 138, 152), (7, 9 + bob), 2)
        sheet.blit(_scale_pixel_art(p, 2), (f * fw, fh))

        # Row 2: Arcane Magic Orb
        m = pygame.Surface((18, 18), pygame.SRCALPHA)
        _draw_glow(m, 9, 9 + bob, 8, (64, 216, 255), 95)
        pygame.draw.circle(m, (24, 96, 156), (9, 9 + bob), 5)
        pygame.draw.circle(m, (88, 232, 255), (9, 9 + bob), 4)
        pygame.draw.circle(m, (224, 252, 255), (8, 8 + bob), 2)
        sheet.blit(_scale_pixel_art(m, 2), (f * fw, fh * 2))

        # Row 3: Shadow Relic Power-Up (Golden/Purple Rune Crystal)
        u = pygame.Surface((18, 18), pygame.SRCALPHA)
        _draw_glow(u, 9, 9 + bob, 8, (196, 104, 255), 95)
        pts = [(9, 2 + bob), (14, 9 + bob), (9, 16 + bob), (4, 9 + bob)]
        pygame.draw.polygon(u, (92, 34, 158), pts)
        pygame.draw.polygon(u, (198, 122, 255), [(9, 4 + bob), (12, 9 + bob), (9, 14 + bob), (6, 9 + bob)])
        pygame.draw.polygon(u, (255, 224, 140), [(9, 6 + bob), (10, 9 + bob), (9, 12 + bob), (8, 9 + bob)])
        sheet.blit(_scale_pixel_art(u, 2), (f * fw, fh * 3))

    pygame.image.save(sheet, str(SPRITES_DIR / "collectibles_sheet.png"))


# ---------------------------------------------------------------------------
# 5. WORLD PLATFORM TILES (4 distinct worlds, 2 tile variants each: top & fill)
# ---------------------------------------------------------------------------

def generate_world_tiles() -> None:
    ts = TILE_SIZE
    rng = random.Random(42)

    configs = {
        "forest": {
            "top": (42, 96, 56),
            "top_hi": (76, 158, 88),
            "body": (48, 34, 26),
            "body_dark": (30, 20, 16),
            "detail": (82, 58, 40),
            "glow": (88, 232, 134),
        },
        "castle": {
            "top": (78, 84, 102),
            "top_hi": (118, 126, 148),
            "body": (46, 48, 62),
            "body_dark": (28, 30, 42),
            "detail": (64, 68, 86),
            "glow": (184, 72, 78),
        },
        "caverns": {
            "top": (76, 62, 124),
            "top_hi": (146, 112, 228),
            "body": (34, 26, 58),
            "body_dark": (20, 14, 38),
            "detail": (64, 48, 104),
            "glow": (112, 212, 255),
        },
        "fortress": {
            "top": (74, 36, 42),
            "top_hi": (176, 54, 52),
            "body": (34, 20, 26),
            "body_dark": (18, 10, 14),
            "detail": (58, 30, 36),
            "glow": (255, 86, 44),
        },
    }

    for world_key, pal in configs.items():
        # Sheet of 2 tiles horizontally: [0]=surface top tile, [1]=deep fill tile
        sheet = pygame.Surface((ts * 2, ts), pygame.SRCALPHA)

        for idx in (0, 1):
            t = pygame.Surface((ts, ts), pygame.SRCALPHA)
            t.fill(pal["body"])

            # Stone/earth block masonry & organic texture
            for y in range(0, ts, 12):
                pygame.draw.line(t, pal["body_dark"], (0, y), (ts, y), 2)
                offset = 0 if (y // 12) % 2 == 0 else 16
                for x in range(offset, ts, 24):
                    pygame.draw.line(t, pal["body_dark"], (x, y), (x, y + 12), 2)
                    pygame.draw.rect(t, pal["detail"], (x + 3, y + 3, 10, 4))

            # Subtle speckles
            for _ in range(18):
                px = rng.randint(2, ts - 3)
                py = rng.randint(10 if idx == 0 else 2, ts - 3)
                t.fill(pal["body_dark"], (px, py, 2, 2))

            if idx == 0:
                # Detailed top ledge unique to each biome
                pygame.draw.rect(t, pal["top"], (0, 0, ts, 10))
                pygame.draw.line(t, pal["top_hi"], (0, 0), (ts, 0), 2)
                pygame.draw.line(t, pal["top_hi"], (0, 2), (ts, 2), 1)
                if world_key == "forest":
                    # Hanging moss tufts & glowing spore dots
                    for x in range(2, ts, 8):
                        h_tuft = rng.randint(4, 9)
                        pygame.draw.rect(t, pal["top"], (x, 8, 5, h_tuft))
                    pygame.draw.circle(t, pal["glow"], (12, 6), 2)
                    pygame.draw.circle(t, pal["glow"], (36, 5), 1)
                elif world_key == "castle":
                    # Carved gothic stone trim
                    for x in range(0, ts, 12):
                        pygame.draw.rect(t, pal["body_dark"], (x, 0, 2, 10))
                        pygame.draw.rect(t, pal["top_hi"], (x + 2, 2, 8, 2))
                elif world_key == "caverns":
                    # Embedded crystal shards along ledge
                    pygame.draw.polygon(t, pal["glow"], [(8, 10), (12, 2), (16, 10)])
                    pygame.draw.polygon(t, pal["top_hi"], [(30, 10), (35, 3), (39, 10)])
                elif world_key == "fortress":
                    # Obsidian spikes & glowing lava veins
                    pygame.draw.line(t, pal["glow"], (6, 14), (18, 26), 2)
                    pygame.draw.line(t, pal["glow"], (32, 12), (40, 24), 1)
                    for x in range(4, ts, 12):
                        pygame.draw.rect(t, (112, 46, 54), (x, 2, 6, 4))

            sheet.blit(t, (idx * ts, 0))

        pygame.image.save(sheet, str(IMAGES_DIR / f"tiles_{world_key}.png"))


# ---------------------------------------------------------------------------
# 6. PARALLAX BACKGROUNDS (4 completely different worlds, 2 layers each)
# Size: 1280x720 seamless horizontal wrap
# ---------------------------------------------------------------------------

def generate_backgrounds() -> None:
    w, h = 1280, 720
    rng = random.Random(101)

    # --- WORLD 1: ENCHANTED FOREST ---
    far = pygame.Surface((w, h), pygame.SRCALPHA)
    # Moonlit misty canopy & distant giant silhouettes
    _draw_glow(far, 980, 150, 95, (140, 235, 195), 75)
    pygame.draw.circle(far, (206, 246, 224), (980, 150), 34)
    for x in range(0, w, 90):
        tw = rng.randint(46, 84)
        th = rng.randint(360, 560)
        pygame.draw.rect(far, (12, 28, 24), (x, h - th, tw, th))
        pygame.draw.ellipse(far, (14, 34, 28), (x - 45, h - th - 45, tw + 90, 120))
    pygame.image.save(far, str(BACKGROUNDS_DIR / "bg_forest_far.png"))

    mid = pygame.Surface((w, h), pygame.SRCALPHA)
    # Ancient gnarled trees, broken stone arches, hanging vines, glowing mushrooms
    for x in (60, 310, 580, 860, 1120):
        pygame.draw.rect(mid, (20, 36, 30), (x, 110, 62, 610))
        pygame.draw.rect(mid, (28, 48, 38), (x + 12, 110, 16, 610))
        # Branches
        pygame.draw.line(mid, (20, 36, 30), (x + 30, 210), (x - 75, 130), 14)
        pygame.draw.line(mid, (20, 36, 30), (x + 30, 260), (x + 125, 165), 12)
        # Hanging vines
        for vx in range(x - 50, x + 100, 32):
            vlen = rng.randint(90, 220)
            pygame.draw.line(mid, (32, 74, 48), (vx, 160), (vx + rng.randint(-8, 8), 160 + vlen), 2)
    # Broken ruins arch
    for rx in (430, 970):
        pygame.draw.rect(mid, (36, 46, 44), (rx, 460, 28, 260))
        pygame.draw.rect(mid, (36, 46, 44), (rx + 90, 490, 28, 230))
        pygame.draw.rect(mid, (46, 58, 54), (rx - 6, 446, 128, 20))
    pygame.image.save(mid, str(BACKGROUNDS_DIR / "bg_forest_mid.png"))

    # --- WORLD 2: FORGOTTEN CASTLE ---
    far = pygame.Surface((w, h), pygame.SRCALPHA)
    # Huge pale full moon + gothic spires
    _draw_glow(far, 260, 155, 130, (150, 170, 225), 95)
    pygame.draw.circle(far, (228, 234, 248), (260, 155), 54)
    pygame.draw.circle(far, (198, 206, 228), (244, 142), 12)
    pygame.draw.circle(far, (198, 206, 228), (278, 168), 8)
    for tx, tw, th in ((40, 90, 420), (190, 120, 500), (440, 100, 440), (680, 140, 540), (920, 110, 460), (1120, 100, 490)):
        pygame.draw.rect(far, (18, 20, 34), (tx, h - th, tw, th))
        pygame.draw.polygon(far, (18, 20, 34), [(tx - 8, h - th), (tx + tw // 2, h - th - 90), (tx + tw + 8, h - th)])
        # Lit narrow gothic window
        pygame.draw.rect(far, (96, 62, 68), (tx + tw // 2 - 5, h - th + 48, 10, 28))
    pygame.image.save(far, str(BACKGROUNDS_DIR / "bg_castle_far.png"))

    mid = pygame.Surface((w, h), pygame.SRCALPHA)
    # Gothic pillars, broken arched windows, hanging chains
    for px in range(0, w, 256):
        pygame.draw.rect(mid, (26, 28, 44), (px, 0, 54, h))
        pygame.draw.rect(mid, (38, 42, 62), (px + 8, 0, 12, h))
        # Broken arched window between pillars
        wx = px + 92
        pygame.draw.rect(mid, (16, 18, 30), (wx, 180, 110, 220))
        pygame.draw.ellipse(mid, (16, 18, 30), (wx, 130, 110, 100))
        pygame.draw.line(mid, (44, 48, 70), (wx + 55, 135), (wx + 55, 400), 4)
        pygame.draw.line(mid, (44, 48, 70), (wx, 270), (wx + 110, 270), 4)
        # Hanging chain
        cx = px + 180
        for cy in range(0, 260, 14):
            pygame.draw.ellipse(mid, (52, 56, 76), (cx, cy, 8, 12), 2)
    pygame.image.save(mid, str(BACKGROUNDS_DIR / "bg_castle_mid.png"))

    # --- WORLD 3: CRYSTAL CAVERNS ---
    far = pygame.Surface((w, h), pygame.SRCALPHA)
    # Cavern ceiling stalactites & distant glowing crystal clusters
    for x in range(0, w, 70):
        sh = rng.randint(60, 190)
        pygame.draw.polygon(far, (18, 14, 38), [(x, 0), (x + 50, 0), (x + 25, sh)])
    for cx, cy, ch in ((160, 580, 190), (480, 620, 230), (820, 560, 210), (1140, 600, 180)):
        _draw_glow(far, cx, cy - ch // 2, 85, (146, 76, 244), 60)
        pygame.draw.polygon(far, (64, 34, 126), [(cx - 32, cy), (cx, cy - ch), (cx + 32, cy)])
        pygame.draw.polygon(far, (124, 72, 216), [(cx - 12, cy), (cx, cy - ch), (cx + 16, cy)])
    # Subterranean glowing lake reflection band at bottom
    pygame.draw.rect(far, (20, 28, 68), (0, 610, w, 110))
    for rx in range(20, w, 95):
        pygame.draw.line(far, (84, 162, 245), (rx, 635), (rx + 48, 635), 2)
        pygame.draw.line(far, (164, 96, 245), (rx + 18, 665), (rx + 64, 665), 2)
    pygame.image.save(far, str(BACKGROUNDS_DIR / "bg_caverns_far.png"))

    mid = pygame.Surface((w, h), pygame.SRCALPHA)
    # Large crystal formations & cave arches
    for px in (120, 540, 960):
        pygame.draw.polygon(mid, (26, 20, 50), [(px - 45, h), (px - 25, 0), (px + 25, 0), (px + 55, h)])
        _draw_glow(mid, px + 36, 460, 60, (96, 198, 255), 55)
        pygame.draw.polygon(mid, (92, 168, 242), [(px + 15, 510), (px + 52, 415), (px + 60, 520)])
        pygame.draw.polygon(mid, (176, 108, 255), [(px - 42, 540), (px - 72, 455), (px - 18, 550)])
    pygame.image.save(mid, str(BACKGROUNDS_DIR / "bg_caverns_mid.png"))

    # --- WORLD 4: SHADOW FORTRESS ---
    far = pygame.Surface((w, h), pygame.SRCALPHA)
    # Red storm sky with dark eclipse sun & jagged obsidian citadel peaks
    _draw_glow(far, 640, 175, 165, (236, 44, 52), 115)
    pygame.draw.circle(far, (14, 6, 12), (640, 175), 58)
    pygame.draw.circle(far, (255, 76, 66), (640, 175), 60, 3)
    # Jagged fortress spires
    for tx, tw, th in ((20, 110, 440), (210, 130, 530), (490, 90, 410), (770, 140, 560), (1030, 120, 470)):
        pygame.draw.rect(far, (22, 10, 16), (tx, h - th, tw, th))
        pygame.draw.polygon(far, (22, 10, 16), [(tx - 10, h - th), (tx + tw // 2, h - th - 110), (tx + tw + 10, h - th)])
        pygame.draw.line(far, (186, 36, 44), (tx + tw // 2, h - th - 85), (tx + tw // 2, h - th + 60), 2)
    pygame.image.save(far, str(BACKGROUNDS_DIR / "bg_fortress_far.png"))

    mid = pygame.Surface((w, h), pygame.SRCALPHA)
    # Floating obsidian monoliths, glowing lava horizon, red energy veins
    for mx, my, mh in ((140, 190, 210), (460, 140, 240), (880, 170, 220), (1140, 150, 200)):
        pygame.draw.polygon(mid, (30, 14, 22), [(mx, my), (mx + 58, my - 24), (mx + 76, my + mh), (mx + 18, my + mh + 26)])
        pygame.draw.line(mid, (232, 58, 52), (mx + 34, my + 12), (mx + 44, my + mh - 18), 2)
    # Distant lava glow at bottom
    for y in range(620, h):
        alpha = int(130 * ((y - 620) / 100.0))
        pygame.draw.line(mid, (242, 68, 28, alpha), (0, y), (w, y))
    pygame.image.save(mid, str(BACKGROUNDS_DIR / "bg_fortress_mid.png"))


# ---------------------------------------------------------------------------
# 7. SYNTHESIZED DARK-FANTASY WAV SOUND EFFECTS & AMBIENT LOOPS
# ---------------------------------------------------------------------------

def _write_wav(path: Path, samples: np.ndarray, sample_rate: int = 22050) -> None:
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def generate_sounds() -> None:
    sr = 22050

    def env(t: np.ndarray, attack: float = 0.01, decay: float = 1.0) -> np.ndarray:
        a = np.minimum(1.0, t / max(attack, 1e-4))
        d = np.exp(-t * decay)
        return a * d

    # Sword slash: metallic whoosh + high shimmer
    t = np.linspace(0, 0.22, int(sr * 0.22), endpoint=False)
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, t.size)
    freq = 920 * np.exp(-t * 9.0) + 180
    slash = (0.45 * np.sin(2 * np.pi * np.cumsum(freq) / sr) + 0.55 * noise) * env(t, 0.008, 16.0)
    _write_wav(SOUNDS_DIR / "sword_slash.wav", slash * 0.6, sr)

    # Magic cast: crystalline arcane sweep
    t = np.linspace(0, 0.35, int(sr * 0.35), endpoint=False)
    f1 = 360 + 620 * t
    f2 = 720 + 980 * t
    magic = (0.5 * np.sin(2 * np.pi * np.cumsum(f1) / sr) + 0.35 * np.sin(2 * np.pi * np.cumsum(f2) / sr)) * env(t, 0.02, 7.0)
    _write_wav(SOUNDS_DIR / "magic_cast.wav", magic * 0.55, sr)

    # Magic hit: resonant arcane burst
    t = np.linspace(0, 0.28, int(sr * 0.28), endpoint=False)
    hit_m = (0.5 * np.sin(2 * np.pi * 540 * t) + 0.35 * np.sin(2 * np.pi * 810 * t) + 0.3 * rng.normal(0, 1, t.size)) * env(t, 0.005, 13.0)
    _write_wav(SOUNDS_DIR / "magic_hit.wav", hit_m * 0.6, sr)

    # Enemy hit: meaty low impact
    t = np.linspace(0, 0.18, int(sr * 0.18), endpoint=False)
    f_imp = 210 * np.exp(-t * 14.0) + 55
    hit_e = (0.65 * np.sin(2 * np.pi * np.cumsum(f_imp) / sr) + 0.35 * rng.normal(0, 1, t.size)) * env(t, 0.004, 18.0)
    _write_wav(SOUNDS_DIR / "hit_enemy.wav", hit_e * 0.7, sr)

    # Player hurt: sharp dissonant thud
    t = np.linspace(0, 0.28, int(sr * 0.28), endpoint=False)
    hurt = (0.6 * np.sin(2 * np.pi * 145 * t) + 0.4 * np.sin(2 * np.pi * 112 * t)) * env(t, 0.005, 10.0)
    _write_wav(SOUNDS_DIR / "player_hurt.wav", hurt * 0.65, sr)

    # Jump & Double jump
    t = np.linspace(0, 0.16, int(sr * 0.16), endpoint=False)
    fj = 190 + 340 * t
    _write_wav(SOUNDS_DIR / "jump.wav", np.sin(2 * np.pi * np.cumsum(fj) / sr) * env(t, 0.006, 16.0) * 0.45, sr)

    fdj = 320 + 520 * t
    _write_wav(SOUNDS_DIR / "double_jump.wav", np.sin(2 * np.pi * np.cumsum(fdj) / sr) * env(t, 0.005, 14.0) * 0.5, sr)

    # Coin pickup: bright dual chime
    t = np.linspace(0, 0.24, int(sr * 0.24), endpoint=False)
    f_coin = np.where(t < 0.08, 988.0, 1318.5)
    coin = (0.7 * np.sin(2 * np.pi * f_coin * t) + 0.25 * np.sin(2 * np.pi * f_coin * 2 * t)) * env(t, 0.005, 11.0)
    _write_wav(SOUNDS_DIR / "coin.wav", coin * 0.5, sr)

    # Potion heal: warm ascending shimmer
    t = np.linspace(0, 0.4, int(sr * 0.4), endpoint=False)
    fp = 330 + 540 * t
    pot = (0.6 * np.sin(2 * np.pi * np.cumsum(fp) / sr) + 0.3 * np.sin(2 * np.pi * 660 * t)) * env(t, 0.02, 5.5)
    _write_wav(SOUNDS_DIR / "potion.wav", pot * 0.5, sr)

    # Powerup: heroic dark chord arpeggio
    t = np.linspace(0, 0.55, int(sr * 0.55), endpoint=False)
    notes = np.where(t < 0.14, 440.0, np.where(t < 0.28, 554.37, 659.25))
    pwr = (0.55 * np.sin(2 * np.pi * notes * t) + 0.3 * np.sin(2 * np.pi * notes * 1.5 * t)) * env(t, 0.01, 4.0)
    _write_wav(SOUNDS_DIR / "powerup.wav", pwr * 0.55, sr)

    # Boss roar: deep rumbling growl
    t = np.linspace(0, 0.75, int(sr * 0.75), endpoint=False)
    roar_f = 95 - 35 * t + 12 * np.sin(2 * np.pi * 18 * t)
    roar = (0.55 * np.sin(2 * np.pi * np.cumsum(roar_f) / sr) + 0.45 * rng.normal(0, 0.6, t.size)) * env(t, 0.04, 3.2)
    _write_wav(SOUNDS_DIR / "boss_roar.wav", roar * 0.7, sr)

    # Victory fanfare
    t = np.linspace(0, 1.1, int(sr * 1.1), endpoint=False)
    vf = np.where(t < 0.22, 440.0, np.where(t < 0.44, 523.25, np.where(t < 0.66, 659.25, 880.0)))
    vic = (0.55 * np.sin(2 * np.pi * vf * t) + 0.25 * np.sin(2 * np.pi * vf * 0.5 * t)) * env(t, 0.015, 2.2)
    _write_wav(SOUNDS_DIR / "victory.wav", vic * 0.55, sr)

    # Game over: somber descending minor chord
    t = np.linspace(0, 1.0, int(sr * 1.0), endpoint=False)
    gf = np.where(t < 0.33, 293.66, np.where(t < 0.66, 261.63, 220.0))
    go = (0.6 * np.sin(2 * np.pi * gf * t) + 0.3 * np.sin(2 * np.pi * gf * 0.5 * t)) * env(t, 0.02, 2.4)
    _write_wav(SOUNDS_DIR / "game_over.wav", go * 0.5, sr)

    # Menu select click
    t = np.linspace(0, 0.09, int(sr * 0.09), endpoint=False)
    click = np.sin(2 * np.pi * 620 * t) * env(t, 0.003, 28.0)
    _write_wav(SOUNDS_DIR / "menu_select.wav", click * 0.4, sr)

    # Subtle dark-fantasy ambient music loops (short 4-second seamless drones)
    bgm_configs = {
        "bgm_menu.wav": (110.0, 164.81, 220.0),
        "bgm_forest.wav": (98.0, 146.83, 196.0),
        "bgm_castle.wav": (87.31, 130.81, 174.61),
        "bgm_caverns.wav": (123.47, 185.0, 246.94),
        "bgm_fortress.wav": (73.42, 110.0, 155.56),
    }
    dur = 4.0
    tb = np.linspace(0, dur, int(sr * dur), endpoint=False)
    for fname, (n1, n2, n3) in bgm_configs.items():
        lfo = 0.65 + 0.35 * np.sin(2 * np.pi * (1.0 / dur) * tb)
        pad = (
            0.45 * np.sin(2 * np.pi * n1 * tb)
            + 0.30 * np.sin(2 * np.pi * n2 * tb) * lfo
            + 0.20 * np.sin(2 * np.pi * n3 * tb) * (1.0 - 0.3 * lfo)
        )
        # Gentle seamless fade at loop edges
        fade = int(sr * 0.05)
        pad[:fade] *= np.linspace(0, 1, fade)
        pad[-fade:] *= np.linspace(1, 0, fade)
        _write_wav(SOUNDS_DIR / fname, pad * 0.28, sr)


def ensure_all_assets(force: bool = False) -> None:
    """Generate all spritesheets, tiles, backgrounds, and sounds if missing or outdated."""
    _ensure_dirs()
    version_file = ASSETS_DIR / "asset_version.txt"
    expected_files = [
        SPRITES_DIR / "player_sheet.png",
        SPRITES_DIR / "enemies_sheet.png",
        SPRITES_DIR / "collectibles_sheet.png",
        SPRITES_DIR / "boss_forest.png",
        SPRITES_DIR / "boss_castle.png",
        SPRITES_DIR / "boss_caverns.png",
        SPRITES_DIR / "boss_fortress.png",
        IMAGES_DIR / "tiles_forest.png",
        IMAGES_DIR / "tiles_castle.png",
        IMAGES_DIR / "tiles_caverns.png",
        IMAGES_DIR / "tiles_fortress.png",
        BACKGROUNDS_DIR / "bg_forest_far.png",
        BACKGROUNDS_DIR / "bg_fortress_mid.png",
        SOUNDS_DIR / "sword_slash.wav",
        SOUNDS_DIR / "bgm_menu.wav",
    ]
    if (
        not force
        and version_file.exists()
        and version_file.read_text(encoding="utf-8").strip() == ASSET_VERSION
        and all(f.exists() for f in expected_files)
    ):
        return

    generate_player_spritesheet()
    generate_enemy_spritesheet()
    generate_boss_spritesheets()
    generate_collectibles_spritesheet()
    generate_world_tiles()
    generate_backgrounds()
    generate_sounds()
    version_file.write_text(ASSET_VERSION, encoding="utf-8")
