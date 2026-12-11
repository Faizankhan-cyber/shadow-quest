"""Four handcrafted dark-fantasy worlds with parallax backgrounds, animated props,
hazards, collectibles, world-specific enemies, and boss arenas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from shadow_quest.bosses import Boss
from shadow_quest.collectibles import Collectible
from shadow_quest.enemies import Enemy
from shadow_quest.settings import SCREEN_HEIGHT, SCREEN_WIDTH, TILE_SIZE, WORLDS


@dataclass
class EnvProp:
    """Animated environmental object placed in the world."""
    x: int
    y: int
    kind: str  # mushroom, ruin, vine, torch, chain, banner, crystal, stalactite, obelisk
    scale: float = 1.0
    phase: float = 0.0


@dataclass
class HazardZone:
    """Damaging environmental hazard (e.g. molten lava in Shadow Fortress or abyssal water)."""
    rect: pygame.Rect
    kind: str  # "lava" or "lake"
    damage: int = 24


class Level:
    """Complete playable dark-fantasy world instance."""

    def __init__(self, level_id: int, assets) -> None:
        self.id = level_id
        self.meta = WORLDS[level_id - 1]
        self.key = self.meta["key"]
        self.name = self.meta["name"]
        self.subtitle = self.meta["subtitle"]
        self.assets = assets

        self.width = 76 * TILE_SIZE   # 3648 px
        self.height = 17 * TILE_SIZE  # 816 px
        self.ground_row = 13
        self.ground_y = self.ground_row * TILE_SIZE

        self.tiles: list[tuple[pygame.Rect, bool]] = []  # (rect, is_top_tile)
        self.solid_rects: list[pygame.Rect] = []
        self.props: list[EnvProp] = []
        self.hazards: list[HazardZone] = []
        self.enemies: list[Enemy] = []
        self.collectibles: list[Collectible] = []
        self.spawn_point = (120, self.ground_y - 72)

        self.arena_left = 54 * TILE_SIZE
        self.arena_right = 74 * TILE_SIZE
        self.boss_trigger_x = 56 * TILE_SIZE
        self.boss: Boss | None = None
        self.time = 0.0

        # Pre-render vertical sky gradient surface (fast single blit per frame)
        self.sky_surf = self._build_sky_gradient()
        self.fog_surf = self._build_fog_strip()

        self._build_world()

    def _build_sky_gradient(self) -> pygame.Surface:
        surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        top = self.meta["sky_top"]
        bot = self.meta["sky_bottom"]
        for y in range(SCREEN_HEIGHT):
            t = y / float(SCREEN_HEIGHT)
            col = (
                int(top[0] + (bot[0] - top[0]) * t),
                int(top[1] + (bot[1] - top[1]) * t),
                int(top[2] + (bot[2] - top[2]) * t),
            )
            pygame.draw.line(surf, col, (0, y), (SCREEN_WIDTH, y))
        return surf

    def _build_fog_strip(self) -> pygame.Surface:
        fog = pygame.Surface((SCREEN_WIDTH, 180), pygame.SRCALPHA)
        fc = self.meta["fog_color"]
        for y in range(180):
            alpha = int(72 * ((y / 180.0) ** 1.6))
            pygame.draw.line(fog, (*fc, alpha), (0, y), (SCREEN_WIDTH, y))
        return fog

    def _add_ground_span(self, c_start: int, c_end: int, top_row: int = 13) -> None:
        for c in range(c_start, c_end + 1):
            for r in range(top_row, 17):
                rect = pygame.Rect(c * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                self.tiles.append((rect, r == top_row))
                self.solid_rects.append(rect)

    def _add_platform(self, c_start: int, c_end: int, row: int) -> None:
        for c in range(c_start, c_end + 1):
            rect = pygame.Rect(c * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            self.tiles.append((rect, True))
            self.solid_rects.append(rect)

    def _add_wall(self, col: int, r_start: int, r_end: int) -> None:
        for r in range(r_start, r_end + 1):
            rect = pygame.Rect(col * TILE_SIZE, r * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            self.tiles.append((rect, r == r_start))
            self.solid_rects.append(rect)

    def _add_coin_arc(self, start_x: int, y: int, count: int, spacing: int = 44) -> None:
        for i in range(count):
            arc_y = y - int(math.sin((i / max(1, count - 1)) * math.pi) * 28)
            self.collectibles.append(Collectible(start_x + i * spacing, arc_y, "coin", self.assets))

    def _build_world(self) -> None:
        ts = TILE_SIZE
        # Left & right world boundary pillars
        self._add_wall(0, 0, 16)
        self._add_wall(75, 0, 16)

        if self.key == "forest":
            self._build_forest(ts)
        elif self.key == "castle":
            self._build_castle(ts)
        elif self.key == "caverns":
            self._build_caverns(ts)
        else:
            self._build_fortress(ts)

        # Spawn world boss inside the arena
        self.boss = Boss(
            x=(self.arena_right - 4 * ts),
            y=self.ground_y,
            boss_key=self.key,
            assets=self.assets,
            arena_left=self.arena_left,
            arena_right=self.arena_right,
            ground_y=self.ground_y,
        )

    def _build_forest(self, ts: int) -> None:
        # Lush ancient forest floor with mossy gaps & elevated ruins
        self._add_ground_span(1, 16, 13)
        self._add_ground_span(19, 34, 13)
        self._add_ground_span(37, 51, 13)
        self._add_ground_span(53, 74, 13)  # Boss glade

        # Platforms (ancient tree boughs & mossy stone ledges)
        self._add_platform(7, 11, 10)
        self._add_platform(14, 19, 9)
        self._add_platform(23, 27, 10)
        self._add_platform(29, 33, 8)
        self._add_platform(39, 43, 10)
        self._add_platform(45, 49, 8)
        # Arena dodging ledges
        self._add_platform(57, 60, 10)
        self._add_platform(66, 69, 10)

        # Animated props: glowing mushrooms, ruins, hanging vines
        for c in (4, 10, 21, 31, 41, 48, 56, 63, 71):
            self.props.append(EnvProp(c * ts + 20, self.ground_y, "mushroom", phase=c * 0.7))
        for c in (13, 28, 44, 61):
            self.props.append(EnvProp(c * ts, self.ground_y, "ruin"))
        for c in (6, 16, 25, 36, 47, 58, 68):
            self.props.append(EnvProp(c * ts + 14, 0, "vine", phase=c * 0.5))

        # Enemies
        self.enemies.extend([
            Enemy(11 * ts, self.ground_y - 54, "root_stalker", self.assets, patrol_span=150),
            Enemy(17 * ts, 7 * ts, "forest_wisp", self.assets, patrol_span=140),
            Enemy(25 * ts, self.ground_y - 54, "root_stalker", self.assets, patrol_span=170),
            Enemy(32 * ts, 6 * ts, "forest_wisp", self.assets, patrol_span=150),
            Enemy(42 * ts, self.ground_y - 54, "root_stalker", self.assets, patrol_span=160),
            Enemy(48 * ts, 6 * ts, "forest_wisp", self.assets, patrol_span=140),
        ])

        # Collectibles
        self._add_coin_arc(7 * ts + 24, 9 * ts, 4)
        self._add_coin_arc(23 * ts + 24, 9 * ts, 4)
        self._add_coin_arc(39 * ts + 24, 9 * ts, 4)
        self.collectibles.append(Collectible(16 * ts + 24, 8 * ts, "magic", self.assets))
        self.collectibles.append(Collectible(31 * ts + 24, 7 * ts, "potion", self.assets))
        self.collectibles.append(Collectible(47 * ts + 24, 7 * ts, "powerup", self.assets))
        self.collectibles.append(Collectible(54 * ts + 24, 12 * ts, "potion", self.assets))

    def _build_castle(self, ts: int) -> None:
        # Gothic stone battlements, broken bridges, towers
        self._add_ground_span(1, 14, 13)
        self._add_ground_span(18, 30, 13)
        self._add_ground_span(34, 49, 13)
        self._add_ground_span(53, 74, 13)  # Castle throne arena

        self._add_platform(6, 10, 10)
        self._add_platform(14, 17, 11)
        self._add_platform(21, 25, 9)
        self._add_platform(28, 33, 10)
        self._add_platform(37, 41, 9)
        self._add_platform(44, 48, 7)
        self._add_platform(50, 52, 11)
        # Arena ledges
        self._add_platform(57, 60, 10)
        self._add_platform(67, 70, 10)

        # Animated gothic props: flickering torches, hanging chains, crimson banners
        for c in (4, 12, 20, 29, 38, 46, 56, 64, 72):
            self.props.append(EnvProp(c * ts + 20, self.ground_y, "torch", phase=c * 0.9))
        for c in (8, 17, 26, 35, 44, 59, 69):
            self.props.append(EnvProp(c * ts + 20, 0, "chain", phase=c * 0.6))
        for c in (9, 23, 40, 62):
            self.props.append(EnvProp(c * ts + 10, self.ground_y - 165, "banner", phase=c * 0.4))

        # Enemies
        self.enemies.extend([
            Enemy(10 * ts, self.ground_y - 54, "skeleton_guard", self.assets, patrol_span=150),
            Enemy(18 * ts, 7 * ts, "gargoyle", self.assets, patrol_span=160),
            Enemy(24 * ts, self.ground_y - 54, "skeleton_guard", self.assets, patrol_span=160),
            Enemy(33 * ts, 6 * ts, "gargoyle", self.assets, patrol_span=160),
            Enemy(40 * ts, self.ground_y - 54, "skeleton_guard", self.assets, patrol_span=180),
            Enemy(47 * ts, 5 * ts, "gargoyle", self.assets, patrol_span=150),
        ])

        # Collectibles
        self._add_coin_arc(6 * ts + 24, 9 * ts, 4)
        self._add_coin_arc(21 * ts + 24, 8 * ts, 4)
        self._add_coin_arc(37 * ts + 24, 8 * ts, 4)
        self.collectibles.append(Collectible(16 * ts, 10 * ts, "magic", self.assets))
        self.collectibles.append(Collectible(30 * ts, 9 * ts, "potion", self.assets))
        self.collectibles.append(Collectible(46 * ts, 6 * ts, "powerup", self.assets))
        self.collectibles.append(Collectible(54 * ts + 24, 12 * ts, "magic", self.assets))

    def _build_caverns(self, ts: int) -> None:
        # Subterranean crystal islands over luminous underground lakes
        self._add_ground_span(1, 13, 13)
        self._add_ground_span(18, 28, 13)
        self._add_ground_span(33, 45, 13)
        self._add_ground_span(53, 74, 13)  # Crystal sanctuary arena

        self._add_platform(6, 9, 10)
        self._add_platform(14, 17, 10)
        self._add_platform(21, 25, 9)
        self._add_platform(29, 32, 10)
        self._add_platform(36, 40, 8)
        self._add_platform(46, 49, 10)
        self._add_platform(50, 52, 11)
        # Arena crystal ledges
        self._add_platform(56, 59, 10)
        self._add_platform(63, 66, 8)
        self._add_platform(69, 72, 10)

        # Underground glowing lake hazards in the chasms
        for c_start, c_end in ((14, 17), (29, 32), (46, 52)):
            self.hazards.append(
                HazardZone(
                    pygame.Rect(c_start * ts, 14 * ts + 10, (c_end - c_start + 1) * ts, 3 * ts),
                    kind="lake",
                    damage=18,
                )
            )

        # Animated glowing crystal clusters & stalactites
        for c in (4, 11, 20, 26, 35, 43, 55, 61, 68, 72):
            self.props.append(EnvProp(c * ts + 22, self.ground_y, "crystal", phase=c * 0.8))
        for c in (7, 15, 24, 32, 41, 50, 60, 70):
            self.props.append(EnvProp(c * ts + 16, 0, "stalactite", phase=c * 0.5))

        # Enemies
        self.enemies.extend([
            Enemy(9 * ts, self.ground_y - 54, "crystal_golem", self.assets, patrol_span=130),
            Enemy(16 * ts, 7 * ts, "shard_bat", self.assets, patrol_span=150),
            Enemy(23 * ts, self.ground_y - 54, "crystal_golem", self.assets, patrol_span=150),
            Enemy(31 * ts, 6 * ts, "shard_bat", self.assets, patrol_span=160),
            Enemy(39 * ts, self.ground_y - 54, "crystal_golem", self.assets, patrol_span=160),
            Enemy(48 * ts, 6 * ts, "shard_bat", self.assets, patrol_span=150),
        ])

        # Collectibles
        self._add_coin_arc(6 * ts + 24, 9 * ts, 4)
        self._add_coin_arc(21 * ts + 24, 8 * ts, 4)
        self._add_coin_arc(36 * ts + 24, 7 * ts, 4)
        self.collectibles.append(Collectible(15 * ts + 24, 9 * ts, "magic", self.assets))
        self.collectibles.append(Collectible(30 * ts + 24, 9 * ts, "potion", self.assets))
        self.collectibles.append(Collectible(47 * ts + 24, 9 * ts, "powerup", self.assets))
        self.collectibles.append(Collectible(54 * ts + 24, 12 * ts, "potion", self.assets))

    def _build_fortress(self, ts: int) -> None:
        # Dramatic obsidian fortress with floating platforms over molten lava
        self._add_ground_span(1, 11, 13)
        self._add_ground_span(21, 29, 13)
        self._add_ground_span(39, 46, 13)
        self._add_ground_span(53, 74, 13)  # Shadow Lord Citadel Arena

        # Floating obsidian platforms over lava seas
        self._add_platform(12, 15, 11)
        self._add_platform(17, 20, 9)
        self._add_platform(24, 27, 9)
        self._add_platform(30, 33, 10)
        self._add_platform(35, 38, 8)
        self._add_platform(41, 44, 9)
        self._add_platform(47, 50, 10)
        # Arena floating bastions for dodging Shadow Lord's multi-phase attacks
        self._add_platform(56, 59, 10)
        self._add_platform(62, 65, 8)
        self._add_platform(68, 71, 10)

        # Molten lava chasms
        for c_start, c_end in ((12, 20), (30, 38), (47, 52)):
            self.hazards.append(
                HazardZone(
                    pygame.Rect(c_start * ts, 14 * ts + 6, (c_end - c_start + 1) * ts, 3 * ts),
                    kind="lava",
                    damage=28,
                )
            )

        # Dark crimson obelisks & fortress chains
        for c in (4, 10, 22, 28, 40, 45, 55, 63, 72):
            self.props.append(EnvProp(c * ts + 20, self.ground_y, "obelisk", phase=c * 0.7))
        for c in (14, 26, 36, 48, 58, 69):
            self.props.append(EnvProp(c * ts + 20, 0, "chain", phase=c * 0.5))

        # Toughest fortress enemies
        self.enemies.extend([
            Enemy(8 * ts, self.ground_y - 54, "hell_knight", self.assets, patrol_span=130),
            Enemy(16 * ts, 6 * ts, "shadow_wraith", self.assets, patrol_span=160),
            Enemy(24 * ts, self.ground_y - 54, "hell_knight", self.assets, patrol_span=150),
            Enemy(33 * ts, 6 * ts, "shadow_wraith", self.assets, patrol_span=170),
            Enemy(42 * ts, self.ground_y - 54, "hell_knight", self.assets, patrol_span=140),
            Enemy(49 * ts, 6 * ts, "shadow_wraith", self.assets, patrol_span=160),
        ])

        # Collectibles
        self._add_coin_arc(12 * ts + 20, 10 * ts, 4)
        self._add_coin_arc(30 * ts + 20, 9 * ts, 4)
        self._add_coin_arc(41 * ts + 20, 8 * ts, 4)
        self.collectibles.append(Collectible(18 * ts + 20, 8 * ts, "potion", self.assets))
        self.collectibles.append(Collectible(36 * ts + 20, 7 * ts, "magic", self.assets))
        self.collectibles.append(Collectible(48 * ts + 20, 9 * ts, "powerup", self.assets))
        self.collectibles.append(Collectible(54 * ts + 24, 12 * ts, "potion", self.assets))
        self.collectibles.append(Collectible(55 * ts + 24, 12 * ts, "magic", self.assets))

    def update(self, dt: float) -> None:
        self.time += dt
        for c in self.collectibles:
            c.update(dt)

    def draw_background(self, surf: pygame.Surface, camera) -> None:
        # 1. Sky gradient
        surf.blit(self.sky_surf, (0, 0))

        # Optional dramatic red lightning flash in Shadow Fortress
        if self.key == "fortress" and math.sin(self.time * 1.7) > 0.985:
            flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 70, 70, 38))
            surf.blit(flash, (0, 0))

        # 2. Far & Mid seamless parallax layers
        far, mid = self.assets.backgrounds[self.key]
        for layer, factor in ((far, 0.18), (mid, 0.45)):
            lw = layer.get_width()
            offset_x = -int(camera.x * factor) % lw
            surf.blit(layer, (offset_x - lw, 0))
            surf.blit(layer, (offset_x, 0))

        # 3. Drifting atmospheric fog band near lower screen
        fog_shift = int(math.sin(self.time * 0.6) * 16)
        surf.blit(self.fog_surf, (0, SCREEN_HEIGHT - 180 + fog_shift))

    def draw_world(self, surf: pygame.Surface, camera) -> None:
        # Animated environmental props behind tiles/entities
        for prop in self.props:
            self._draw_prop(surf, prop, camera)

        # Platforms & ground tiles (culled to camera viewport)
        top_tile, fill_tile = self.assets.tiles[self.key]
        view_l = camera.x - TILE_SIZE
        view_r = camera.x + SCREEN_WIDTH + TILE_SIZE
        for rect, is_top in self.tiles:
            if rect.right < view_l or rect.left > view_r:
                continue
            surf.blit(top_tile if is_top else fill_tile, camera.apply(rect))

        # Animated hazards (molten lava / underground crystal lake)
        for hz in self.hazards:
            r = camera.apply(hz.rect)
            if r.right < 0 or r.left > SCREEN_WIDTH:
                continue
            if hz.kind == "lava":
                pygame.draw.rect(surf, (186, 36, 18), r)
                pygame.draw.rect(surf, (244, 92, 28), (r.x, r.y, r.width, 14))
                # Animated glowing magma wave crests
                for bx in range(r.x + 12, r.right - 12, 34):
                    wave_y = r.y + int(math.sin(self.time * 4.2 + bx * 0.05) * 4)
                    pygame.draw.ellipse(surf, (255, 194, 72), (bx, wave_y, 20, 7))
            else:
                pygame.draw.rect(surf, (20, 44, 96), r)
                pygame.draw.rect(surf, (76, 168, 245), (r.x, r.y, r.width, 8))
                for bx in range(r.x + 10, r.right - 10, 40):
                    shimmer = int(math.sin(self.time * 3.0 + bx * 0.08) * 3)
                    pygame.draw.line(surf, (166, 224, 255), (bx, r.y + 4 + shimmer), (bx + 20, r.y + 4 + shimmer), 2)

        # Collectibles
        for col in self.collectibles:
            col.draw(surf, camera)

    def _draw_prop(self, surf: pygame.Surface, prop: EnvProp, camera) -> None:
        sx, sy = camera.apply_pos(prop.x, prop.y)
        if sx < -120 or sx > SCREEN_WIDTH + 120:
            return
        t = self.time + prop.phase

        if prop.kind == "mushroom":
            pulse = int(14 + 4 * math.sin(t * 3.0))
            glow = pygame.Surface((pulse * 2, pulse * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (84, 244, 142, 68), (pulse, pulse), pulse)
            surf.blit(glow, (sx - pulse, sy - 24 - pulse))
            pygame.draw.rect(surf, (176, 186, 168), (sx - 4, sy - 18, 8, 18))
            pygame.draw.ellipse(surf, (46, 178, 96), (sx - 16, sy - 30, 32, 16))
            pygame.draw.circle(surf, (162, 255, 192), (sx - 6, sy - 24), 3)
            pygame.draw.circle(surf, (162, 255, 192), (sx + 5, sy - 22), 2)

        elif prop.kind == "ruin":
            pygame.draw.rect(surf, (44, 54, 52), (sx - 14, sy - 92, 28, 92))
            pygame.draw.rect(surf, (62, 74, 70), (sx - 18, sy - 98, 36, 10))
            pygame.draw.line(surf, (38, 118, 66), (sx - 12, sy - 70), (sx + 10, sy - 22), 3)

        elif prop.kind == "vine":
            sway = int(math.sin(t * 1.8) * 14)
            pygame.draw.line(surf, (36, 98, 56), (sx, sy), (sx + sway, sy + 210), 4)
            for vy in range(40, 200, 36):
                lx = sx + int(sway * (vy / 210.0))
                pygame.draw.ellipse(surf, (58, 148, 82), (lx - 7, sy + vy, 14, 7))

        elif prop.kind == "torch":
            pygame.draw.rect(surf, (58, 62, 76), (sx - 4, sy - 58, 8, 58))
            pygame.draw.rect(surf, (92, 96, 112), (sx - 9, sy - 64, 18, 8))
            flicker = int(4 * math.sin(t * 14.0))
            r_glow = 36 + flicker
            glow = pygame.Surface((r_glow * 2, r_glow * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 132, 42, 62), (r_glow, r_glow), r_glow)
            surf.blit(glow, (sx - r_glow, sy - 74 - r_glow))
            pygame.draw.polygon(surf, (255, 108, 34), [(sx - 7, sy - 64), (sx + flicker // 2, sy - 86), (sx + 7, sy - 64)])
            pygame.draw.polygon(surf, (255, 224, 108), [(sx - 3, sy - 65), (sx, sy - 78), (sx + 3, sy - 65)])

        elif prop.kind == "chain":
            sway = int(math.sin(t * 1.5) * 8)
            for i in range(13):
                cy = sy + i * 18
                cx = sx + int(sway * (i / 12.0))
                pygame.draw.ellipse(surf, (76, 82, 102), (cx - 5, cy, 10, 14), 2)

        elif prop.kind == "banner":
            sway = int(math.sin(t * 2.2) * 5)
            pts = [(sx - 18, sy), (sx + 18, sy), (sx + 18 + sway, sy + 72), (sx + sway, sy + 94), (sx - 18 + sway, sy + 72)]
            pygame.draw.polygon(surf, (108, 24, 38), pts)
            pygame.draw.line(surf, (194, 158, 84), (sx - 18, sy), (sx + 18, sy), 4)
            pygame.draw.polygon(surf, (194, 158, 84), [(sx, sy + 20), (sx - 7, sy + 36), (sx, sy + 52), (sx + 7, sy + 36)])

        elif prop.kind == "crystal":
            pulse = 28 + int(6 * math.sin(t * 3.2))
            glow = pygame.Surface((pulse * 2, pulse * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (168, 94, 255, 72), (pulse, pulse), pulse)
            surf.blit(glow, (sx - pulse, sy - 34 - pulse))
            pygame.draw.polygon(surf, (112, 54, 212), [(sx - 14, sy), (sx - 4, sy - 54), (sx + 10, sy)])
            pygame.draw.polygon(surf, (186, 118, 255), [(sx - 4, sy), (sx + 8, sy - 42), (sx + 18, sy)])
            pygame.draw.polygon(surf, (116, 224, 255), [(sx - 20, sy), (sx - 14, sy - 30), (sx - 4, sy)])

        elif prop.kind == "stalactite":
            pygame.draw.polygon(surf, (44, 34, 78), [(sx - 16, sy), (sx + 16, sy), (sx, sy + 88)])
            pygame.draw.polygon(surf, (132, 92, 218), [(sx - 5, sy), (sx + 5, sy), (sx, sy + 64)])

        elif prop.kind == "obelisk":
            pulse = 30 + int(8 * math.sin(t * 4.5))
            glow = pygame.Surface((pulse * 2, pulse * 2), pygame.SRCALPHA)
            pygame.draw.circle(glow, (242, 46, 56, 68), (pulse, pulse), pulse)
            surf.blit(glow, (sx - pulse, sy - 58 - pulse))
            pygame.draw.polygon(surf, (34, 18, 26), [(sx - 16, sy), (sx - 10, sy - 86), (sx, sy - 104), (sx + 10, sy - 86), (sx + 16, sy)])
            pygame.draw.line(surf, (255, 68, 62), (sx, sy - 84), (sx, sy - 14), 3)
