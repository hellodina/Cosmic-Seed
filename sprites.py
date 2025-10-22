import math
import random
from typing import Tuple

import pygame


class Player(pygame.sprite.Sprite):
    def __init__(self, image: pygame.Surface, start_pos: Tuple[int, int], flap_strength: float, gravity: float):
        super().__init__()
        self.base_image = image
        self.image = image
        self.rect = self.image.get_rect(center=start_pos)
        self.velocity_y = 0.0
        self.gravity = gravity
        self.flap_strength = flap_strength
        self.rotation = 0.0
        self.started = False

    def flap(self):
        self.started = True
        self.velocity_y = self.flap_strength

    def update(self):
        if self.started:
            self.velocity_y += self.gravity
        self.rect.y += int(self.velocity_y)
        self.rotation = max(-25, min(60, (self.velocity_y / 8.0) * 60))
        self.image = pygame.transform.rotate(self.base_image, -self.rotation)
        self.rect = self.image.get_rect(center=self.rect.center)


class Enemy(pygame.sprite.Sprite):
    def __init__(self, image: pygame.Surface, start_pos: Tuple[int, int], speed: float, amplitude: float, frequency: float):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=start_pos)
        self.speed = speed
        self.amplitude = amplitude
        self.frequency = frequency
        self.time = 0.0

    def update(self, dt_ms: int):
        self.time += dt_ms / 1000.0
        self.rect.x -= int(self.speed)
        self.rect.y += int(self.amplitude * math.sin(self.time * self.frequency * 2 * math.pi))


class PipePair(pygame.sprite.Sprite):
    def __init__(self, x: int, gap_y: int, gap_size: int, width: int, height: int, speed: float):
        super().__init__()
        self.width = 70
        self.color = (34, 177, 76)
        self.speed = speed
        self.passed = False

        top_height = max(10, gap_y - gap_size // 2)
        bottom_y = gap_y + gap_size // 2
        bottom_height = max(10, height - bottom_y)

        self.top_rect = pygame.Rect(x, 0, self.width, top_height)
        self.bottom_rect = pygame.Rect(x, bottom_y, self.width, bottom_height)

    def update(self):
        self.top_rect.x -= int(self.speed)
        self.bottom_rect.x -= int(self.speed)

    def draw(self, surface: pygame.Surface):
        pygame.draw.rect(surface, self.color, self.top_rect)
        pygame.draw.rect(surface, self.color, self.bottom_rect)

    def collide(self, rect: pygame.Rect) -> bool:
        return self.top_rect.colliderect(rect) or self.bottom_rect.colliderect(rect)

    def offscreen(self) -> bool:
        return self.top_rect.right < 0 and self.bottom_rect.right < 0

