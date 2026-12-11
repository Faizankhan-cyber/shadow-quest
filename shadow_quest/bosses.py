"""Four unique dark-fantasy bosses with distinct multi-pattern combat & escalating difficulty."""
from __future__ import annotations

import math
import random

import pygame

from shadow_quest.effects import MagicProjectile, ParticleSystem
from shadow_quest.settings import GRAVITY, MAX_FALL_SPEED


class RootPillar:
    """Rising thorny root hazard summoned by the Forest Guardian."""

    def __init__(self, x: float, ground_y: float) -> None:
        self.x = x
        self.ground_y = ground_y
        self.timer = 0.0
        self.telegraph = 0.55
        self.active_end = 1.35
        self.end_time = 1.65
        self.height = 0.0
        self.max_height = 96.0
        self.alive = True
        self.rect = pygame.Rect(int(x - 16), int(ground_y), 32, 0)

    @property
    def is_damaging(self) -> bool:
        return self.telegraph <= self.timer <= self.active_end

    def update(self, dt: float) -> None:
        self.timer += dt
        if self.timer >= self.end_time:
            self.alive = False
            return
        if self.timer < self.telegraph:
            self.height = 6.0
        elif self.timer < self.telegraph + 0.18:
            t = (self.timer - self.telegraph) / 0.18
            self.height = self.max_height * t
        elif self.timer <= self.active_end:
            self.height = self.max_height
        else:
            t = 1.0 - (self.timer - self.active_end) / (self.end_time - self.active_end)
            self.height = max(0.0, self.max_height * t)
        self.rect = pygame.Rect(int(self.x - 15), int(self.ground_y - self.height), 30, int(self.height))

    def draw(self, surf: pygame.Surface, camera) -> None:
        sx, gy = camera.apply_pos(self.x, self.ground_y)
        if self.timer < self.telegraph:
            # Glowing green warning crack on ground
            pulse = 18 + int(6 * math.sin(self.timer * 24))
            pygame.draw.ellipse(surf, (88, 245, 138), (sx - pulse, gy - 6, pulse * 2, 10), 2)
        else:
            h = int(self.height)
            pts = [(sx - 16, gy), (sx - 10, gy - h), (sx, gy - h - 14), (sx + 10, gy - h), (sx + 16, gy)]
            pygame.draw.polygon(surf, (46, 28, 18), pts)
            pygame.draw.polygon(surf, (76, 48, 28), [(sx - 10, gy), (sx, gy - h - 10), (sx + 10, gy)])
            pygame.draw.line(surf, (108, 255, 148), (sx, gy - 4), (sx, gy - h), 2)


BOSS_SPECS = {
    "forest": {
        "name": "Forest Guardian",
        "hp": 260,
        "damage": 18,
        "speed": 95.0,
        "accent": (88, 242, 138),
        "box": (84, 118),
    },
    "castle": {
        "name": "Cursed Knight",
        "hp": 350,
        "damage": 22,
        "speed": 135.0,
        "accent": (236, 62, 78),
        "box": (82, 120),
    },
    "caverns": {
        "name": "Crystal Beast",
        "hp": 440,
        "damage": 24,
        "speed": 140.0,
        "accent": (182, 106, 255),
        "box": (92, 118),
    },
    "fortress": {
        "name": "Shadow Lord",
        "hp": 650,
        "damage": 28,
        "speed": 175.0,
        "accent": (255, 58, 72),
        "box": (102, 140),
    },
}


class Boss:
    """Unique boss encounter per world with distinct attack patterns and boss arena activation."""

    def __init__(self, x: float, y: float, boss_key: str, assets, arena_left: int, arena_right: int, ground_y: int) -> None:
        spec = BOSS_SPECS[boss_key]
        self.key = boss_key
        self.name = spec["name"]
        self.assets = assets
        self.max_hp = spec["hp"]
        self.hp = spec["hp"]
        self.damage = spec["damage"]
        self.base_speed = spec["speed"]
        self.accent = spec["accent"]

        bw, bh = spec["box"]
        self.rect = pygame.Rect(int(x), int(y - bh), bw, bh)
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = -1

        self.arena_left = arena_left
        self.arena_right = arena_right
        self.ground_y = ground_y

        self.active = False
        self.alive = True
        self.phase = 1
        self.hurt_flash = 0.0
        self.anim_time = 0.0
        self.pose_frame = 0  # 0/1 idle, 2 windup, 3 attack

        self.state = "idle"
        self.state_timer = 1.2
        self.attack_cycle = 0
        self.hazards: list[RootPillar] = []

    def activate(self, sfx_volume: float, camera, shake_enabled: bool) -> None:
        if self.active:
            return
        self.active = True
        self.state = "idle"
        self.state_timer = 0.9
        self.assets.play_sfx("boss_roar", sfx_volume)
        camera.trigger_shake(intensity=9.0, duration=0.45, enabled=shake_enabled)

    def take_damage(
        self,
        amount: int,
        particles: ParticleSystem,
        camera,
        sfx_volume: float,
        shake_enabled: bool,
        is_magic: bool = False,
    ) -> None:
        if not self.alive or not self.active:
            return
        self.hp = max(0, self.hp - amount)
        self.hurt_flash = 0.14
        if is_magic:
            particles.emit_magic_impact(self.rect.centerx, self.rect.centery)
            self.assets.play_sfx("magic_hit", sfx_volume)
        else:
            particles.emit_sword_hit(self.rect.centerx, self.rect.centery, -self.facing)
            self.assets.play_sfx("hit_enemy", sfx_volume)
        particles.add_floating_text(self.rect.centerx, self.rect.top - 12, f"-{amount}", (255, 214, 118))

        # Phase 2 transition at 50% HP (especially dramatic for Shadow Lord)
        if self.phase == 1 and self.hp <= self.max_hp * 0.5 and self.hp > 0:
            self.phase = 2
            particles.emit_burst(self.rect.centerx, self.rect.centery, self.accent, count=36, speed=260.0)
            particles.add_floating_text(self.rect.centerx, self.rect.top - 30, "ENRAGED!", self.accent)
            self.assets.play_sfx("boss_roar", sfx_volume)
            camera.trigger_shake(intensity=11.0, duration=0.4, enabled=shake_enabled)

        if self.hp <= 0:
            self.alive = False
            self.hazards.clear()
            particles.emit_burst(self.rect.centerx, self.rect.centery, self.accent, count=55, speed=320.0)
            camera.trigger_shake(intensity=14.0, duration=0.55, enabled=shake_enabled)
            self.assets.play_sfx("victory", sfx_volume)

    def update(
        self,
        dt: float,
        player,
        solid_rects: list[pygame.Rect],
        projectiles: list[MagicProjectile],
        particles: ParticleSystem,
        camera,
        sfx_volume: float,
        shake_enabled: bool,
    ) -> None:
        if not self.alive:
            return

        # Update summoned root hazards
        for h in self.hazards:
            h.update(dt)
        self.hazards = [h for h in self.hazards if h.alive]

        if not self.active:
            self.anim_time += dt * 3.0
            self.pose_frame = int(self.anim_time) % 2
            return

        self.anim_time += dt * 4.5
        if self.hurt_flash > 0.0:
            self.hurt_flash = max(0.0, self.hurt_flash - dt)

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        if self.state == "idle":
            self.facing = 1 if dx >= 0 else -1

        self.state_timer -= dt

        if self.key == "forest":
            self._ai_forest(dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled)
        elif self.key == "castle":
            self._ai_castle(dt, player, dx, projectiles, particles, camera, sfx_volume, shake_enabled)
        elif self.key == "caverns":
            self._ai_caverns(dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled)
        else:
            self._ai_shadow_lord(dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled)

        # Physics (Shadow Lord floats smoothly, others use gravity)
        if self.key != "fortress":
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)

        self.pos_x += self.vx * dt
        self.pos_x = max(float(self.arena_left + 16), min(float(self.arena_right - self.rect.width - 16), self.pos_x))
        self.rect.x = int(round(self.pos_x))

        self.pos_y += self.vy * dt
        self.rect.y = int(round(self.pos_y))

        if self.key != "fortress":
            for tile in solid_rects:
                if self.rect.colliderect(tile) and self.vy >= 0:
                    self.rect.bottom = tile.top
                    self.pos_y = float(self.rect.y)
                    self.vy = 0.0
                    if self.state == "leap_slam":
                        self._on_crystal_land(projectiles, particles, camera, sfx_volume, shake_enabled)
        else:
            # Keep Shadow Lord hovering nicely within arena vertical bounds
            min_y = self.ground_y - 290
            max_y = self.ground_y - self.rect.height - 14
            self.pos_y = max(float(min_y), min(float(max_y), self.pos_y))
            self.rect.y = int(round(self.pos_y))

    # --- BOSS 1: FOREST GUARDIAN ---
    def _ai_forest(self, dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled) -> None:
        if self.state == "idle":
            self.pose_frame = int(self.anim_time) % 2
            self.vx = (1 if dx > 0 else -1) * self.base_speed * (0.7 if abs(dx) > 150 else 0.2)
            if self.state_timer <= 0.0:
                self.attack_cycle = (self.attack_cycle + 1) % 2
                self.state = "root_windup" if self.attack_cycle == 0 else "spore_windup"
                self.state_timer = 0.55 if self.phase == 1 else 0.42
                self.vx = 0.0
        elif self.state == "root_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                # Summon 3 (or 4 in phase 2) rising root pillars around player
                count = 3 if self.phase == 1 else 4
                for i in range(count):
                    offset = (i - count // 2) * 95
                    rx = max(self.arena_left + 40, min(self.arena_right - 40, player.rect.centerx + offset))
                    self.hazards.append(RootPillar(rx, self.ground_y))
                camera.trigger_shake(intensity=8.0, duration=0.25, enabled=shake_enabled)
                self.assets.play_sfx("hit_enemy", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.65
        elif self.state == "spore_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                base_ang = math.atan2(dy, dx)
                spread = (-0.28, 0.0, 0.28) if self.phase == 1 else (-0.36, -0.12, 0.12, 0.36)
                for a in spread:
                    ang = base_ang + a
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx, self.rect.centery - 14,
                            math.cos(ang) * 320.0, math.sin(ang) * 320.0,
                            damage=self.damage, owner="enemy", color=self.accent, radius=9, lifetime=2.6,
                        )
                    )
                self.assets.play_sfx("magic_cast", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.55
        else:
            self.pose_frame = 3
            self.vx *= max(0.0, 1.0 - 5.0 * dt)
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 1.45 if self.phase == 1 else 1.05

    # --- BOSS 2: CURSED KNIGHT ---
    def _ai_castle(self, dt, player, dx, projectiles, particles, camera, sfx_volume, shake_enabled) -> None:
        if self.state == "idle":
            self.pose_frame = int(self.anim_time) % 2
            self.vx = (1 if dx > 0 else -1) * self.base_speed * (1.0 if self.phase == 1 else 1.25)
            if self.state_timer <= 0.0:
                self.attack_cycle = (self.attack_cycle + 1) % 2
                self.facing = 1 if dx >= 0 else -1
                self.state = "charge_windup" if self.attack_cycle == 0 else "cleave_windup"
                self.state_timer = 0.5 if self.phase == 1 else 0.38
                self.vx = 0.0
        elif self.state == "charge_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.state = "charging"
                self.state_timer = 0.62
                self.vx = self.facing * (470.0 if self.phase == 1 else 560.0)
                self.assets.play_sfx("sword_slash", sfx_volume)
        elif self.state == "charging":
            self.pose_frame = 3
            particles.emit_single(
                self.rect.centerx, self.rect.bottom - 10, -self.vx * 0.2, -30, 0.25, 4.0, self.accent, glow=True
            )
            if self.state_timer <= 0.0:
                self.vx = 0.0
                self.state = "recover"
                self.state_timer = 0.55
        elif self.state == "cleave_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                # Heavy greatsword shockwaves along floor
                spd = 390.0 if self.phase == 1 else 460.0
                for d in (-1, 1):
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx + d * 30, self.rect.bottom - 18,
                            d * spd, 0.0, damage=self.damage, owner="enemy", color=self.accent, radius=11, lifetime=2.2,
                        )
                    )
                camera.trigger_shake(intensity=9.5, duration=0.28, enabled=shake_enabled)
                self.assets.play_sfx("hit_enemy", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.6
        else:
            self.pose_frame = 3
            self.vx *= max(0.0, 1.0 - 6.0 * dt)
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 1.25 if self.phase == 1 else 0.9

    # --- BOSS 3: CRYSTAL BEAST ---
    def _ai_caverns(self, dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled) -> None:
        if self.state == "idle":
            self.pose_frame = int(self.anim_time) % 2
            self.vx = (1 if dx > 0 else -1) * self.base_speed * 0.85
            if self.state_timer <= 0.0:
                self.attack_cycle = (self.attack_cycle + 1) % 2
                self.facing = 1 if dx >= 0 else -1
                self.state = "prism_windup" if self.attack_cycle == 0 else "leap_windup"
                self.state_timer = 0.48 if self.phase == 1 else 0.36
                self.vx = 0.0
        elif self.state == "prism_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                base = math.atan2(dy, dx)
                count = 4 if self.phase == 1 else 6
                for i in range(count):
                    ang = base + (i - (count - 1) / 2.0) * 0.24
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx, self.rect.centery - 8,
                            math.cos(ang) * 390.0, math.sin(ang) * 390.0,
                            damage=self.damage, owner="enemy", color=(188, 114, 255), radius=9, lifetime=2.5,
                        )
                    )
                self.assets.play_sfx("magic_cast", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.5
        elif self.state == "leap_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.state = "leap_slam"
                self.vy = -660.0
                self.vx = max(-380.0, min(380.0, dx * 1.15))
                self.assets.play_sfx("jump", sfx_volume)
        elif self.state == "leap_slam":
            self.pose_frame = 3
        else:
            self.pose_frame = 3
            self.vx *= max(0.0, 1.0 - 6.0 * dt)
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 1.15 if self.phase == 1 else 0.82

    def _on_crystal_land(self, projectiles, particles, camera, sfx_volume, shake_enabled) -> None:
        self.vx = 0.0
        self.state = "recover"
        self.state_timer = 0.55
        camera.trigger_shake(intensity=11.0, duration=0.3, enabled=shake_enabled)
        particles.emit_burst(self.rect.centerx, self.rect.bottom, (176, 108, 255), count=26, speed=230.0)
        self.assets.play_sfx("hit_enemy", sfx_volume)
        for d in (-1, 1):
            projectiles.append(
                MagicProjectile(
                    self.rect.centerx + d * 24, self.rect.bottom - 16,
                    d * 340.0, -90.0, damage=self.damage, owner="enemy", color=(112, 224, 255), radius=8, lifetime=1.8,
                )
            )

    # --- FINAL BOSS 4: SHADOW LORD (Significantly harder, 4 attack patterns + Phase 2 enrage) ---
    def _ai_shadow_lord(self, dt, player, dx, dy, projectiles, particles, camera, sfx_volume, shake_enabled) -> None:
        enraged = self.phase == 2
        if self.state == "idle":
            self.pose_frame = int(self.anim_time) % 2
            # Hover smoothly toward an optimal attack altitude
            target_x = player.rect.centerx + (-240 if dx > 0 else 240)
            target_y = self.ground_y - 210 + math.sin(self.anim_time * 1.1) * 35
            self.vx = max(-self.base_speed, min(self.base_speed, (target_x - self.rect.centerx) * 1.6))
            self.vy = max(-150.0, min(150.0, (target_y - self.pos_y) * 2.4))
            if self.state_timer <= 0.0:
                self.attack_cycle = (self.attack_cycle + 1) % 4
                self.facing = 1 if dx >= 0 else -1
                if self.attack_cycle == 0:
                    self.state = "eclipse_windup"
                elif self.attack_cycle == 1:
                    self.state = "blink_windup"
                elif self.attack_cycle == 2:
                    self.state = "meteor_windup"
                else:
                    self.state = "dash_windup"
                self.state_timer = 0.34 if enraged else 0.46
                self.vx = 0.0
                self.vy = 0.0

        elif self.state == "eclipse_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                base = math.atan2(dy, dx)
                count = 7 if enraged else 5
                for i in range(count):
                    ang = base + (i - (count - 1) / 2.0) * 0.21
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx, self.rect.centery,
                            math.cos(ang) * (440.0 if enraged else 380.0),
                            math.sin(ang) * (440.0 if enraged else 380.0),
                            damage=self.damage, owner="enemy", color=(255, 52, 68), radius=10, lifetime=2.6,
                        )
                    )
                self.assets.play_sfx("magic_cast", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.38 if enraged else 0.55

        elif self.state == "blink_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                # Teleport behind/above player in a burst of dark energy
                particles.emit_burst(self.rect.centerx, self.rect.centery, (220, 38, 62), count=24, speed=220.0)
                offset_x = 220 if player.facing > 0 else -220
                nx = max(self.arena_left + 40, min(self.arena_right - self.rect.width - 40, player.rect.centerx - offset_x))
                self.pos_x = float(nx)
                self.pos_y = float(self.ground_y - 190)
                self.rect.topleft = (int(self.pos_x), int(self.pos_y))
                particles.emit_burst(self.rect.centerx, self.rect.centery, (255, 68, 82), count=24, speed=220.0)
                # Fire immediate twin shadow bolts at player
                ang = math.atan2(player.rect.centery - self.rect.centery, player.rect.centerx - self.rect.centerx)
                for off in (-0.12, 0.12):
                    projectiles.append(
                        MagicProjectile(
                            self.rect.centerx, self.rect.centery,
                            math.cos(ang + off) * 430.0, math.sin(ang + off) * 430.0,
                            damage=self.damage, owner="enemy", color=(255, 64, 72), radius=9, lifetime=2.2,
                        )
                    )
                camera.trigger_shake(intensity=7.0, duration=0.2, enabled=shake_enabled)
                self.assets.play_sfx("boss_roar", sfx_volume * 0.7)
                self.state = "recover"
                self.state_timer = 0.42 if enraged else 0.58

        elif self.state == "meteor_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.pose_frame = 3
                bolts = 6 if enraged else 4
                for _ in range(bolts):
                    mx = random.randint(self.arena_left + 70, self.arena_right - 70)
                    projectiles.append(
                        MagicProjectile(
                            mx, self.ground_y - 480,
                            random.uniform(-35, 35), 420.0 if enraged else 360.0,
                            damage=self.damage, owner="enemy", color=(255, 96, 48), radius=10, lifetime=2.2,
                        )
                    )
                camera.trigger_shake(intensity=8.5, duration=0.25, enabled=shake_enabled)
                self.assets.play_sfx("magic_cast", sfx_volume)
                self.state = "recover"
                self.state_timer = 0.45 if enraged else 0.62

        elif self.state == "dash_windup":
            self.pose_frame = 2
            if self.state_timer <= 0.0:
                self.state = "shadow_dash"
                self.state_timer = 0.52
                ang = math.atan2(dy, dx)
                spd = 620.0 if enraged else 520.0
                self.vx = math.cos(ang) * spd
                self.vy = math.sin(ang) * spd * 0.55
                self.assets.play_sfx("sword_slash", sfx_volume)

        elif self.state == "shadow_dash":
            self.pose_frame = 3
            particles.emit_single(self.rect.centerx, self.rect.centery, 0, 0, 0.28, 6.0, (240, 42, 62), glow=True)
            if self.state_timer <= 0.0:
                self.vx = 0.0
                self.vy = 0.0
                self.state = "recover"
                self.state_timer = 0.42 if enraged else 0.58

        else:
            self.pose_frame = 3
            if self.state_timer <= 0.0:
                self.state = "idle"
                self.state_timer = 0.72 if enraged else 1.05

    def draw(self, surf: pygame.Surface, camera) -> None:
        if not self.alive:
            return
        for h in self.hazards:
            h.draw(surf, camera)

        direction = "right" if self.facing >= 0 else "left"
        frames = self.assets.boss_anims[self.key][direction]
        frame = frames[self.pose_frame % len(frames)]
        if self.hurt_flash > 0.0:
            frame = frame.copy()
            frame.fill((255, 130, 130, 110), special_flags=pygame.BLEND_RGBA_ADD)
        elif self.phase == 2:
            # Subtle enraged aura glow
            sx, sy = camera.apply_pos(self.rect.centerx, self.rect.centery)
            gs = pygame.Surface((180, 180), pygame.SRCALPHA)
            pygame.draw.circle(gs, (*self.accent, 42), (90, 90), 82)
            surf.blit(gs, (sx - 90, sy - 90))

        draw_rect = frame.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 8))
        surf.blit(frame, camera.apply(draw_rect))
