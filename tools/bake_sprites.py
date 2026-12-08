"""Pre-cut the player and enemy sprites so the game doesn't do it at runtime.

The background removal in utils.py walks every pixel of a 1024x1024 image.
That's ~8s natively and far slower in the browser, so we run it once here and
save the results as player.cut.png / enemy.cut.png next to the originals.
assets.py loads the .cut.png when it exists. Re-run after changing art:

    python tools/bake_sprites.py
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402
from utils import trim_transparent_border, remove_background_by_colorkey, remove_background_floodfill  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))

for images in sorted(ROOT.glob("assets/level-*/images")):
    p = images / "player.png"
    if p.exists():
        s = pygame.image.load(str(p)).convert_alpha()
        s = remove_background_by_colorkey(s, tolerance=35)
        pygame.image.save(trim_transparent_border(s), str(images / "player.cut.png"))
        print("baked", images / "player.cut.png")
    e = images / "enemy.png"
    if e.exists():
        s = pygame.image.load(str(e)).convert_alpha()
        s = remove_background_floodfill(s, tolerance=45)
        s = remove_background_by_colorkey(s, tolerance=30)
        pygame.image.save(trim_transparent_border(s), str(images / "enemy.cut.png"))
        print("baked", images / "enemy.cut.png")
