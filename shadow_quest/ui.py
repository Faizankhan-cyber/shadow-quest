"""Dark-fantasy user interface: Main Menu, Level Selection, Settings, HUD,
Pause, Victory, and Game Over screens.
"""
from __future__ import annotations

import math

import pygame

from shadow_quest.settings import (
    COLOR_BG_DARK,
    COLOR_CRIMSON,
    COLOR_CRIMSON_DARK,
    COLOR_CYAN,
    COLOR_CYAN_DARK,
    COLOR_EMERALD,
    COLOR_GOLD,
    COLOR_PANEL,
    COLOR_PANEL_BORDER,
    COLOR_PANEL_GOLD,
    COLOR_PURPLE,
    COLOR_TEXT,
    COLOR_TEXT_DIM,
    CONTROLS_HELP,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    WORLDS,
)


class Button:
    """Styled dark-fantasy interactive button."""

    def __init__(self, rect: pygame.Rect, label: str, action: str, accent=COLOR_PANEL_GOLD, enabled: bool = True) -> None:
        self.rect = rect
        self.label = label
        self.action = action
        self.accent = accent
        self.enabled = enabled

    def is_hovered(self, mouse_pos: tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(mouse_pos)

    def draw(self, surf: pygame.Surface, font: pygame.font.Font, mouse_pos: tuple[int, int]) -> None:
        hovered = self.is_hovered(mouse_pos)
        bg = (34, 38, 58) if hovered else ((18, 20, 30) if self.enabled else (14, 15, 22))
        border = self.accent if hovered else (COLOR_PANEL_BORDER if self.enabled else (46, 48, 60))
        text_col = COLOR_TEXT if self.enabled else (96, 100, 118)

        pygame.draw.rect(surf, bg, self.rect, border_radius=6)
        pygame.draw.rect(surf, border, self.rect, 2, border_radius=6)
        if hovered:
            inner = self.rect.inflate(-6, -6)
            pygame.draw.rect(surf, (*self.accent, 60), inner, 1, border_radius=4)

        txt = font.render(self.label, True, text_col)
        surf.blit(txt, txt.get_rect(center=self.rect.center))


class UIManager:
    """Renders all menus, overlays, and the in-game HUD."""

    def __init__(self) -> None:
        self.font_title = pygame.font.SysFont("georgia", 64, bold=True)
        self.font_heading = pygame.font.SysFont("georgia", 36, bold=True)
        self.font_sub = pygame.font.SysFont("georgia", 22, bold=True)
        self.font_body = pygame.font.SysFont("segoeui", 18)
        self.font_small = pygame.font.SysFont("segoeui", 14)
        self.font_hud = pygame.font.SysFont("georgia", 18, bold=True)
        self.time = 0.0

    def update(self, dt: float) -> None:
        self.time += dt

    def _draw_panel(self, surf: pygame.Surface, rect: pygame.Rect, border_color=COLOR_PANEL_GOLD, alpha: int = 232) -> None:
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((*COLOR_PANEL, alpha))
        surf.blit(panel, rect.topleft)
        pygame.draw.rect(surf, border_color, rect, 2, border_radius=8)
        pygame.draw.rect(surf, (44, 48, 68), rect.inflate(-8, -8), 1, border_radius=6)

    def _draw_menu_backdrop(self, surf: pygame.Surface, assets) -> None:
        surf.fill(COLOR_BG_DARK)
        # Subtle animated fortress + castle silhouettes
        far, _ = assets.backgrounds["castle"]
        shift = -int(self.time * 14) % far.get_width()
        surf.blit(far, (shift - far.get_width(), 0))
        surf.blit(far, (shift, 0))

        # Dark atmospheric veil
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((8, 9, 16, 155))
        surf.blit(veil, (0, 0))

        # Floating arcane embers
        for i in range(22):
            px = int((i * 73 + self.time * (18 + (i % 4) * 6)) % SCREEN_WIDTH)
            py = int((i * 59 - self.time * (12 + (i % 3) * 8)) % SCREEN_HEIGHT)
            col = COLOR_CYAN if i % 2 == 0 else COLOR_GOLD
            pygame.draw.circle(surf, col, (px, py), 2 + (i % 2))

    # ------------------------------------------------------------------
    # MAIN MENU
    # ------------------------------------------------------------------
    def get_main_menu_buttons(self) -> list[Button]:
        cx = SCREEN_WIDTH // 2
        bw, bh = 280, 52
        return [
            Button(pygame.Rect(cx - bw // 2, 290, bw, bh), "PLAY", "play", COLOR_CYAN),
            Button(pygame.Rect(cx - bw // 2, 358, bw, bh), "LEVEL SELECT", "level_select", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - bw // 2, 426, bw, bh), "SETTINGS", "settings", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - bw // 2, 494, bw, bh), "EXIT", "exit", COLOR_CRIMSON),
        ]

    def draw_main_menu(self, surf: pygame.Surface, assets, save_data: dict, mouse_pos: tuple[int, int]) -> list[Button]:
        self._draw_menu_backdrop(surf, assets)

        # Animated Night Wanderer showcase on left
        frames = assets.player_anims["idle"]["right"]
        hero = frames[int(self.time * 5.0) % len(frames)]
        hero_big = pygame.transform.scale(hero, (192, 192))
        surf.blit(hero_big, (150, 295 + int(math.sin(self.time * 2.2) * 5)))

        # Title with cyan/gold dark-fantasy glow
        title_shadow = self.font_title.render("SHADOW QUEST", True, (6, 8, 14))
        title_glow = self.font_title.render("SHADOW QUEST", True, COLOR_CYAN_DARK)
        title_main = self.font_title.render("SHADOW QUEST", True, COLOR_TEXT)
        cx = SCREEN_WIDTH // 2
        surf.blit(title_glow, title_glow.get_rect(center=(cx, 128)))
        surf.blit(title_shadow, title_shadow.get_rect(center=(cx + 3, 125)))
        surf.blit(title_main, title_main.get_rect(center=(cx, 122)))

        sub = self.font_sub.render("CHRONICLES OF THE NIGHT WANDERER", True, COLOR_PANEL_GOLD)
        surf.blit(sub, sub.get_rect(center=(cx, 178)))
        pygame.draw.line(surf, COLOR_PANEL_GOLD, (cx - 210, 206), (cx + 210, 206), 2)

        # Total coins & unlocked worlds summary
        unlocked = save_data["unlocked_level"]
        coins = save_data["total_coins"]
        stat = self.font_body.render(f"Worlds Unlocked: {unlocked}/4   |   Total Coins: {coins}", True, COLOR_TEXT_DIM)
        surf.blit(stat, stat.get_rect(center=(cx, 238)))

        buttons = self.get_main_menu_buttons()
        for btn in buttons:
            btn.draw(surf, self.font_sub, mouse_pos)

        # Controls card on right side
        ctrl_rect = pygame.Rect(SCREEN_WIDTH - 360, 290, 310, 256)
        self._draw_panel(surf, ctrl_rect, COLOR_PANEL_BORDER, alpha=210)
        ch = self.font_sub.render("CONTROLS", True, COLOR_CYAN)
        surf.blit(ch, (ctrl_rect.x + 20, ctrl_rect.y + 16))
        y = ctrl_rect.y + 54
        for key_txt, desc in CONTROLS_HELP:
            kt = self.font_small.render(key_txt, True, COLOR_GOLD)
            dt = self.font_small.render(desc, True, COLOR_TEXT_DIM)
            surf.blit(kt, (ctrl_rect.x + 20, y))
            surf.blit(dt, (ctrl_rect.x + 135, y))
            y += 30

        return buttons

    # ------------------------------------------------------------------
    # LEVEL SELECTION
    # ------------------------------------------------------------------
    def draw_level_select(self, surf: pygame.Surface, assets, save_sys, mouse_pos: tuple[int, int]) -> list[Button]:
        self._draw_menu_backdrop(surf, assets)
        cx = SCREEN_WIDTH // 2
        heading = self.font_heading.render("SELECT REALM", True, COLOR_TEXT)
        surf.blit(heading, heading.get_rect(center=(cx, 66)))

        buttons: list[Button] = []
        card_w, card_h = 276, 410
        gap = 24
        start_x = (SCREEN_WIDTH - (card_w * 4 + gap * 3)) // 2

        for idx, world in enumerate(WORLDS):
            lid = world["id"]
            unlocked = save_sys.is_level_unlocked(lid)
            completed = save_sys.is_level_completed(lid)
            best_coins = save_sys.data["best_coins_per_level"].get(str(lid), 0)

            rect = pygame.Rect(start_x + idx * (card_w + gap), 130, card_w, card_h)
            accent = world["accent"] if unlocked else (72, 76, 92)
            self._draw_panel(surf, rect, accent, alpha=230)

            # World mini banner preview
            preview_rect = pygame.Rect(rect.x + 12, rect.y + 12, card_w - 24, 118)
            far, _ = assets.backgrounds[world["key"]]
            mini = pygame.transform.smoothscale(far, preview_rect.size)
            pygame.draw.rect(surf, world["sky_bottom"], preview_rect)
            surf.blit(mini, preview_rect.topleft)
            if not unlocked:
                lock_veil = pygame.Surface(preview_rect.size, pygame.SRCALPHA)
                lock_veil.fill((8, 8, 14, 175))
                surf.blit(lock_veil, preview_rect.topleft)
            pygame.draw.rect(surf, accent, preview_rect, 2)

            # Status badge
            badge_text = "COMPLETED" if completed else ("UNLOCKED" if unlocked else "LOCKED")
            badge_col = COLOR_EMERALD if completed else (COLOR_CYAN if unlocked else COLOR_CRIMSON)
            b_surf = self.font_small.render(badge_text, True, badge_col)
            surf.blit(b_surf, (rect.x + 18, rect.y + 142))

            # World Name & Boss
            name_s = self.font_sub.render(f"{lid}. {world['name']}", True, COLOR_TEXT if unlocked else COLOR_TEXT_DIM)
            surf.blit(name_s, (rect.x + 18, rect.y + 168))
            boss_s = self.font_small.render(f"Boss: {world['boss_name']}", True, accent)
            surf.blit(boss_s, (rect.x + 18, rect.y + 200))

            # Wrapped description
            self._draw_wrapped_text(
                surf, world["description"], self.font_small, COLOR_TEXT_DIM,
                pygame.Rect(rect.x + 18, rect.y + 228, card_w - 36, 75),
            )

            best_s = self.font_small.render(f"Best Coins: {best_coins}", True, COLOR_GOLD)
            surf.blit(best_s, (rect.x + 18, rect.y + 312))

            btn_label = "REPLAY" if completed else ("ENTER" if unlocked else "LOCKED")
            btn = Button(
                pygame.Rect(rect.x + 24, rect.bottom - 62, card_w - 48, 44),
                btn_label,
                f"start_level_{lid}",
                accent=accent,
                enabled=unlocked,
            )
            btn.draw(surf, self.font_sub, mouse_pos)
            buttons.append(btn)

        back_btn = Button(pygame.Rect(cx - 110, 586, 220, 48), "BACK TO MENU", "menu", COLOR_PANEL_GOLD)
        back_btn.draw(surf, self.font_sub, mouse_pos)
        buttons.append(back_btn)
        return buttons

    # ------------------------------------------------------------------
    # SETTINGS MENU
    # ------------------------------------------------------------------
    def draw_settings(self, surf: pygame.Surface, assets, save_data: dict, mouse_pos: tuple[int, int]) -> list[Button]:
        self._draw_menu_backdrop(surf, assets)
        cx = SCREEN_WIDTH // 2
        panel = pygame.Rect(cx - 280, 110, 560, 490)
        self._draw_panel(surf, panel, COLOR_PANEL_GOLD)

        title = self.font_heading.render("SETTINGS", True, COLOR_TEXT)
        surf.blit(title, title.get_rect(center=(cx, 155)))

        s = save_data["settings"]
        sfx_pct = int(round(s["sfx_volume"] * 100))
        mus_pct = int(round(s["music_volume"] * 100))
        shake_txt = "ON" if s["screen_shake"] else "OFF"
        ctrl_txt = "ON" if s["show_controls"] else "OFF"

        buttons = [
            Button(pygame.Rect(cx - 210, 215, 420, 46), f"SFX Volume: {sfx_pct}%  (Click to Cycle)", "cycle_sfx", COLOR_CYAN),
            Button(pygame.Rect(cx - 210, 275, 420, 46), f"Music Volume: {mus_pct}%  (Click to Cycle)", "cycle_music", COLOR_CYAN),
            Button(pygame.Rect(cx - 210, 335, 420, 46), f"Screen Shake: {shake_txt}", "toggle_shake", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - 210, 395, 420, 46), f"In-Game Controls Hint: {ctrl_txt}", "toggle_controls", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - 210, 455, 420, 44), "Reset Saved Progress", "reset_save", COLOR_CRIMSON),
            Button(pygame.Rect(cx - 120, 526, 240, 48), "BACK", "menu", COLOR_PANEL_GOLD),
        ]
        for btn in buttons:
            btn.draw(surf, self.font_body, mouse_pos)
        return buttons

    # ------------------------------------------------------------------
    # IN-GAME HUD
    # ------------------------------------------------------------------
    def draw_hud(self, surf: pygame.Surface, player, level, show_controls: bool) -> None:
        # Top-left player status panel
        hud_panel = pygame.Rect(16, 14, 326, 114)
        self._draw_panel(surf, hud_panel, COLOR_PANEL_BORDER, alpha=195)

        # Health bar
        self._draw_bar(surf, pygame.Rect(30, 28, 224, 20), player.hp, player.max_hp, COLOR_CRIMSON, COLOR_CRIMSON_DARK, "HP")
        # Magic bar
        self._draw_bar(surf, pygame.Rect(30, 56, 224, 18), player.magic, player.max_magic, COLOR_CYAN, COLOR_CYAN_DARK, "MP")

        # Coins & Potions row
        coin_txt = self.font_hud.render(f"Coins: {player.coins}", True, COLOR_GOLD)
        pot_txt = self.font_hud.render(f"Potions [Q]: {player.potions}", True, COLOR_EMERALD)
        surf.blit(coin_txt, (30, 86))
        surf.blit(pot_txt, (162, 86))

        # Powerup indicator
        if player.powerup_timer > 0.0:
            p_rect = pygame.Rect(16, 136, 220, 24)
            self._draw_bar(
                surf, p_rect, player.powerup_timer, 10.0, COLOR_PURPLE, (54, 24, 92), "SHADOW SURGE"
            )

        # Top-right current level badge (auto-sized so title never clips)
        l_name = self.font_hud.render(f"WORLD {level.id}: {level.name.upper()}", True, COLOR_TEXT)
        l_sub = self.font_small.render(level.subtitle, True, level.meta["accent"])
        badge_w = max(310, max(l_name.get_width(), l_sub.get_width()) + 32)
        lvl_panel = pygame.Rect(SCREEN_WIDTH - badge_w - 16, 14, badge_w, 62)
        self._draw_panel(surf, lvl_panel, level.meta["accent"], alpha=190)
        surf.blit(l_name, (lvl_panel.x + 16, lvl_panel.y + 10))
        surf.blit(l_sub, (lvl_panel.x + 16, lvl_panel.y + 36))

        # Boss Health Bar (visible when boss is active & alive)
        boss = level.boss
        if boss is not None and boss.active and boss.alive:
            bw = 560
            bx = (SCREEN_WIDTH - bw) // 2
            by = SCREEN_HEIGHT - 74
            b_panel = pygame.Rect(bx - 16, by - 32, bw + 32, 62)
            self._draw_panel(surf, b_panel, boss.accent, alpha=215)
            phase_tag = " — ENRAGED" if boss.phase >= 2 else ""
            b_lbl = self.font_hud.render(f"{boss.name.upper()}{phase_tag}", True, boss.accent)
            surf.blit(b_lbl, b_lbl.get_rect(center=(SCREEN_WIDTH // 2, by - 14)))
            self._draw_bar(surf, pygame.Rect(bx, by + 2, bw, 18), boss.hp, boss.max_hp, boss.accent, (44, 18, 28), "")

        # Compact bottom-left controls reminder
        if show_controls and (boss is None or not boss.active):
            bar = pygame.Rect(16, SCREEN_HEIGHT - 36, 720, 24)
            bg = pygame.Surface(bar.size, pygame.SRCALPHA)
            bg.fill((12, 14, 22, 165))
            surf.blit(bg, bar.topleft)
            hint = self.font_small.render(
                "Move: A/D or Arrows | Sprint: Shift | Jump/Double Jump: Space | Sword: LMB/J | Magic: RMB/K | Potion: Q | Pause: ESC",
                True,
                COLOR_TEXT_DIM,
            )
            surf.blit(hint, (bar.x + 10, bar.y + 3))

    def _draw_bar(self, surf, rect: pygame.Rect, value: float, max_value: float, fill_col, bg_col, label: str) -> None:
        pygame.draw.rect(surf, bg_col, rect, border_radius=4)
        ratio = max(0.0, min(1.0, value / max(1.0, max_value)))
        fw = int(rect.width * ratio)
        if fw > 0:
            pygame.draw.rect(surf, fill_col, (rect.x, rect.y, fw, rect.height), border_radius=4)
        pygame.draw.rect(surf, COLOR_PANEL_BORDER, rect, 2, border_radius=4)
        if label:
            txt = self.font_small.render(f"{label} {int(value)}/{int(max_value)}", True, COLOR_TEXT)
            surf.blit(txt, (rect.x + 8, rect.y + 1))

    # ------------------------------------------------------------------
    # OVERLAYS: PAUSE, VICTORY, GAME OVER
    # ------------------------------------------------------------------
    def draw_pause(self, surf: pygame.Surface, mouse_pos: tuple[int, int]) -> list[Button]:
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((6, 7, 12, 165))
        surf.blit(veil, (0, 0))

        cx = SCREEN_WIDTH // 2
        panel = pygame.Rect(cx - 190, 165, 380, 360)
        self._draw_panel(surf, panel, COLOR_PANEL_GOLD)
        h = self.font_heading.render("PAUSED", True, COLOR_TEXT)
        surf.blit(h, h.get_rect(center=(cx, 215)))

        buttons = [
            Button(pygame.Rect(cx - 130, 260, 260, 48), "RESUME", "resume", COLOR_CYAN),
            Button(pygame.Rect(cx - 130, 320, 260, 48), "RESTART LEVEL", "restart", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - 130, 380, 260, 48), "MAIN MENU", "menu", COLOR_PANEL_GOLD),
            Button(pygame.Rect(cx - 130, 440, 260, 48), "EXIT", "exit", COLOR_CRIMSON),
        ]
        for btn in buttons:
            btn.draw(surf, self.font_sub, mouse_pos)
        return buttons

    def draw_victory(self, surf: pygame.Surface, level, coins: int, mouse_pos: tuple[int, int]) -> list[Button]:
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((6, 10, 14, 180))
        surf.blit(veil, (0, 0))

        cx = SCREEN_WIDTH // 2
        panel = pygame.Rect(cx - 260, 140, 520, 410)
        self._draw_panel(surf, panel, COLOR_GOLD)

        is_final = level.id == 4
        title_txt = "SHADOW LORD VANQUISHED!" if is_final else "BOSS DEFEATED!"
        h = self.font_heading.render(title_txt, True, COLOR_GOLD)
        surf.blit(h, h.get_rect(center=(cx, 200)))

        sub = self.font_sub.render(f"Level Completed: {level.name}", True, COLOR_TEXT)
        surf.blit(sub, sub.get_rect(center=(cx, 254)))

        boss_line = self.font_body.render(f"Guardian Slain: {level.meta['boss_name']}", True, level.meta["accent"])
        surf.blit(boss_line, boss_line.get_rect(center=(cx, 294)))

        coin_line = self.font_sub.render(f"Coins Collected: {coins}", True, COLOR_GOLD)
        surf.blit(coin_line, coin_line.get_rect(center=(cx, 336)))

        if is_final:
            note = self.font_body.render("The Night Wanderer has freed the four realms!", True, COLOR_CYAN)
        else:
            note = self.font_body.render(f"Next World Unlocked: {WORLDS[level.id]['name']}", True, COLOR_EMERALD)
        surf.blit(note, note.get_rect(center=(cx, 376)))

        cont_label = "CONTINUE TO NEXT WORLD" if not is_final else "RETURN TO LEVEL SELECT"
        cont_action = "next_level" if not is_final else "level_select"
        buttons = [
            Button(pygame.Rect(cx - 170, 418, 340, 50), cont_label, cont_action, COLOR_CYAN),
            Button(pygame.Rect(cx - 130, 480, 260, 44), "MAIN MENU", "menu", COLOR_PANEL_GOLD),
        ]
        for btn in buttons:
            btn.draw(surf, self.font_body, mouse_pos)
        return buttons

    def draw_game_over(self, surf: pygame.Surface, level, mouse_pos: tuple[int, int]) -> list[Button]:
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((16, 4, 8, 190))
        surf.blit(veil, (0, 0))

        cx = SCREEN_WIDTH // 2
        panel = pygame.Rect(cx - 220, 175, 440, 330)
        self._draw_panel(surf, panel, COLOR_CRIMSON)

        h = self.font_heading.render("YOU HAVE FALLEN", True, COLOR_CRIMSON)
        surf.blit(h, h.get_rect(center=(cx, 232)))
        sub = self.font_body.render(f"Defeated in {level.name}", True, COLOR_TEXT_DIM)
        surf.blit(sub, sub.get_rect(center=(cx, 278)))

        buttons = [
            Button(pygame.Rect(cx - 135, 326, 270, 50), "RETRY LEVEL", "restart", COLOR_CYAN),
            Button(pygame.Rect(cx - 135, 392, 270, 48), "MAIN MENU", "menu", COLOR_PANEL_GOLD),
        ]
        for btn in buttons:
            btn.draw(surf, self.font_sub, mouse_pos)
        return buttons

    @staticmethod
    def _draw_wrapped_text(surf, text: str, font, color, rect: pygame.Rect) -> None:
        words = text.split(" ")
        lines: list[str] = []
        curr = ""
        for w in words:
            test = f"{curr} {w}".strip()
            if font.size(test)[0] <= rect.width:
                curr = test
            else:
                if curr:
                    lines.append(curr)
                curr = w
        if curr:
            lines.append(curr)
        y = rect.y
        for line in lines:
            if y + font.get_height() > rect.bottom:
                break
            surf.blit(font.render(line, True, color), (rect.x, y))
            y += font.get_height() + 3
