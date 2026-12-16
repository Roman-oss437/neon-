import random

import pygame

from src.settings import (
    EXPLOSION_COLOR,
    EXPLOSION_FRAMES,
    EXPLOSION_RING_WIDTH,
    EXPLOSION_START_SCALE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    STAR_COLORS,
    STAR_COUNT,
    STAR_LAYERS,
    STAR_MAX_SPEED,
    STAR_MIN_SPEED,
)

MAX_ALPHA = 255


class Starfield:
    def __init__(self):
        self.stars: list[list[float]] = []
        for _ in range(STAR_COUNT):
            layer = random.randrange(STAR_LAYERS)
            self.stars.append(
                [random.uniform(0, SCREEN_WIDTH), random.uniform(0, SCREEN_HEIGHT), float(layer)]
            )

    def update(self) -> None:
        speed_step = (STAR_MAX_SPEED - STAR_MIN_SPEED) / max(1, STAR_LAYERS - 1)
        for star in self.stars:
            star[1] += STAR_MIN_SPEED + star[2] * speed_step
            if star[1] > SCREEN_HEIGHT:
                star[0] = random.uniform(0, SCREEN_WIDTH)
                star[1] = 0.0

    def draw(self, surface: pygame.Surface) -> None:
        for x, y, layer in self.stars:
            layer_index = int(layer)
            pygame.draw.circle(surface, STAR_COLORS[layer_index], (int(x), int(y)), layer_index + 1)


class Explosion(pygame.sprite.Sprite):
    def __init__(self, center: tuple[float, float], max_radius: int):
        super().__init__()
        self.max_radius = max_radius
        self.image = pygame.Surface((max_radius * 2, max_radius * 2), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(round(center[0]), round(center[1])))
        self.timer = 0
        self._redraw()

    def update(self) -> None:
        self.timer += 1
        if self.timer >= EXPLOSION_FRAMES:
            self.kill()
            return
        self._redraw()

    def _redraw(self) -> None:
        progress = self.timer / EXPLOSION_FRAMES
        scale = EXPLOSION_START_SCALE + (1 - EXPLOSION_START_SCALE) * progress
        radius = max(1, int(self.max_radius * scale))
        alpha = int(MAX_ALPHA * (1 - progress))
        center = (self.max_radius, self.max_radius)
        self.image.fill((0, 0, 0, 0))
        pygame.draw.circle(self.image, (*EXPLOSION_COLOR, alpha // 2), center, radius)
        pygame.draw.circle(
            self.image, (*EXPLOSION_COLOR, alpha), center, radius, EXPLOSION_RING_WIDTH
        )
