"""Smooth camera with lookahead, world clamping, and screen shake."""
from __future__ import annotations

import random

import pygame

from shadow_quest.settings import SCREEN_HEIGHT, SCREEN_WIDTH


class Camera:
    """Follows the player smoothly and applies screen shake on heavy impacts."""

    def __init__(self, world_width: int, world_height: int) -> None:
        self.world_width = world_width
        self.world_height = world_height
        self.x = 0.0
        self.y = 0.0
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.shake_offset_x = 0
        self.shake_offset_y = 0

    def reset(self, target_rect: pygame.Rect) -> None:
        self.x = max(0.0, min(self.world_width - SCREEN_WIDTH, target_rect.centerx - SCREEN_WIDTH * 0.4))
        self.y = max(0.0, min(self.world_height - SCREEN_HEIGHT, target_rect.centery - SCREEN_HEIGHT * 0.55))
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.shake_offset_x = 0
        self.shake_offset_y = 0

    def trigger_shake(self, intensity: float = 8.0, duration: float = 0.22, enabled: bool = True) -> None:
        if not enabled:
            return
        self.shake_intensity = max(self.shake_intensity, intensity)
        self.shake_timer = max(self.shake_timer, duration)

    def update(self, dt: float, target_rect: pygame.Rect, facing: int) -> None:
        lookahead = 95 * facing
        desired_x = target_rect.centerx + lookahead - SCREEN_WIDTH * 0.5
        desired_y = target_rect.centery - SCREEN_HEIGHT * 0.56

        max_x = max(0, self.world_width - SCREEN_WIDTH)
        max_y = max(0, self.world_height - SCREEN_HEIGHT)
        desired_x = max(0.0, min(float(max_x), desired_x))
        desired_y = max(0.0, min(float(max_y), desired_y))

        smooth = min(1.0, 7.5 * dt)
        self.x += (desired_x - self.x) * smooth
        self.y += (desired_y - self.y) * smooth

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            mag = int(self.shake_intensity * (self.shake_timer / 0.25 + 0.35))
            self.shake_offset_x = random.randint(-mag, mag) if mag > 0 else 0
            self.shake_offset_y = random.randint(-mag, mag) if mag > 0 else 0
            if self.shake_timer <= 0.0:
                self.shake_intensity = 0.0
                self.shake_offset_x = 0
                self.shake_offset_y = 0
        else:
            self.shake_offset_x = 0
            self.shake_offset_y = 0

    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        return rect.move(-int(self.x) + self.shake_offset_x, -int(self.y) + self.shake_offset_y)

    def apply_pos(self, x: float, y: float) -> tuple[int, int]:
        return (
            int(x - self.x) + self.shake_offset_x,
            int(y - self.y) + self.shake_offset_y,
        )
