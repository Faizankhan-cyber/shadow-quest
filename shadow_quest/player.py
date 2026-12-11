"""The Night Wanderer — playable dark-fantasy warrior with 8 animation states,
responsive movement, double jump, sword combat, arcane magic, potions, and power-ups.
"""
from __future__ import annotations

import pygame

from shadow_quest.effects import MagicProjectile, ParticleSystem
from shadow_quest.settings import (
    COLOR_CYAN,
    COLOR_EMERALD,
    COLOR_PURPLE,
    COYOTE_TIME,
    DOUBLE_JUMP_VELOCITY,
    GRAVITY,
    INVULN_DURATION,
    JUMP_BUFFER_TIME,
    JUMP_VELOCITY,
    MAGIC_COOLDOWN,
    MAGIC_DAMAGE,
    MAGIC_REGEN_RATE,
    MAGIC_SPELL_COST,
    MAX_FALL_SPEED,
    PLAYER_ACCEL,
    PLAYER_FRICTION,
    PLAYER_MAX_HP,
    PLAYER_MAX_MAGIC,
    PLAYER_RUN_SPEED,
    PLAYER_WALK_SPEED,
    POTION_HEAL,
    SWORD_COOLDOWN,
    SWORD_DAMAGE,
)


class Player:
    """The Night Wanderer playable character."""

    ANIM_SPEEDS = {
        "idle": 5.5,
        "walk": 9.5,
        "run": 13.5,
        "jump": 10.0,
        "fall": 10.0,
        "attack": 19.0,
        "hurt": 12.0,
        "death": 8.0,
    }

    def __init__(self, x: float, y: float, assets) -> None:
        self.assets = assets
        self.rect = pygame.Rect(int(x), int(y), 32, 62)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1  # 1 = right, -1 = left

        # Movement state
        self.on_ground = False
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.jumps_used = 0
        self.max_jumps = 2
        self.is_running = False

        # Stats & inventory
        self.hp = PLAYER_MAX_HP
        self.max_hp = PLAYER_MAX_HP
        self.magic = float(PLAYER_MAX_MAGIC)
        self.max_magic = float(PLAYER_MAX_MAGIC)
        self.coins = 0
        self.potions = 2
        self.powerup_timer = 0.0  # Shadow Surge boost timer

        # Combat state
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.attack_hit_ids: set[int] = set()
        self.magic_cooldown = 0.0
        self.invuln_timer = 0.0
        self.hurt_timer = 0.0
        self.alive = True
        self.death_done = False

        # Animation state
        self.state = "idle"
        self.anim_time = 0.0
        self.anim_index = 0
        self._step_dust_timer = 0.0

    @property
    def damage_multiplier(self) -> float:
        return 1.55 if self.powerup_timer > 0.0 else 1.0

    @property
    def speed_multiplier(self) -> float:
        return 1.22 if self.powerup_timer > 0.0 else 1.0

    def trigger_jump(self) -> None:
        if self.alive:
            self.jump_buffer = JUMP_BUFFER_TIME

    def trigger_sword_attack(self, sfx_volume: float) -> bool:
        if not self.alive or self.attack_cooldown > 0.0:
            return False
        self.attack_timer = 0.27
        self.attack_cooldown = SWORD_COOLDOWN
        self.attack_hit_ids.clear()
        self.anim_time = 0.0
        self.anim_index = 0
        self.assets.play_sfx("sword_slash", sfx_volume)
        return True

    def trigger_magic_attack(
        self, projectiles: list[MagicProjectile], particles: ParticleSystem, sfx_volume: float
    ) -> bool:
        if not self.alive or self.magic_cooldown > 0.0 or self.magic < MAGIC_SPELL_COST:
            return False
        self.magic -= MAGIC_SPELL_COST
        self.magic_cooldown = MAGIC_COOLDOWN
        px = self.rect.centerx + self.facing * 24
        py = self.rect.centery - 6
        dmg = int(MAGIC_DAMAGE * self.damage_multiplier)
        bolt_color = COLOR_PURPLE if self.powerup_timer > 0.0 else COLOR_CYAN
        projectiles.append(
            MagicProjectile(
                px, py, self.facing * 640.0, 0.0, damage=dmg, owner="player", color=bolt_color, radius=10
            )
        )
        particles.emit_burst(px, py, bolt_color, count=10, speed=110.0, gravity=0.0, glow=True)
        self.assets.play_sfx("magic_cast", sfx_volume)
        return True

    def use_potion(self, particles: ParticleSystem, sfx_volume: float) -> bool:
        if not self.alive or self.potions <= 0 or self.hp >= self.max_hp:
            return False
        self.potions -= 1
        healed = min(POTION_HEAL, self.max_hp - self.hp)
        self.hp += healed
        particles.emit_burst(self.rect.centerx, self.rect.centery, COLOR_EMERALD, count=18, speed=140.0, gravity=-40.0)
        particles.add_floating_text(self.rect.centerx, self.rect.top - 10, f"+{healed} HP", COLOR_EMERALD)
        self.assets.play_sfx("potion", sfx_volume)
        return True

    def activate_powerup(self, particles: ParticleSystem, sfx_volume: float, duration: float = 10.0) -> None:
        self.powerup_timer = max(self.powerup_timer, duration)
        self.magic = min(self.max_magic, self.magic + 35.0)
        particles.emit_burst(self.rect.centerx, self.rect.centery, COLOR_PURPLE, count=24, speed=190.0, gravity=-30.0)
        particles.add_floating_text(self.rect.centerx, self.rect.top - 14, "SHADOW SURGE!", COLOR_PURPLE)
        self.assets.play_sfx("powerup", sfx_volume)

    def get_sword_hitbox(self) -> pygame.Rect | None:
        """Active sword hitbox during middle frames of attack animation."""
        if self.attack_timer <= 0.0 or not (0.04 <= self.attack_timer <= 0.22):
            return None
        reach = 56
        if self.facing >= 0:
            return pygame.Rect(self.rect.right - 6, self.rect.top - 4, reach, self.rect.height + 4)
        return pygame.Rect(self.rect.left - reach + 6, self.rect.top - 4, reach, self.rect.height + 4)

    def take_damage(
        self,
        amount: int,
        knockback_dir: int,
        particles: ParticleSystem,
        camera,
        sfx_volume: float,
        shake_enabled: bool,
    ) -> bool:
        if not self.alive or self.invuln_timer > 0.0:
            return False
        self.hp = max(0, self.hp - amount)
        self.invuln_timer = INVULN_DURATION
        self.hurt_timer = 0.28
        self.vx = knockback_dir * 260.0
        self.vy = -240.0
        self.on_ground = False
        particles.emit_burst(self.rect.centerx, self.rect.centery, (230, 56, 74), count=14, speed=165.0)
        particles.add_floating_text(self.rect.centerx, self.rect.top - 10, f"-{amount}", (255, 86, 98))
        camera.trigger_shake(intensity=7.5, duration=0.22, enabled=shake_enabled)
        self.assets.play_sfx("player_hurt", sfx_volume)
        if self.hp <= 0:
            self.alive = False
            self.state = "death"
            self.anim_time = 0.0
            self.anim_index = 0
        return True

    def update(
        self,
        dt: float,
        keys,
        solid_rects: list[pygame.Rect],
        particles: ParticleSystem,
        world_width: int,
        world_height: int,
        sfx_volume: float,
    ) -> None:
        # Timers
        if self.attack_timer > 0.0:
            self.attack_timer = max(0.0, self.attack_timer - dt)
        if self.attack_cooldown > 0.0:
            self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        if self.magic_cooldown > 0.0:
            self.magic_cooldown = max(0.0, self.magic_cooldown - dt)
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.hurt_timer > 0.0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.powerup_timer > 0.0:
            self.powerup_timer = max(0.0, self.powerup_timer - dt)
            if random_chance(dt * 14.0):
                particles.emit_single(
                    self.rect.centerx + (self.facing * -8),
                    self.rect.centery,
                    0, -45, 0.35, 3.5, COLOR_PURPLE, glow=True,
                )

        if self.alive:
            regen = MAGIC_REGEN_RATE * (1.6 if self.powerup_timer > 0.0 else 1.0)
            self.magic = min(self.max_magic, self.magic + regen * dt)

            # Horizontal input
            move_dir = 0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                move_dir -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                move_dir += 1

            sprinting = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
            max_speed = (PLAYER_RUN_SPEED if sprinting else PLAYER_WALK_SPEED) * self.speed_multiplier
            self.is_running = sprinting and move_dir != 0

            if move_dir != 0:
                if self.attack_timer <= 0.0:
                    self.facing = move_dir
                self.vx += move_dir * PLAYER_ACCEL * dt
                self.vx = max(-max_speed, min(max_speed, self.vx))
            else:
                if abs(self.vx) <= PLAYER_FRICTION * dt:
                    self.vx = 0.0
                else:
                    self.vx -= (1 if self.vx > 0 else -1) * PLAYER_FRICTION * dt

            # Coyote & jump buffer
            if self.on_ground:
                self.coyote_timer = COYOTE_TIME
                self.jumps_used = 0
            else:
                self.coyote_timer = max(0.0, self.coyote_timer - dt)

            if self.jump_buffer > 0.0:
                self.jump_buffer = max(0.0, self.jump_buffer - dt)
                if self.coyote_timer > 0.0:
                    self.vy = JUMP_VELOCITY
                    self.on_ground = False
                    self.coyote_timer = 0.0
                    self.jump_buffer = 0.0
                    self.jumps_used = 1
                    particles.emit_dust(self.rect.centerx, self.rect.bottom, count=8)
                    self.assets.play_sfx("jump", sfx_volume)
                elif self.jumps_used < self.max_jumps:
                    self.vy = DOUBLE_JUMP_VELOCITY
                    self.jump_buffer = 0.0
                    self.jumps_used = self.max_jumps
                    particles.emit_burst(
                        self.rect.centerx, self.rect.bottom, COLOR_CYAN, count=12, speed=130.0, gravity=40.0
                    )
                    self.assets.play_sfx("double_jump", sfx_volume)
        else:
            # Slow down horizontally while dying
            self.vx *= max(0.0, 1.0 - 6.0 * dt)

        # Gravity
        self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * dt)

        # Horizontal collision
        self.pos_x += self.vx * dt
        self.pos_x = max(0.0, min(float(world_width - self.rect.width), self.pos_x))
        self.rect.x = int(round(self.pos_x))
        for tile in solid_rects:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                elif self.vx < 0:
                    self.rect.left = tile.right
                self.pos_x = float(self.rect.x)
                self.vx = 0.0

        # Vertical collision
        was_on_ground = self.on_ground
        self.pos_y += self.vy * dt
        self.rect.y = int(round(self.pos_y))
        self.on_ground = False
        for tile in solid_rects:
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                    self.on_ground = True
                    self.vy = 0.0
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                    self.vy = 0.0
                self.pos_y = float(self.rect.y)

        # Stable 1px ground probe prevents sub-pixel gravity jitter on flat floors
        if not self.on_ground and self.vy >= 0:
            probe = self.rect.move(0, 1)
            for tile in solid_rects:
                if probe.colliderect(tile):
                    self.rect.bottom = tile.top
                    self.pos_y = float(self.rect.y)
                    self.on_ground = True
                    self.vy = 0.0
                    break

        if self.on_ground and not was_on_ground:
            particles.emit_dust(self.rect.centerx, self.rect.bottom, count=6)

        # Footstep dust while running
        if self.on_ground and abs(self.vx) > 220 and self.alive:
            self._step_dust_timer += dt
            if self._step_dust_timer >= 0.16:
                self._step_dust_timer = 0.0
                particles.emit_dust(self.rect.centerx, self.rect.bottom, count=3)

        # Pitfall check
        if self.rect.top > world_height + 120 and self.alive:
            self.hp = 0
            self.alive = False
            self.state = "death"
            self.death_done = True

        self._update_animation(dt)

    def _update_animation(self, dt: float) -> None:
        if not self.alive:
            new_state = "death"
        elif self.hurt_timer > 0.0:
            new_state = "hurt"
        elif self.attack_timer > 0.0:
            new_state = "attack"
        elif not self.on_ground:
            new_state = "jump" if self.vy < 0 else "fall"
        elif abs(self.vx) > 260.0 or self.is_running:
            new_state = "run"
        elif abs(self.vx) > 20.0:
            new_state = "walk"
        else:
            new_state = "idle"

        if new_state != self.state:
            self.state = new_state
            self.anim_time = 0.0
            self.anim_index = 0

        frames = self.assets.player_anims[self.state]["right"]
        speed = self.ANIM_SPEEDS[self.state]
        self.anim_time += dt * speed
        if self.state in ("death", "attack", "hurt"):
            self.anim_index = min(len(frames) - 1, int(self.anim_time))
            if self.state == "death" and self.anim_index >= len(frames) - 1 and self.anim_time >= len(frames) + 2:
                self.death_done = True
        else:
            self.anim_index = int(self.anim_time) % len(frames)

    def draw(self, surf: pygame.Surface, camera) -> None:
        # Invulnerability blink
        if self.invuln_timer > 0.0 and self.alive and int(self.invuln_timer * 18) % 2 == 0:
            return
        direction = "right" if self.facing >= 0 else "left"
        frame = self.assets.player_anims[self.state][direction][self.anim_index]
        # Align 96x96 sprite cleanly with 32x62 collision box
        draw_rect = frame.get_rect(midbottom=(self.rect.centerx, self.rect.bottom + 8))
        surf.blit(frame, camera.apply(draw_rect))


def random_chance(prob: float) -> bool:
    import random
    return random.random() < prob
