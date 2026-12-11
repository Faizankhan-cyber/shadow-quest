"""Efficient runtime asset loader and cache for Shadow Quest."""
from __future__ import annotations

import pygame

from shadow_quest.asset_generator import ENEMY_KINDS, ensure_all_assets
from shadow_quest.settings import BACKGROUNDS_DIR, IMAGES_DIR, SOUNDS_DIR, SPRITES_DIR, TILE_SIZE


class AssetManager:
    """Loads, slices, and caches all sprite sheets, tiles, backgrounds, and sounds."""

    def __init__(self, audio_enabled: bool = True) -> None:
        ensure_all_assets()
        self.audio_enabled = audio_enabled and pygame.mixer.get_init() is not None
        self.player_anims: dict[str, dict[str, list[pygame.Surface]]] = {}
        self.enemy_anims: dict[str, dict[str, list[pygame.Surface]]] = {}
        self.boss_anims: dict[str, dict[str, list[pygame.Surface]]] = {}
        self.collectible_anims: dict[str, list[pygame.Surface]] = {}
        self.tiles: dict[str, tuple[pygame.Surface, pygame.Surface]] = {}
        self.backgrounds: dict[str, tuple[pygame.Surface, pygame.Surface]] = {}
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.current_bgm: str | None = None

        self._load_player()
        self._load_enemies()
        self._load_bosses()
        self._load_collectibles()
        self._load_tiles()
        self._load_backgrounds()
        self._load_sounds()

    @staticmethod
    def _load_img(path) -> pygame.Surface:
        surf = pygame.image.load(str(path))
        if pygame.display.get_surface() is not None:
            return surf.convert_alpha()
        return surf

    def _load_player(self) -> None:
        sheet = self._load_img(SPRITES_DIR / "player_sheet.png")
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
        for row, (name, count) in enumerate(states):
            right_frames = []
            left_frames = []
            for col in range(count):
                frame = sheet.subsurface((col * fw, row * fh, fw, fh)).copy()
                right_frames.append(frame)
                left_frames.append(pygame.transform.flip(frame, True, False))
            self.player_anims[name] = {"right": right_frames, "left": left_frames}

    def _load_enemies(self) -> None:
        sheet = self._load_img(SPRITES_DIR / "enemies_sheet.png")
        fw, fh = 72, 72
        for row, kind in enumerate(ENEMY_KINDS):
            right_frames = []
            left_frames = []
            for col in range(4):
                frame = sheet.subsurface((col * fw, row * fh, fw, fh)).copy()
                right_frames.append(frame)
                left_frames.append(pygame.transform.flip(frame, True, False))
            self.enemy_anims[kind] = {"right": right_frames, "left": left_frames}

    def _load_bosses(self) -> None:
        for key in ("forest", "castle", "caverns", "fortress"):
            sheet = self._load_img(SPRITES_DIR / f"boss_{key}.png")
            fw = sheet.get_width() // 4
            fh = sheet.get_height()
            right_frames = []
            left_frames = []
            for col in range(4):
                frame = sheet.subsurface((col * fw, 0, fw, fh)).copy()
                right_frames.append(frame)
                left_frames.append(pygame.transform.flip(frame, True, False))
            self.boss_anims[key] = {"right": right_frames, "left": left_frames}

    def _load_collectibles(self) -> None:
        sheet = self._load_img(SPRITES_DIR / "collectibles_sheet.png")
        fw, fh = 36, 36
        names = ["coin", "potion", "magic", "powerup"]
        for row, name in enumerate(names):
            self.collectible_anims[name] = [
                sheet.subsurface((col * fw, row * fh, fw, fh)).copy() for col in range(4)
            ]

    def _load_tiles(self) -> None:
        for key in ("forest", "castle", "caverns", "fortress"):
            sheet = self._load_img(IMAGES_DIR / f"tiles_{key}.png")
            top = sheet.subsurface((0, 0, TILE_SIZE, TILE_SIZE)).copy()
            fill = sheet.subsurface((TILE_SIZE, 0, TILE_SIZE, TILE_SIZE)).copy()
            self.tiles[key] = (top, fill)

    def _load_backgrounds(self) -> None:
        for key in ("forest", "castle", "caverns", "fortress"):
            far = self._load_img(BACKGROUNDS_DIR / f"bg_{key}_far.png")
            mid = self._load_img(BACKGROUNDS_DIR / f"bg_{key}_mid.png")
            self.backgrounds[key] = (far, mid)

    def _load_sounds(self) -> None:
        if not self.audio_enabled:
            return
        for wav in SOUNDS_DIR.glob("*.wav"):
            if wav.stem.startswith("bgm_"):
                continue
            try:
                self.sounds[wav.stem] = pygame.mixer.Sound(str(wav))
            except pygame.error:
                pass

    def play_sfx(self, name: str, volume: float = 0.7) -> None:
        if not self.audio_enabled or volume <= 0.0:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            snd.set_volume(max(0.0, min(1.0, volume)))
            snd.play()

    def play_bgm(self, key: str, volume: float = 0.45) -> None:
        if not self.audio_enabled:
            return
        bgm_name = f"bgm_{key}.wav"
        if self.current_bgm == bgm_name:
            pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
            return
        path = SOUNDS_DIR / bgm_name
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
            pygame.mixer.music.play(-1)
            self.current_bgm = bgm_name
        except pygame.error:
            pass
