"""Persistent JSON save/load system for Shadow Quest."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from shadow_quest.settings import SAVE_FILE, SAVES_DIR

DEFAULT_SAVE: dict[str, Any] = {
    "unlocked_level": 1,
    "completed_levels": [],
    "total_coins": 0,
    "best_coins_per_level": {"1": 0, "2": 0, "3": 0, "4": 0},
    "settings": {
        "sfx_volume": 0.7,
        "music_volume": 0.45,
        "screen_shake": True,
        "show_controls": True,
    },
}


class SaveSystem:
    """Manages reading and writing player progression and settings."""

    def __init__(self, save_path: Path = SAVE_FILE) -> None:
        self.save_path = save_path
        self.data: dict[str, Any] = self._deep_copy_default()
        self.load()

    @staticmethod
    def _deep_copy_default() -> dict[str, Any]:
        return json.loads(json.dumps(DEFAULT_SAVE))

    def load(self) -> dict[str, Any]:
        """Load save file if present; otherwise create default save."""
        try:
            if self.save_path.exists():
                raw = json.loads(self.save_path.read_text(encoding="utf-8"))
                merged = self._deep_copy_default()
                merged["unlocked_level"] = max(1, min(4, int(raw.get("unlocked_level", 1))))
                merged["completed_levels"] = sorted(
                    {int(x) for x in raw.get("completed_levels", []) if 1 <= int(x) <= 4}
                )
                merged["total_coins"] = max(0, int(raw.get("total_coins", 0)))
                best = raw.get("best_coins_per_level", {})
                for lvl in ("1", "2", "3", "4"):
                    merged["best_coins_per_level"][lvl] = max(0, int(best.get(lvl, 0)))
                settings = raw.get("settings", {})
                merged["settings"]["sfx_volume"] = max(0.0, min(1.0, float(settings.get("sfx_volume", 0.7))))
                merged["settings"]["music_volume"] = max(0.0, min(1.0, float(settings.get("music_volume", 0.45))))
                merged["settings"]["screen_shake"] = bool(settings.get("screen_shake", True))
                merged["settings"]["show_controls"] = bool(settings.get("show_controls", True))
                self.data = merged
                return self.data
        except (OSError, ValueError, TypeError):
            self.data = self._deep_copy_default()

        self.save()
        return self.data

    def save(self) -> None:
        """Persist current save state to disk."""
        SAVES_DIR.mkdir(parents=True, exist_ok=True)
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        self.save_path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def is_level_unlocked(self, level_id: int) -> bool:
        return 1 <= level_id <= self.data["unlocked_level"]

    def is_level_completed(self, level_id: int) -> bool:
        return level_id in self.data["completed_levels"]

    def record_level_victory(self, level_id: int, coins_collected: int) -> None:
        """Mark level complete, unlock next level, update coins, and auto-save."""
        if level_id not in self.data["completed_levels"]:
            self.data["completed_levels"].append(level_id)
            self.data["completed_levels"].sort()
        if level_id < 4 and self.data["unlocked_level"] < level_id + 1:
            self.data["unlocked_level"] = level_id + 1

        self.data["total_coins"] += max(0, coins_collected)
        key = str(level_id)
        if coins_collected > self.data["best_coins_per_level"].get(key, 0):
            self.data["best_coins_per_level"][key] = coins_collected
        self.save()

    def reset_progress(self) -> None:
        """Reset level progression while keeping user settings."""
        saved_settings = dict(self.data["settings"])
        self.data = self._deep_copy_default()
        self.data["settings"] = saved_settings
        self.save()
