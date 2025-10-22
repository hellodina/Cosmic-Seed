import pygame
from collections import deque


def trim_transparent_border(surface: pygame.Surface) -> pygame.Surface:
    # Use surface.get_bounding_rect which exists across pygame versions
    bounds = surface.get_bounding_rect(min_alpha=1)
    if bounds.width <= 0 or bounds.height <= 0:
        return surface
    return surface.subsurface(bounds).copy()


def scale_to_height(surface: pygame.Surface, target_height: int) -> pygame.Surface:
    if target_height <= 0:
        return surface
    width, height = surface.get_size()
    scale = target_height / float(height)
    target_size = (max(1, int(width * scale)), max(1, int(target_height)))
    return pygame.transform.smoothscale(surface, target_size)


def blit_centered(target: pygame.Surface, source: pygame.Surface, pos: tuple[int, int]) -> None:
    rect = source.get_rect(center=pos)
    target.blit(source, rect)


def _color_distance(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> int:
    return abs(c1[0] - c2[0]) + abs(c1[1] - c2[1]) + abs(c1[2] - c2[2])


def remove_background_by_colorkey(surface: pygame.Surface, tolerance: int = 25, alpha_threshold: int = 10) -> pygame.Surface:
    s = surface.convert_alpha()
    w, h = s.get_size()
    if w == 0 or h == 0:
        return s
    # Sample corners to guess background color
    corners = [s.get_at((0, 0)), s.get_at((w - 1, 0)), s.get_at((0, h - 1)), s.get_at((w - 1, h - 1))]
    # Choose most common RGB among corners ignoring alpha
    rgb_counts: dict[tuple[int, int, int], int] = {}
    for c in corners:
        rgb = (c.r, c.g, c.b)
        rgb_counts[rgb] = rgb_counts.get(rgb, 0) + 1
    key_rgb = max(rgb_counts.items(), key=lambda kv: kv[1])[0]

    # Process pixels
    for y in range(h):
        for x in range(w):
            r, g, b, a = s.get_at((x, y))
            if a <= alpha_threshold:
                s.set_at((x, y), (r, g, b, 0))
                continue
            if _color_distance((r, g, b), key_rgb) <= tolerance:
                s.set_at((x, y), (r, g, b, 0))

    return s


def _in_bounds(x: int, y: int, w: int, h: int) -> bool:
    return 0 <= x < w and 0 <= y < h


def remove_background_floodfill(surface: pygame.Surface, tolerance: int = 45, alpha_threshold: int = 10) -> pygame.Surface:
    """Remove background by flood-filling from image corners with color tolerance.
    This avoids deleting similarly colored pixels that are not connected to the border.
    """
    s = surface.convert_alpha()
    w, h = s.get_size()
    if w == 0 or h == 0:
        return s

    corner_rgbs = []
    for (cx, cy) in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        c = s.get_at((cx, cy))
        corner_rgbs.append((c.r, c.g, c.b))

    q = deque([(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)])
    visited = [[False] * w for _ in range(h)]

    while q:
        x, y = q.popleft()
        if not _in_bounds(x, y, w, h):
            continue
        if visited[y][x]:
            continue
        visited[y][x] = True

        r, g, b, a = s.get_at((x, y))
        if a <= alpha_threshold:
            s.set_at((x, y), (r, g, b, 0))
            # Continue flood to neighbors through transparent
        else:
            # Compare to closest corner color
            if min(_color_distance((r, g, b), crgb) for crgb in corner_rgbs) <= tolerance:
                s.set_at((x, y), (r, g, b, 0))
            else:
                # Opaque, non-background; do not spread through this pixel
                continue

        # Spread to neighbors
        q.append((x + 1, y))
        q.append((x - 1, y))
        q.append((x, y + 1))
        q.append((x, y - 1))

    return s

