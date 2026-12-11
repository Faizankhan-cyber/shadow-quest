"""Main entry point and game state controller for SHADOW QUEST."""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly as `python shadow_quest/main.py` as well as `python -m shadow_quest.main`
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from shadow_quest.assets_loader import AssetManager
from shadow_quest.camera import Camera
from shadow_quest.effects import MagicProjectile, ParticleSystem
from shadow_quest.levels import Level
from shadow_quest.player import Player
from shadow_quest.save_system import SaveSystem
from shadow_quest.settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, SWORD_DAMAGE, TITLE
from shadow_quest.ui import Button, UIManager


class ShadowQuestGame:
    """Core game engine managing menus, active level gameplay, combat, and auto-saving."""

    def __init__(self, headless: bool = False) -> None:
        pygame.init()
        audio_ok = False
        if not headless:
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                audio_ok = True
            except pygame.error:
                audio_ok = False

        flags = 0
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        self.save_sys = SaveSystem()
        self.assets = AssetManager(audio_enabled=audio_ok)
        self.ui = UIManager()
        self.particles = ParticleSystem()

        self.state = "menu"  # menu, level_select, settings, playing, paused, victory, game_over
        self.current_level_id = self.save_sys.data["unlocked_level"]
        self.level: Level | None = None
        self.player: Player | None = None
        self.camera: Camera | None = None
        self.projectiles: list[MagicProjectile] = []
        self.active_buttons: list[Button] = []
        self.victory_recorded = False

        self.assets.play_bgm("menu", self.music_volume)

    @property
    def sfx_volume(self) -> float:
        return float(self.save_sys.data["settings"]["sfx_volume"])

    @property
    def music_volume(self) -> float:
        return float(self.save_sys.data["settings"]["music_volume"])

    @property
    def screen_shake_enabled(self) -> bool:
        return bool(self.save_sys.data["settings"]["screen_shake"])

    @property
    def show_controls(self) -> bool:
        return bool(self.save_sys.data["settings"]["show_controls"])

    def start_level(self, level_id: int) -> None:
        """Load the specified world, reset player/camera/particles, and start playing."""
        self.current_level_id = max(1, min(4, level_id))
        self.level = Level(self.current_level_id, self.assets)
        sx, sy = self.level.spawn_point
        self.player = Player(sx, sy, self.assets)
        self.camera = Camera(self.level.width, self.level.height)
        self.camera.reset(self.player.rect)
        self.projectiles.clear()
        self.particles.clear()
        self.victory_recorded = False
        self.state = "playing"
        self.assets.play_bgm(self.level.key, self.music_volume)

    def handle_action(self, action: str) -> None:
        self.assets.play_sfx("menu_select", self.sfx_volume)
        if action == "play":
            self.start_level(self.save_sys.data["unlocked_level"])
        elif action == "level_select":
            self.state = "level_select"
            self.assets.play_bgm("menu", self.music_volume)
        elif action == "settings":
            self.state = "settings"
        elif action == "menu":
            self.state = "menu"
            self.assets.play_bgm("menu", self.music_volume)
        elif action == "exit":
            self.running = False
        elif action == "resume":
            self.state = "playing"
        elif action == "restart":
            self.start_level(self.current_level_id)
        elif action == "next_level":
            next_id = min(4, self.current_level_id + 1)
            self.start_level(next_id)
        elif action.startswith("start_level_"):
            lid = int(action.split("_")[-1])
            if self.save_sys.is_level_unlocked(lid):
                self.start_level(lid)
        elif action == "cycle_sfx":
            vals = [0.0, 0.35, 0.7, 1.0]
            curr = self.sfx_volume
            nxt = vals[(min(range(len(vals)), key=lambda i: abs(vals[i] - curr)) + 1) % len(vals)]
            self.save_sys.data["settings"]["sfx_volume"] = nxt
            self.save_sys.save()
        elif action == "cycle_music":
            vals = [0.0, 0.25, 0.45, 0.75]
            curr = self.music_volume
            nxt = vals[(min(range(len(vals)), key=lambda i: abs(vals[i] - curr)) + 1) % len(vals)]
            self.save_sys.data["settings"]["music_volume"] = nxt
            self.save_sys.save()
            self.assets.play_bgm("menu" if self.state != "playing" else self.level.key, nxt)
        elif action == "toggle_shake":
            self.save_sys.data["settings"]["screen_shake"] = not self.screen_shake_enabled
            self.save_sys.save()
        elif action == "toggle_controls":
            self.save_sys.data["settings"]["show_controls"] = not self.show_controls
            self.save_sys.save()
        elif action == "reset_save":
            self.save_sys.reset_progress()

    def handle_events(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == "playing":
                        self.state = "paused"
                    elif self.state == "paused":
                        self.state = "playing"
                    elif self.state in ("level_select", "settings"):
                        self.state = "menu"
                elif self.state == "playing" and self.player is not None:
                    if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                        self.player.trigger_jump()
                    elif event.key == pygame.K_j:
                        self.player.trigger_sword_attack(self.sfx_volume)
                    elif event.key == pygame.K_k:
                        self.player.trigger_magic_attack(self.projectiles, self.particles, self.sfx_volume)
                    elif event.key == pygame.K_q:
                        self.player.use_potion(self.particles, self.sfx_volume)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.state == "playing" and self.player is not None:
                    if event.button == 1:
                        self.player.trigger_sword_attack(self.sfx_volume)
                    elif event.button == 3:
                        self.player.trigger_magic_attack(self.projectiles, self.particles, self.sfx_volume)
                elif event.button == 1:
                    for btn in self.active_buttons:
                        if btn.is_hovered(mouse_pos):
                            self.handle_action(btn.action)
                            break

    def update_gameplay(self, dt: float) -> None:
        assert self.level is not None and self.player is not None and self.camera is not None
        level = self.level
        player = self.player
        keys = pygame.key.get_pressed()

        level.update(dt)
        player.update(dt, keys, level.solid_rects, self.particles, level.width, level.height, self.sfx_volume)
        self.camera.update(dt, player.rect, player.facing)
        self.particles.update(dt, level.key, self.camera)

        # Collectibles
        for item in level.collectibles:
            if not item.collected and player.alive and player.rect.colliderect(item.rect):
                item.collect(player, self.particles, self.sfx_volume)

        # Environmental hazards (molten lava / crystal lake)
        for hz in level.hazards:
            if player.alive and player.rect.colliderect(hz.rect):
                kb = -player.facing
                player.take_damage(hz.damage, kb, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled)
                player.vy = -520.0  # bounce out of lava/water

        # Sword hitbox checks
        sword_box = player.get_sword_hitbox()
        sword_dmg = int(SWORD_DAMAGE * player.damage_multiplier)

        # Enemies update & combat
        for enemy in level.enemies:
            if not enemy.alive:
                continue
            enemy.update(dt, player, level.solid_rects, self.projectiles, self.particles)

            if sword_box is not None and id(enemy) not in player.attack_hit_ids and sword_box.colliderect(enemy.rect):
                player.attack_hit_ids.add(id(enemy))
                enemy.take_damage(sword_dmg, player.facing, self.particles, level.collectibles, self.sfx_volume)
                self.camera.trigger_shake(4.5, 0.12, self.screen_shake_enabled)

            if enemy.alive and player.alive and player.rect.colliderect(enemy.rect):
                kb = 1 if player.rect.centerx >= enemy.rect.centerx else -1
                player.take_damage(enemy.damage, kb, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled)

        # Boss arena activation & combat
        boss = level.boss
        if boss is not None and boss.alive:
            if not boss.active and player.rect.centerx >= level.boss_trigger_x:
                boss.activate(self.sfx_volume, self.camera, self.screen_shake_enabled)
            boss.update(
                dt, player, level.solid_rects, self.projectiles, self.particles,
                self.camera, self.sfx_volume, self.screen_shake_enabled,
            )

            if boss.active:
                if sword_box is not None and id(boss) not in player.attack_hit_ids and sword_box.colliderect(boss.rect):
                    player.attack_hit_ids.add(id(boss))
                    boss.take_damage(sword_dmg, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled)
                    self.camera.trigger_shake(5.5, 0.14, self.screen_shake_enabled)

                if boss.alive and player.alive and player.rect.colliderect(boss.rect):
                    kb = 1 if player.rect.centerx >= boss.rect.centerx else -1
                    player.take_damage(boss.damage, kb, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled)

                for hazard in boss.hazards:
                    if hazard.is_damaging and player.alive and player.rect.colliderect(hazard.rect):
                        kb = 1 if player.rect.centerx >= hazard.rect.centerx else -1
                        player.take_damage(
                            boss.damage, kb, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled
                        )

        # Magic projectiles update & collisions
        for proj in self.projectiles:
            if not proj.alive:
                continue
            proj.update(dt, self.particles)
            # Wall collision
            if any(proj.rect.colliderect(t) for t in level.solid_rects):
                proj.alive = False
                self.particles.emit_magic_impact(proj.x, proj.y, proj.color)
                continue

            if proj.owner == "player":
                hit_any = False
                for enemy in level.enemies:
                    if enemy.alive and proj.rect.colliderect(enemy.rect):
                        kb = 1 if proj.vx >= 0 else -1
                        enemy.take_damage(
                            proj.damage, kb, self.particles, level.collectibles, self.sfx_volume, is_magic=True
                        )
                        proj.alive = False
                        hit_any = True
                        break
                if not hit_any and boss is not None and boss.alive and boss.active and proj.rect.colliderect(boss.rect):
                    boss.take_damage(
                        proj.damage, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled, is_magic=True
                    )
                    proj.alive = False
            else:
                if player.alive and proj.rect.colliderect(player.rect):
                    kb = 1 if proj.vx >= 0 else -1
                    player.take_damage(proj.damage, kb, self.particles, self.camera, self.sfx_volume, self.screen_shake_enabled)
                    self.particles.emit_magic_impact(proj.x, proj.y, proj.color)
                    proj.alive = False

        self.projectiles = [p for p in self.projectiles if p.alive]

        # Check victory / game over transitions
        if boss is not None and not boss.alive:
            if not self.victory_recorded:
                self.victory_recorded = True
                self.save_sys.record_level_victory(level.id, player.coins)
                self.state = "victory"
        elif not player.alive and player.death_done:
            self.assets.play_sfx("game_over", self.sfx_volume)
            self.state = "game_over"

    def render(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        self.active_buttons = []

        if self.state == "menu":
            self.active_buttons = self.ui.draw_main_menu(self.screen, self.assets, self.save_sys.data, mouse_pos)
        elif self.state == "level_select":
            self.active_buttons = self.ui.draw_level_select(self.screen, self.assets, self.save_sys, mouse_pos)
        elif self.state == "settings":
            self.active_buttons = self.ui.draw_settings(self.screen, self.assets, self.save_sys.data, mouse_pos)
        else:
            # Draw active world scene
            assert self.level is not None and self.player is not None and self.camera is not None
            self.level.draw_background(self.screen, self.camera)
            self.level.draw_world(self.screen, self.camera)
            for enemy in self.level.enemies:
                enemy.draw(self.screen, self.camera)
            if self.level.boss is not None:
                self.level.boss.draw(self.screen, self.camera)
            self.player.draw(self.screen, self.camera)
            for proj in self.projectiles:
                proj.draw(self.screen, self.camera)
            self.particles.draw(self.screen, self.camera)
            self.ui.draw_hud(self.screen, self.player, self.level, self.show_controls)

            if self.state == "paused":
                self.active_buttons = self.ui.draw_pause(self.screen, mouse_pos)
            elif self.state == "victory":
                self.active_buttons = self.ui.draw_victory(self.screen, self.level, self.player.coins, mouse_pos)
            elif self.state == "game_over":
                self.active_buttons = self.ui.draw_game_over(self.screen, self.level, mouse_pos)

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            self.ui.update(dt)
            if self.state == "playing":
                self.update_gameplay(dt)
            self.render()
        pygame.quit()


def main() -> None:
    game = ShadowQuestGame()
    game.run()


if __name__ == "__main__":
    main()
