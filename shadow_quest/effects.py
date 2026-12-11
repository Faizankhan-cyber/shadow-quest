"""Visual effects: particles, magic projectiles, slash sparks, ambient weather, and floating text."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from shadow_quest.settings import COLOR_CYAN, SCREEN_HEIGHT, SCREEN_WIDTH


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: tuple[int, int, int]
    gravity: float = 0.0
    glow: bool = False


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    life: float = 0.85
    vy: float = -48.0


class MagicProjectile:
    """Glowing arcane projectile fired by the Night Wanderer or enemies/bosses."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        damage: int,
        owner: str = "player",
        color: tuple[int, int, int] = COLOR_CYAN,
        radius: int = 9,
        lifetime: float = 2.4,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.damage = damage
        self.owner = owner  # "player" or "enemy"
        self.color = color
        self.radius = radius
        self.lifetime = lifetime
        self.alive = True
        self.age = 0.0
        self.rect = pygame.Rect(int(x - radius), int(y - radius), radius * 2, radius * 2)

    def update(self, dt: float, particles: ParticleSystem) -> None:
        self.age += dt
        self.lifetime -= dt
        if self.lifetime <= 0.0:
            self.alive = False
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rect.center = (int(self.x), int(self.y))

        # Spawn glowing trail particles
        if random.random() < 0.75:
            particles.emit_single(
                self.x + random.uniform(-3, 3),
                self.y + random.uniform(-3, 3),
                -self.vx * 0.1 + random.uniform(-25, 25),
                -self.vy * 0.1 + random.uniform(-25, 25),
                life=random.uniform(0.18, 0.34),
                size=random.uniform(2.5, 5.0),
                color=self.color,
                glow=True,
            )

    def draw(self, surf: pygame.Surface, camera) -> None:
        sx, sy = camera.apply_pos(self.x, self.y)
        if sx < -40 or sx > SCREEN_WIDTH + 40 or sy < -40 or sy > SCREEN_HEIGHT + 40:
            return
        pulse = 1.0 + 0.18 * math.sin(self.age * 18.0)
        r_outer = max(4, int(self.radius * 2.1 * pulse))
        glow = pygame.Surface((r_outer * 2 + 2, r_outer * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 65), (r_outer + 1, r_outer + 1), r_outer)
        pygame.draw.circle(glow, (*self.color, 130), (r_outer + 1, r_outer + 1), int(r_outer * 0.62))
        surf.blit(glow, (sx - r_outer - 1, sy - r_outer - 1))
        pygame.draw.circle(surf, self.color, (sx, sy), self.radius)
        pygame.draw.circle(surf, (238, 252, 255), (sx, sy), max(2, self.radius // 2))


class ParticleSystem:
    """Lightweight particle & floating-text manager optimized for 60 FPS."""

    def __init__(self, max_particles: int = 360) -> None:
        self.particles: list[Particle] = []
        self.texts: list[FloatingText] = []
        self.max_particles = max_particles
        self._ambient_timer = 0.0
        self._font: pygame.font.Font | None = None

    def _get_font(self) -> pygame.font.Font:
        if self._font is None:
            self._font = pygame.font.SysFont("georgia", 18, bold=True)
        return self._font

    def clear(self) -> None:
        self.particles.clear()
        self.texts.clear()

    def emit_single(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        size: float,
        color: tuple[int, int, int],
        gravity: float = 0.0,
        glow: bool = False,
    ) -> None:
        if len(self.particles) >= self.max_particles:
            self.particles.pop(0)
        self.particles.append(Particle(x, y, vx, vy, life, life, size, color, gravity, glow))

    def emit_burst(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 14,
        speed: float = 180.0,
        gravity: float = 280.0,
        glow: bool = True,
        size_range: tuple[float, float] = (2.5, 5.5),
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0.0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.emit_single(
                x,
                y,
                math.cos(ang) * spd,
                math.sin(ang) * spd - 35.0,
                life=random.uniform(0.24, 0.52),
                size=random.uniform(*size_range),
                color=color,
                gravity=gravity,
                glow=glow,
            )

    def emit_dust(self, x: float, y: float, count: int = 7, color: tuple[int, int, int] = (150, 154, 168)) -> None:
        for _ in range(count):
            self.emit_single(
                x + random.uniform(-12, 12),
                y,
                random.uniform(-75, 75),
                random.uniform(-70, -15),
                life=random.uniform(0.22, 0.42),
                size=random.uniform(2.5, 5.0),
                color=color,
                gravity=140.0,
                glow=False,
            )

    def emit_magic_impact(self, x: float, y: float, color: tuple[int, int, int] = COLOR_CYAN) -> None:
        self.emit_burst(x, y, color, count=22, speed=230.0, gravity=40.0, glow=True, size_range=(3.0, 6.5))
        self.emit_burst(x, y, (235, 250, 255), count=8, speed=120.0, gravity=0.0, glow=True, size_range=(2.0, 4.0))

    def emit_sword_hit(self, x: float, y: float, facing: int) -> None:
        for _ in range(12):
            vx = facing * random.uniform(70, 240)
            vy = random.uniform(-140, 80)
            col = random.choice([(235, 246, 255), COLOR_CYAN, (255, 198, 120)])
            self.emit_single(x, y, vx, vy, random.uniform(0.18, 0.36), random.uniform(2.5, 5.0), col, gravity=220.0, glow=True)

    def add_floating_text(self, x: float, y: float, text: str, color: tuple[int, int, int]) -> None:
        self.texts.append(FloatingText(x, y, text, color))

    def update(self, dt: float, world_key: str, camera) -> None:
        # Spawn atmospheric ambient particles around camera viewport
        self._ambient_timer += dt
        if self._ambient_timer >= 0.09:
            self._ambient_timer = 0.0
            wx = camera.x + random.uniform(-40, SCREEN_WIDTH + 40)
            wy = camera.y + random.uniform(40, SCREEN_HEIGHT - 30)
            if world_key == "forest":
                # Glowing green fireflies
                self.emit_single(
                    wx, wy, random.uniform(-18, 18), random.uniform(-22, 8),
                    life=random.uniform(1.4, 2.6), size=random.uniform(2.2, 3.8),
                    color=(128, 255, 152), glow=True,
                )
            elif world_key == "castle":
                # Moonlit dust & embers
                self.emit_single(
                    wx, wy, random.uniform(-28, -8), random.uniform(-10, 14),
                    life=random.uniform(1.2, 2.2), size=random.uniform(1.8, 3.2),
                    color=(172, 182, 214), glow=False,
                )
            elif world_key == "caverns":
                # Luminous purple/cyan crystal motes
                col = random.choice([(178, 108, 255), (96, 224, 255)])
                self.emit_single(
                    wx, wy, random.uniform(-14, 14), random.uniform(-28, -8),
                    life=random.uniform(1.3, 2.4), size=random.uniform(2.0, 4.0),
                    color=col, glow=True,
                )
            else:
                # Rising volcanic embers in Shadow Fortress
                col = random.choice([(255, 86, 44), (255, 166, 62), (224, 42, 62)])
                self.emit_single(
                    wx, camera.y + SCREEN_HEIGHT + 10, random.uniform(-25, 25), random.uniform(-110, -45),
                    life=random.uniform(1.4, 2.8), size=random.uniform(2.2, 4.2),
                    color=col, glow=True,
                )

        alive: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0.0:
                p.vy += p.gravity * dt
                p.x += p.vx * dt
                p.y += p.vy * dt
                alive.append(p)
        self.particles = alive

        alive_t: list[FloatingText] = []
        for t in self.texts:
            t.life -= dt
            if t.life > 0.0:
                t.y += t.vy * dt
                alive_t.append(t)
        self.texts = alive_t

    def draw(self, surf: pygame.Surface, camera) -> None:
        for p in self.particles:
            sx, sy = camera.apply_pos(p.x, p.y)
            if sx < -16 or sx > SCREEN_WIDTH + 16 or sy < -16 or sy > SCREEN_HEIGHT + 16:
                continue
            ratio = max(0.0, p.life / p.max_life)
            radius = max(1, int(p.size * (0.45 + 0.55 * ratio)))
            if p.glow:
                gr = radius * 2 + 2
                gs = pygame.Surface((gr * 2, gr * 2), pygame.SRCALPHA)
                pygame.draw.circle(gs, (*p.color, int(90 * ratio)), (gr, gr), gr)
                pygame.draw.circle(gs, (*p.color, int(215 * ratio)), (gr, gr), radius)
                surf.blit(gs, (sx - gr, sy - gr))
            else:
                pygame.draw.circle(surf, p.color, (sx, sy), radius)

        if self.texts:
            font = self._get_font()
            for t in self.texts:
                sx, sy = camera.apply_pos(t.x, t.y)
                shadow = font.render(t.text, True, (10, 10, 16))
                img = font.render(t.text, True, t.color)
                surf.blit(shadow, (sx - img.get_width() // 2 + 1, sy + 1))
                surf.blit(img, (sx - img.get_width() // 2, sy))
