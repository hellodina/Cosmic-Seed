import asyncio
import json
import random
import sys
from pathlib import Path
from typing import Dict, Optional

import pygame

from assets import AssetManager
from sprites import Player, Enemy, PipePair


WEB = sys.platform == "emscripten"
DATA_DIR = Path("data")
HIGHSCORE_FILE = DATA_DIR / "highscore.json"
HIGHSCORE_KEY = "cosmic-seed-highscore"


def load_highscore() -> int:
    if WEB:
        # In the browser the file system resets every visit; use localStorage
        try:
            import platform
            return int(platform.window.localStorage.getItem(HIGHSCORE_KEY) or 0)
        except Exception:
            return 0
    if HIGHSCORE_FILE.exists():
        try:
            with open(HIGHSCORE_FILE, "r", encoding="utf-8") as f:
                return int(json.load(f).get("highscore", 0))
        except Exception:
            return 0
    return 0


def save_highscore(score: int) -> None:
    if WEB:
        try:
            import platform
            platform.window.localStorage.setItem(HIGHSCORE_KEY, str(int(score)))
        except Exception:
            pass
        return
    try:
        DATA_DIR.mkdir(exist_ok=True)
        with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            json.dump({"highscore": int(score)}, f)
    except Exception:
        pass


class Game:
    def __init__(self, project_root: Path):
        self.project_root = project_root

        with open(project_root / "config" / "levels.json", "r", encoding="utf-8") as f:
            self.levels_config: Dict = json.load(f)

        window_cfg = self.levels_config.get("window", {"width": 432, "height": 768, "fps": 60})
        self.screen_w = int(window_cfg.get("width", 432))
        self.screen_h = int(window_cfg.get("height", 768))
        self.fps = int(window_cfg.get("fps", 60))

        pygame.init()
        pygame.mixer.init()
        pygame.display.set_caption("Cosmic Seed")
        self.screen = pygame.display.set_mode((self.screen_w, self.screen_h))
        self.clock = pygame.time.Clock()

        self.level_index = 1
        self.num_levels = int(self.levels_config.get("numLevels", 1))
        self.highscore = load_highscore()

        self.font = pygame.font.SysFont("arial", 28)
        self.big_font = pygame.font.SysFont("arial", 48, bold=True)
        self._start_btn = pygame.Rect(0, 0, 0, 0)  # set for real by _draw_menu

        self.reset_level()

    def _merged_level_config(self, level_index: int) -> Dict:
        base = dict(self.levels_config.get("default", {}))
        override = self.levels_config.get("levels", {}).get(str(level_index), {})
        base.update(override)
        return base

    def _pause_input(self, ms: int = 600) -> None:
        # Ignore clicks for a moment after a screen changes, so the click that
        # started the page (or the last flap) doesn't skip the screen
        self.input_ready_at = pygame.time.get_ticks() + ms

    def _flap(self):
        self.player.flap()
        if "flap" in self.assets.sounds:
            self.assets.sounds["flap"].play()

    def reset_level(self):
        self.state = "menu"
        self._pause_input()
        self.score = 0
        self.elapsed_since_pipe = 0
        self.elapsed_since_enemy = 0

        level_cfg = self._merged_level_config(self.level_index)
        self.level_cfg = level_cfg
        self.assets = AssetManager(self.project_root, self.level_index, level_cfg, (self.screen_w, self.screen_h))
        self.assets.load_images()
        self.assets.load_sounds()
        self.assets.play_bg_music()

        start_x = self.screen_w // 3
        start_y = self.screen_h // 2
        self.player = Player(
            self.assets.images["player"],
            (start_x, start_y),
            level_cfg.get("flapStrength", -7.5),
            level_cfg.get("gravity", 0.35),
        )

        self.pipes: list[PipePair] = []
        self.enemies: pygame.sprite.Group = pygame.sprite.Group()

    def _spawn_pipe(self):
        gap = int(self.level_cfg.get("pipeGap", 180))
        min_y = int(self.level_cfg.get("pipeMinY", 140))
        max_y = int(self.level_cfg.get("pipeMaxY", self.screen_h - 200))
        gap_y = random.randint(min_y, max_y)
        x = self.screen_w + 40
        speed = float(self.level_cfg.get("scrollSpeed", 2.0))
        pipe = PipePair(x, gap_y, gap, 60, self.screen_h, speed)
        self.pipes.append(pipe)

    def _spawn_enemy(self):
        speed = float(self.level_cfg.get("enemySpeed", 2.0))
        amp = float(self.level_cfg.get("enemyAmplitude", 30))
        freq = float(self.level_cfg.get("enemyFrequency", 1.2))
        y = random.randint(80, self.screen_h - 80)
        x = self.screen_w + 60
        enemy = Enemy(self.assets.images["enemy"], (x, y), speed, amp, freq)
        self.enemies.add(enemy)

    def _draw_menu(self):
        self.screen.blit(self.assets.images["background"], (0, 0))
        # Dark overlay for contrast
        overlay = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 120))
        self.screen.blit(overlay, (0, 0))
        title = self.big_font.render("Cosmic Seed", True, (255, 255, 255))
        prompt = self.font.render("Click, tap or press space to flap", True, (240, 240, 240))
        start_btn = pygame.Rect(0, 0, 200, 60)
        start_btn.center = (self.screen_w // 2, self.screen_h // 2 + 60)
        self._start_btn = start_btn
        # Button with backdrop
        btn_bg = pygame.Surface(start_btn.size, pygame.SRCALPHA)
        btn_bg.fill((0, 0, 0, 160))
        self.screen.blit(btn_bg, start_btn.topleft)
        pygame.draw.rect(self.screen, (255, 255, 255), start_btn, width=2, border_radius=12)
        # Text with subtle shadow
        for dx, dy, color in ((2, 2, (0,0,0)), (0, 0, (255,255,255))):
            self.screen.blit(self.big_font.render("Cosmic Seed", True, color),
                             title.get_rect(center=(self.screen_w // 2 + dx, self.screen_h // 2 - 40 + dy)))
        for dx, dy, color in ((1,1,(0,0,0)), (0,0,(240,240,240))):
            self.screen.blit(self.font.render("Click, tap or press space to flap", True, color),
                             prompt.get_rect(center=(self.screen_w // 2 + dx, self.screen_h // 2 + 10 + dy)))
        btn_text = self.font.render("Start", True, (255, 255, 255))
        self.screen.blit(btn_text, btn_text.get_rect(center=start_btn.center))
        return start_btn

    def _draw_hud(self):
        # Top bar backdrop for readability
        bar_h = 64
        bar = pygame.Surface((self.screen_w, bar_h), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 90))
        self.screen.blit(bar, (0, 0))

        score_s = self.font.render(f"Score: {self.score}", True, (255, 255, 255))
        level_s = self.font.render(f"Level: {self.level_index}", True, (255, 255, 255))
        hs_s = self.font.render(f"High: {self.highscore}", True, (255, 255, 255))

        # Text shadows
        for dx, dy in ((1,1), (0,0)):
            self.screen.blit(self.font.render(f"Score: {self.score}", True, (0,0,0) if (dx,dy)==(1,1) else (255,255,255)), (16+dx, 12+dy))
            self.screen.blit(self.font.render(f"Level: {self.level_index}", True, (0,0,0) if (dx,dy)==(1,1) else (255,255,255)), (16+dx, 44+dy))
            self.screen.blit(self.font.render(f"High: {self.highscore}", True, (0,0,0) if (dx,dy)==(1,1) else (255,255,255)), (self.screen_w - hs_s.get_width() - 16 + dx, 12 + dy))

    def _draw_gameover(self):
        # Dim background for readability
        overlay = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.screen.blit(overlay, (0, 0))

        # Panel backdrop
        panel_w = int(self.screen_w * 0.7)
        panel_h = 180
        panel = pygame.Rect(0, 0, panel_w, panel_h)
        panel.center = (self.screen_w // 2, self.screen_h // 2)
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((0, 0, 0, 170))
        self.screen.blit(panel_surf, panel.topleft)
        pygame.draw.rect(self.screen, (255, 255, 255), panel, width=2, border_radius=12)

        # Text with subtle shadow
        title_text = "Game Over"
        prompt_text = "Click to Restart"
        for dx, dy, color in ((2, 2, (0, 0, 0)), (0, 0, (255, 80, 80))):
            over = self.big_font.render(title_text, True, color)
            self.screen.blit(over, over.get_rect(center=(self.screen_w // 2 + dx, self.screen_h // 2 - 30 + dy)))
        for dx, dy, color in ((1, 1, (0, 0, 0)), (0, 0, (255, 255, 255))):
            retry = self.font.render(prompt_text, True, color)
            self.screen.blit(retry, retry.get_rect(center=(self.screen_w // 2 + dx, self.screen_h // 2 + 26 + dy)))

    def _advance_level_if_needed(self):
        target = int(self.level_cfg.get("scoreToAdvance", 10))
        if self.score >= target:
            self.level_index += 1
            if self.level_index > self.num_levels:
                self.level_index = 1
            self.reset_level()
            self.state = "menu"

    async def run(self):
        running = True
        while running:
            # Hand control back to the browser once per frame (no-op on desktop)
            await asyncio.sleep(0)
            dt_ms = self.clock.tick(self.fps)
            ready = pygame.time.get_ticks() >= self.input_ready_at
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE and not WEB:
                        # Quitting in a browser tab just leaves a frozen canvas
                        running = False
                    elif self.state == "playing" and event.key == pygame.K_SPACE:
                        self._flap()
                    elif not ready:
                        pass
                    elif self.state == "menu" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.state = "playing"
                        self._flap()
                    elif self.state == "gameover" and event.key != pygame.K_ESCAPE:
                        # Any key except ESC restarts from game over
                        self.reset_level()
                        self.state = "playing"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Touches arrive as left clicks too
                    if self.state == "playing":
                        self._flap()
                    elif not ready:
                        pass
                    elif self.state == "menu":
                        if self._start_btn.collidepoint(event.pos):
                            self.state = "playing"
                            self._flap()
                    elif self.state == "gameover":
                        self.reset_level()
                        self.state = "playing"

            if self.state == "menu":
                self.screen.blit(self.assets.images["background"], (0, 0))
                self._draw_menu()
                pygame.display.flip()
                continue

            if self.state == "playing":
                self.screen.blit(self.assets.images["background"], (0, 0))

                # Update timers and maybe spawn (only after first flap for fairness)
                if self.player.started:
                    self.elapsed_since_pipe += dt_ms
                    self.elapsed_since_enemy += dt_ms
                    if self.elapsed_since_pipe >= int(self.level_cfg.get("pipeSpawnInterval", 1700)):
                        self.elapsed_since_pipe = 0
                        self._spawn_pipe()
                    if self.elapsed_since_enemy >= int(self.level_cfg.get("enemySpawnInterval", 2400)):
                        self.elapsed_since_enemy = 0
                        self._spawn_enemy()

                # Update entities
                self.player.update()
                for pipe in list(self.pipes):
                    pipe.update()
                    pipe.draw(self.screen)
                    if not pipe.passed and pipe.top_rect.right < self.player.rect.left:
                        self.score += 1
                        pipe.passed = True
                self.enemies.update(dt_ms)
                self.enemies.draw(self.screen)

                # Draw player on top
                self.screen.blit(self.player.image, self.player.rect)

                # Collisions
                for pipe in list(self.pipes):
                    if pipe.collide(self.player.rect):
                        self._on_game_over()
                        break
                    if pipe.offscreen():
                        self.pipes.remove(pipe)

                if pygame.sprite.spritecollideany(self.player, self.enemies):
                    self._on_game_over()

                # Bounds
                if self.player.rect.top < -40 or self.player.rect.bottom > self.screen_h + 40:
                    self._on_game_over()

                self._draw_hud()
                pygame.display.flip()

                # Check level advance
                self._advance_level_if_needed()
                continue

            if self.state == "gameover":
                self.screen.blit(self.assets.images["background"], (0, 0))
                self._draw_hud()
                self._draw_gameover()
                pygame.display.flip()
                continue

        self.assets.stop_bg_music()
        pygame.quit()

    def _on_game_over(self):
        if "gameover" in self.assets.sounds:
            self.assets.sounds["gameover"].play()
        self.state = "gameover"
        self._pause_input()
        if self.score > self.highscore:
            self.highscore = self.score
            save_highscore(self.highscore)

