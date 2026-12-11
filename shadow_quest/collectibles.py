"""Animated collectibles: coins, health potions, magic orbs, and Shadow Surge power-ups."""
from __future__ import annotations

import math

import pygame

from shadow_quest.effects import ParticleSystem
from shadow_quest.settings import COLOR_CYAN, COLOR_EMERALD, COLOR_GOLD, COLOR_PURPLE, SCREEN_WIDTH


class Collectible:
    """Animated pickup item in the game world."""

    def __init__(self, x: float, y: float, kind: str, assets) -> None:
        self.kind = kind  # "coin", "potion", "magic", "powerup"
        self.assets = assets
        self.base_x = float(x)
        self.base_y = float(y)
        self.rect = pygame.Rect(int(x - 14), int(y - 14), 28, 28)
        self.collected = False
        self.anim_time = (x * 0.03) % 4.0

    def update(self, dt: float) -> None:
        if self.collected:
            return
        self.anim_time += dt * 7.0
        bob = math.sin(self.anim_time * 0.7) * 5.0
        self.rect.center = (int(self.base_x), int(self.base_y + bob))

    def collect(self, player, particles: ParticleSystem, sfx_volume: float) -> None:
        if self.collected:
            return
        self.collected = True
        cx, cy = self.rect.center
        if self.kind == "coin":
            player.coins += 1
            particles.emit_burst(cx, cy, COLOR_GOLD, count=9, speed=110.0, gravity=160.0)
            particles.add_floating_text(cx, cy - 10, "+1", COLOR_GOLD)
            self.assets.play_sfx("coin", sfx_volume)
        elif self.kind == "potion":
            player.potions += 1
            particles.emit_burst(cx, cy, COLOR_EMERALD, count=12, speed=120.0, gravity=60.0)
            particles.add_floating_text(cx, cy - 10, "+1 POTION", COLOR_EMERALD)
            self.assets.play_sfx("potion", sfx_volume)
        elif self.kind == "magic":
            player.magic = min(player.max_magic, player.magic + 40.0)
            particles.emit_burst(cx, cy, COLOR_CYAN, count=12, speed=130.0, gravity=20.0)
            particles.add_floating_text(cx, cy - 10, "+40 MAGIC", COLOR_CYAN)
            self.assets.play_sfx("magic_cast", sfx_volume * 0.75)
        elif self.kind == "powerup":
            player.activate_powerup(particles, sfx_volume, duration=10.0)

    def draw(self, surf: pygame.Surface, camera) -> None:
        if self.collected:
            return
        sx, sy = camera.apply_pos(self.rect.centerx, self.rect.centery)
        if sx < -40 or sx > SCREEN_WIDTH + 40:
            return
        frames = self.assets.collectible_anims[self.kind]
        idx = int(self.anim_time) % len(frames)
        img = frames[idx]
        surf.blit(img, img.get_rect(center=(sx, sy)))
