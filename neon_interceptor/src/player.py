import math

import pygame

from src.settings import (
    HIT_HULL,
    HIT_IGNORED,
    HIT_SHIELD,
    LASER_COOLDOWN,
    PLAYER_BLINK_PERIOD,
    PLAYER_BOTTOM_MARGIN,
    PLAYER_COLOR,
    PLAYER_HEIGHT,
    PLAYER_HITBOX_FACTOR,
    PLAYER_INVULN_FRAMES,
    PLAYER_MAX_LIVES,
    PLAYER_MAX_ROCKETS,
    PLAYER_MAX_SHIELD,
    PLAYER_MIN_Y,
    PLAYER_OUTLINE_COLOR,
    PLAYER_OUTLINE_WIDTH,
    PLAYER_SPEED,
    PLAYER_START_LIVES,
    PLAYER_TAIL_NOTCH,
    PLAYER_WIDTH,
    PLAYER_Y_OFFSET,
    ROCKET_COOLDOWN,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHIELD_ALPHA_BASE,
    SHIELD_ALPHA_PER_POINT,
    SHIELD_COLOR,
    SHIELD_HIT_INVULN_FRAMES,
    SHIELD_RADIUS,
    SHIELD_RING_WIDTH,
    ULTRA_AURA_RADIUS,
    ULTRA_AURA_WIDTH,
    ULTRA_CHARGE_PER_DODGE,
    ULTRA_COLOR,
    ULTRA_MAX_CHARGE,
    ULTRA_PULSE_AMPLITUDE,
    ULTRA_PULSE_SPEED,
)


class Player(pygame.sprite.Sprite):
    def __init__(self, sprite_image: pygame.Surface | None = None):
        super().__init__()
        self.image = sprite_image if sprite_image is not None else self._build_default_image()
        self.rect = self.image.get_rect()
        self.pos = pygame.Vector2()
        self.speed = PLAYER_SPEED
        self.lives = PLAYER_START_LIVES
        self.free_movement = False
        self.combat_mode = False
        self.ultra_charge = 0
        self.shield = 0
        self.rockets = 0
        self.invuln_timer = 0
        self.blink_timer = 0
        self.laser_cooldown = 0
        self.rocket_cooldown = 0
        self._shield_surface = pygame.Surface(
            (SHIELD_RADIUS * 2, SHIELD_RADIUS * 2), pygame.SRCALPHA
        )
        self.reset_position()

    @staticmethod
    def _build_default_image() -> pygame.Surface:
        surface = pygame.Surface((PLAYER_WIDTH, PLAYER_HEIGHT), pygame.SRCALPHA)
        points = [
            (PLAYER_WIDTH // 2, 0),
            (0, PLAYER_HEIGHT),
            (PLAYER_WIDTH // 2, PLAYER_HEIGHT - PLAYER_TAIL_NOTCH),
            (PLAYER_WIDTH, PLAYER_HEIGHT),
        ]
        pygame.draw.polygon(surface, PLAYER_COLOR, points)
        pygame.draw.polygon(surface, PLAYER_OUTLINE_COLOR, points, PLAYER_OUTLINE_WIDTH)
        return surface

    def reset_position(self) -> None:
        self.rect.centerx = SCREEN_WIDTH // 2
        self.rect.y = SCREEN_HEIGHT - PLAYER_Y_OFFSET
        self.pos.update(self.rect.topleft)

    def prepare_for_level(self, free_movement: bool, combat_mode: bool) -> None:
        self.free_movement = free_movement
        self.combat_mode = combat_mode
        self.shield = PLAYER_MAX_SHIELD if combat_mode else 0
        self.rockets = PLAYER_MAX_ROCKETS if combat_mode else 0
        self.ultra_charge = 0
        self.invuln_timer = 0
        self.blink_timer = 0
        self.laser_cooldown = 0
        self.rocket_cooldown = 0
        self.reset_position()

    def update(self, keys: pygame.key.ScancodeWrapper) -> None:
        direction = pygame.Vector2()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction.x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction.x += 1
        if self.free_movement:
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                direction.y -= 1
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                direction.y += 1

        if direction.length_squared() > 0:
            direction.scale_to_length(self.speed)
            self.pos += direction
            max_x = float(SCREEN_WIDTH - self.rect.width)
            max_y = float(SCREEN_HEIGHT - self.rect.height - PLAYER_BOTTOM_MARGIN)
            self.pos.x = max(0.0, min(max_x, self.pos.x))
            self.pos.y = max(float(PLAYER_MIN_Y), min(max_y, self.pos.y))
            self.rect.topleft = (round(self.pos.x), round(self.pos.y))

        for timer_name in ("invuln_timer", "blink_timer", "laser_cooldown", "rocket_cooldown"):
            value = getattr(self, timer_name)
            if value > 0:
                setattr(self, timer_name, value - 1)

    @property
    def hit_radius(self) -> float:
        return min(self.rect.width, self.rect.height) * PLAYER_HITBOX_FACTOR

    def try_fire_laser(self) -> bool:
        if not self.combat_mode or self.laser_cooldown > 0:
            return False
        self.laser_cooldown = LASER_COOLDOWN
        return True

    def try_fire_rocket(self) -> bool:
        if not self.combat_mode or self.rockets <= 0 or self.rocket_cooldown > 0:
            return False
        self.rockets -= 1
        self.rocket_cooldown = ROCKET_COOLDOWN
        return True

    def add_ultra_charge(self, amount: int) -> None:
        self.ultra_charge = min(ULTRA_MAX_CHARGE, self.ultra_charge + amount)

    def add_dodge_reward(self) -> None:
        if not self.combat_mode:
            self.add_ultra_charge(ULTRA_CHARGE_PER_DODGE)

    def add_life(self) -> None:
        self.lives = min(PLAYER_MAX_LIVES, self.lives + 1)

    def add_shield(self, amount: int) -> None:
        self.shield = min(PLAYER_MAX_SHIELD, self.shield + amount)

    def add_rockets(self, amount: int) -> None:
        self.rockets = min(PLAYER_MAX_ROCKETS, self.rockets + amount)

    def can_use_ultra(self) -> bool:
        return not self.combat_mode and self.ultra_charge >= ULTRA_MAX_CHARGE

    def consume_ultra(self) -> None:
        self.ultra_charge = 0

    def take_damage(self) -> str:
        if self.invuln_timer > 0:
            return HIT_IGNORED
        if self.shield > 0:
            self.shield -= 1
            self.invuln_timer = SHIELD_HIT_INVULN_FRAMES
            return HIT_SHIELD
        self.lives = max(0, self.lives - 1)
        self.invuln_timer = PLAYER_INVULN_FRAMES
        self.blink_timer = PLAYER_INVULN_FRAMES
        return HIT_HULL

    def draw_with_effects(self, surface: pygame.Surface) -> None:
        if self.blink_timer > 0 and (self.blink_timer // PLAYER_BLINK_PERIOD) % 2 == 0:
            return

        surface.blit(self.image, self.rect)
        if self.shield > 0:
            self._draw_shield(surface)
        if self.can_use_ultra():
            phase = pygame.time.get_ticks() * ULTRA_PULSE_SPEED
            pulse = int(math.sin(phase) * ULTRA_PULSE_AMPLITUDE)
            pygame.draw.circle(
                surface, ULTRA_COLOR, self.rect.center, ULTRA_AURA_RADIUS + pulse, ULTRA_AURA_WIDTH
            )

    def _draw_shield(self, surface: pygame.Surface) -> None:
        alpha = SHIELD_ALPHA_BASE + self.shield * SHIELD_ALPHA_PER_POINT
        center = (SHIELD_RADIUS, SHIELD_RADIUS)
        self._shield_surface.fill((0, 0, 0, 0))
        pygame.draw.circle(self._shield_surface, (*SHIELD_COLOR, alpha // 2), center, SHIELD_RADIUS)
        pygame.draw.circle(
            self._shield_surface, (*SHIELD_COLOR, alpha), center, SHIELD_RADIUS, SHIELD_RING_WIDTH
        )
        surface.blit(self._shield_surface, self._shield_surface.get_rect(center=self.rect.center))
