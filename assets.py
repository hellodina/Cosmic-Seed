import os
import pygame
from pathlib import Path
from typing import Dict, Optional

from utils import trim_transparent_border, scale_to_height, remove_background_by_colorkey, remove_background_floodfill


class AssetManager:
    def __init__(self, project_root: Path, level_index: int, config: Dict, window_size: tuple[int, int]):
        self.project_root = project_root
        self.level_index = level_index
        self.config = config
        self.window_size = window_size

        self.images: Dict[str, pygame.Surface] = {}
        self.sounds: Dict[str, pygame.mixer.Sound] = {}

    def _level_dir(self, level: Optional[int] = None) -> Path:
        lvl = level if level is not None else self.level_index
        return self.project_root / "assets" / f"level-{lvl}"

    def _image_path(self, name: str, level: Optional[int] = None) -> Path:
        return self._level_dir(level) / "images" / f"{name}.png"

    def _sound_path(self, name: str, level: Optional[int] = None) -> Path:
        return self._level_dir(level) / "sounds" / f"{name}.mp3"

    def _fallback_path(self, builder, name: str) -> Path:
        path = builder(name, self.level_index)
        if path.exists():
            return path
        fallback = builder(name, 1)
        return fallback

    def load_images(self) -> None:
        screen_w, screen_h = self.window_size
        player_h = int(self.config.get("playerHeight", 48))
        enemy_h = int(self.config.get("enemyHeight", 42))

        # Background
        bg_path = self._fallback_path(self._image_path, "background")
        bg = pygame.image.load(str(bg_path)).convert_alpha()
        bg = self._scale_background(bg, (screen_w, screen_h))
        self.images["background"] = bg

        # Player
        player_path = self._fallback_path(self._image_path, "player")
        player = pygame.image.load(str(player_path)).convert_alpha()
        player = remove_background_by_colorkey(player, tolerance=35)
        player = trim_transparent_border(player)
        player = scale_to_height(player, player_h)
        self.images["player"] = player

        # Enemy
        enemy_path = self._fallback_path(self._image_path, "enemy")
        enemy = pygame.image.load(str(enemy_path)).convert_alpha()
        # Use flood-fill first for complex edges, then a colorkey pass for stragglers
        enemy = remove_background_floodfill(enemy, tolerance=45)
        enemy = remove_background_by_colorkey(enemy, tolerance=30)
        enemy = trim_transparent_border(enemy)
        enemy = scale_to_height(enemy, enemy_h)
        self.images["enemy"] = enemy

    def _scale_background(self, bg_surface: pygame.Surface, window_size: tuple[int, int]) -> pygame.Surface:
        mode = self.config.get("bgScaleMode", "cover")
        win_w, win_h = window_size
        bg_w, bg_h = bg_surface.get_size()
        if mode == "stretch":
            return pygame.transform.smoothscale(bg_surface, (win_w, win_h))
        # cover mode
        scale = max(win_w / bg_w, win_h / bg_h)
        size = (int(bg_w * scale), int(bg_h * scale))
        scaled = pygame.transform.smoothscale(bg_surface, size)
        rect = scaled.get_rect()
        rect.center = (win_w // 2, win_h // 2)
        final = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
        final.blit(scaled, rect)
        return final

    def load_sounds(self) -> None:
        sfx_volume = float(self.config.get("sfxVolume", 0.8))
        names = ["flap", "enemy", "gameover"]
        for n in names:
            path = self._fallback_path(self._sound_path, n)
            if path.exists():
                snd = pygame.mixer.Sound(str(path))
                snd.set_volume(sfx_volume)
                self.sounds[n] = snd

    def play_bg_music(self) -> None:
        music_volume = float(self.config.get("musicVolume", 0.6))
        path = self._fallback_path(self._sound_path, "bg")
        if path.exists():
            try:
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.set_volume(music_volume)
                pygame.mixer.music.play(-1)
            except pygame.error:
                pass

    def stop_bg_music(self) -> None:
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass


