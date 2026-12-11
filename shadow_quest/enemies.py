"""World-specific enemies with distinct behaviors, animations, projectiles, and combat feedback."""
from __future__ import annotations

import math

import pygame

from shadow_quest.collectibles import Collectible
from shadow_quest.effects import MagicProjectile, ParticleSystem
from shadow_quest.settings import COLOR_CRIMSON, GRAVITY, MAX_FALL_SPEED, SCREEN_WIDTH

ENEMY_SPECS = {
    # Forest
    "root_stalker": {"hp": 58, "speed": 95.0, "damage": 14, "flying": False, "ranged": False, "color": (86, 224, 128)},
    "forest_wisp": {"hp": 42, "speed": 105.0, "damage": 12, "flying": True, "ranged": True, "color": (96, 245, 146)},
    # Castle
    "skeleton_guard": {"hp": 76, "speed": 115.0, "damage": 17, "flying": False, "ranged": False, "color": (220, 72, 84)},
    "gargoyle": {"hp": 60, "speed": 135.0, "damage": 15, "flying": True, "ranged": True, "color": (214, 62, 78)},
    # Caverns
    "crystal_golem": {"hp": 105, "speed": 85.0, "damage": 20, "flying": False, "ranged": False, "color": (176, 102, 255)},
    "shard_bat": {"hp": 64, "speed": 150.0, "damage": 16, "flying": True, "ranged": True, "color": (132, 198, 255)},
    # Fortress
    "hell_knight": {"hp": 124, "speed": 125.0, "damage": 22, "flying": False, "ranged": False, "color": (255, 84, 52)},
    "shadow_wraith": {"hp": 84, "speed": 145.0, "damage": 19, "flying": True, "ranged": True, "color": (236, 48, 68)},
}


class Enemy:
    """Base enemy supporting ground patrol/chase and aerial ranged/swoop behaviors."""

    def __init__(self, x: float, y: float, kind: str, assets, patrol_span: int = 180) -> None:
        spec = ENEMY_SPECS[kind]
        self.kind = kind
        self.assets = assets
        self.max_hp = spec["hp"]
        self.hp = spec["hp"]
        self.speed = spec["speed"]
        self.damage = spec["damage"]
        self.flying = spec["flying"]
        self.ranged = spec["ranged"]
        self.accent_color = spec["color"]

        self.rect = pygame.Rect(int(x), int(y), 40, 52)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.home_x = float(x)
        self.home_y = float(y)
        self.patrol_left = x - patrol_span
        self.patrol_right = x + patrol_span
        self.vx = self.speed
        self.vy = 0.0
        self.facing = 1
        self.alive = True

        self.anim_time = 0.0
        self.hurt_flash = 0.0
        self.shoot_cooldown = 1.4

    def take_damage(
        self,
        amount: int,
        knockback_dir: int,
        particles: ParticleSystem,
        collectibles: list[Collectible],
        sfx_volume: float,
        is_magic: bool = False,
    ) -> None:
        if not self.alive:
            return
        self.hp = max(0, self.hp - amount)
        self.hurt_flash = 0.16
        self.vx = knockback_dir * 190.0
        if not self.flying:
            self.vy = -140.0

        if is_magic:
            particles.emit_magic_impact(self.rect.centerx, self.rect.centery)
            self.assets.play_sfx("magic_hit", sfx_volume)
        else:
            particles.emit_sword_hit(self.rect.centerx, self.rect.centery, knockback_dir)
            self.assets.play_sfx("hit_enemy", sfx_volume)

        particles.add_floating_text(self.rect.centerx, self.rect.top - 8, f"-{amount}", (255, 224, 130))

        if self.hp <= 0:
            self.alive = False
            particles.emit_burst(self.rect.centerx, self.rect.centery, self.accent_color, count=22, speed=210.0)
            # Drop a coin on defeat
            collectibles.append(Collectible(self.rect.centerx, self.rect.centery, "coin", self.assets))

    def update(
        self,
        dt: float,
        player,
        solid_rects: list[pygame.Rect],
        projectiles: list[MagicProjectile],
        particles: ParticleSystem,
    ) -> None:
        if not self.alive:
            return

        self.anim_time += dt * 7.5
        if self.hurt_flash > 0.0:
            self.hurt_flash = max(0.0, self.hurt_flash - dt)
        if self.shoot_cooldown > 0.0:
            self.shoot_cooldown = max(0.0, self.shoot_cooldown - dt)

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)

        if self.flying:
            # Hover & track player when within aggro range
            if player.alive and dist < 440:
                self.facing = 1 if dx >= 0 else -1
                desired_x = player.rect.centerx - self.facing * 170
                desired_y = player.rect.centery - 90 + math.sin(self.anim_time * 0.9) * 28
                self.vx += max(-180.0, min(180.0, (desired_x - self.pos_x) * 2.2)) * dt
                self.vy += max(-180.0, min(180.0, (desired_y - self.pos_y) * 2.4)) * dt
                self.vx = max(-self.speed, min(self.speed, self.vx))
                self.vy = max(-self.speed * 0.8, min(self.speed * 0.8, self.vy))

                if self.ranged and self.shoot_cooldown <= 0.0 and dist < 400:
                    self.shoot_cooldown = 2.1
                    ang = math.atan2(dy, dx)
                    spd = 310.0
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx,
                            self.rect.centery,
                            math.cos(ang) * spd,
                            math.sin(ang) * spd,
                            damage=self.damage,
                            owner="enemy",
                            color=self.accent_color,
                            radius=7,
                            lifetime=2.2,
                        )
                    )
            else:
                # Gentle patrol hover
                if self.pos_x < self.patrol_left:
                    self.vx = abs(self.speed * 0.65)
                elif self.pos_x > self.patrol_right:
                    self.vx = -abs(self.speed * 0.65)
                self.facing = 1 if self.vx >= 0 else -1
                target_y = self.home_y + math.sin(self.anim_time * 0.8) * 26
                self.vy = (target_y - self.pos_y) * 3.0

            self.pos_x += self.vx * dt
            self.pos_y += self.vy * dt
            self.rect.x = int(self.pos_x)
            self.rect.y = int(self.pos_y)
        else:
            # Ground enemy: chase when player is close and near same height, else patrol
            if self.hurt_flash <= 0.0:
                if player.alive and abs(dx) < 320 and abs(dy) < 110:
                    self.facing = 1 if dx >= 0 else -1
                    self.vx = self.facing * self.speed * 1.25
                else:
                    if self.pos_x <= self.patrol_left:
                        self.facing = 1
                    elif self.pos_x >= self.patrol_right:
                        self.facing = -1
                    self.vx = self.facing * self.speed * 0.8

            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)

            # Horizontal move & wall turn-around
            self.pos_x += self.vx * dt
            self.rect.x = int(round(self.pos_x))
            hit_wall = False
            for tile in solid_rects:
                if self.rect.colliderect(tile):
                    if self.vx > 0:
                        self.rect.right = tile.left
                    elif self.vx < 0:
                        self.rect.left = tile.right
                    self.pos_x = float(self.rect.x)
                    hit_wall = True
            if hit_wall:
                self.facing *= -1
                self.vx = self.facing * self.speed * 0.8

            # Vertical move
            self.pos_y += self.vy * dt
            self.rect.y = int(round(self.pos_y))
            on_ground = False
            for tile in solid_rects:
                if self.rect.colliderect(tile):
                    if self.vy > 0:
                        self.rect.bottom = tile.top
                        self.vy = 0.0
                        on_ground = True
                    elif self.vy < 0:
                        self.rect.top = tile.bottom
                        self.vy = 0.0
                    self.pos_y = float(self.rect.y)

            # Edge detection so ground enemies don't blindly walk into pits
            if on_ground and self.hurt_flash <= 0.0:
                probe_x = self.rect.right + 6 if self.facing > 0 else self.rect.left - 6
                probe = pygame.Rect(probe_x, self.rect.bottom + 2, 4, 8)
                has_floor = any(probe.colliderect(t) for t in solid_rects)
                if not has_floor:
                    self.facing *= -1
                    self.vx = self.facing * self.speed * 0.8

    def draw(self, surf: pygame.Surface, camera) -> None:
        if not self.alive:
            return
        sx, sy = camera.apply_pos(self.rect.centerx, self.rect.centery)
        if sx < -80 or sx > SCREEN_WIDTH + 80:
            return
        direction = "right" if self.facing >= 0 else "left"
        frames = self.assets.enemy_anims[self.kind][direction]
        frame = frames[int(self.anim_time) % len(frames)]
        if self.hurt_flash > 0.0:
            frame = frame.copy()
            frame.fill((255, 110, 110, 90), special_flags=pygame.BLEND_RGBA_ADD)
        draw_rect = frame.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 4))
        surf.blit(frame, camera.apply(draw_rect))

        # Mini health bar when damaged
        if self.hp < self.max_hp:
            bw = 42
            bx = sx - bw // 2
            by = sy - 38
            pygame.draw.rect(surf, (16, 16, 24), (bx - 1, by - 1, bw + 2, 7))
            fill_w = int(bw * (self.hp / self.max_hp))
            pygame.draw.rect(surf, COLOR_CRIMSON, (bx, by, fill_w, 5))
