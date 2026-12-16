import math
import random

import pygame

from src.projectiles import AreaAttack, BeamZone, BombZone, EnemyBullet
from src.settings import (
    ASTEROID_BASE_MAX_SPEED,
    ASTEROID_BASE_MIN_SPEED,
    ASTEROID_COLOR,
    ASTEROID_CRATER_COLOR,
    ASTEROID_CRATER_DIVISOR,
    ASTEROID_CRATER_MIN_RADIUS,
    ASTEROID_CRATER_OFFSET,
    ASTEROID_HP,
    ASTEROID_MAX_RADIUS,
    ASTEROID_MIN_RADIUS,
    ASTEROID_OUTLINE_COLOR,
    ASTEROID_OUTLINE_WIDTH,
    ASTEROID_REMOVE_Y,
    ASTEROID_SPAWN_Y,
    BOMB_RADIUS,
    BONUS_BOLT_OFFSET,
    BONUS_CROSS_WIDTH,
    BONUS_OUTLINE_COLOR,
    BONUS_OUTLINE_WIDTH,
    BONUS_PULSE_AMPLITUDE,
    BONUS_PULSE_SPEED,
    BONUS_SIZE,
    BONUS_SPEED,
    BONUS_TYPE_ENERGY,
    BONUS_TYPE_LIFE,
    BOSS_AIMED_ANGLE,
    BOSS_AIMED_COUNT,
    BOSS_ARMOR_COLOR,
    BOSS_ATTACK_COOLDOWN,
    BOSS_BOMB_COUNT,
    BOSS_BULLET_RADIUS,
    BOSS_BULLET_SPEED,
    BOSS_COLOR,
    BOSS_CORE_COLOR,
    BOSS_ENTER_SPEED,
    BOSS_FIRST_ATTACK_DELAY,
    BOSS_HEIGHT,
    BOSS_HP,
    BOSS_MOVE_SPEED,
    BOSS_PATTERN_AIMED,
    BOSS_PATTERN_BOMBS,
    BOSS_PATTERN_SPREAD,
    BOSS_PATTERNS,
    BOSS_RAGE_AIMED_COUNT,
    BOSS_RAGE_ATTACK_COOLDOWN,
    BOSS_RAGE_BEAM_COUNT,
    BOSS_RAGE_BOMB_COUNT,
    BOSS_RAGE_MOVE_SPEED,
    BOSS_RAGE_SPREAD_COUNT,
    BOSS_RAGE_THRESHOLD,
    BOSS_SPREAD_ANGLE,
    BOSS_SPREAD_COUNT,
    BOSS_TARGET_TOP,
    BOSS_WIDTH,
    ENEMY_BULLET_RADIUS,
    ENEMY_BULLET_SPEED,
    ENEMY_COLOR,
    ENEMY_ENTER_SPEED,
    ENEMY_FIRE_MAX_FRAMES,
    ENEMY_FIRE_MIN_FRAMES,
    ENEMY_OUTLINE_COLOR,
    ENEMY_SHIP_HEIGHT,
    ENEMY_SHIP_HP,
    ENEMY_SHIP_WIDTH,
    ENEMY_STRAFE_MAX_SPEED,
    ENEMY_STRAFE_MIN_SPEED,
    ENEMY_TARGET_MAX_Y,
    ENEMY_TARGET_MIN_Y,
    ENERGY_BONUS_COLOR,
    HIT_FLASH_ADD,
    HIT_FLASH_FRAMES,
    LIFE_BONUS_COLOR,
    PLAYER_MIN_Y,
    ROCKET_BONUS_COLOR,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)

DOWN = pygame.Vector2(0, 1)


class FallingObject(pygame.sprite.Sprite):
    def __init__(self, image: pygame.Surface, speed: float, center: tuple[int, int] | None = None):
        super().__init__()
        self.image = image
        half_width = self.image.get_width() // 2
        if center is None:
            center = (random.randint(half_width, SCREEN_WIDTH - half_width), ASTEROID_SPAWN_Y)
        self.rect = self.image.get_rect(center=center)
        self.pos_y = float(self.rect.y)
        self.speed = speed
        self.radius = half_width

    def update(self) -> None:
        self.pos_y += self.speed
        self.rect.y = round(self.pos_y)
        if self.rect.top > SCREEN_HEIGHT + ASTEROID_REMOVE_Y:
            self.kill()


class Asteroid(FallingObject):
    def __init__(self, speed_bonus: float = 0.0, sprite_image: pygame.Surface | None = None):
        radius = random.randint(ASTEROID_MIN_RADIUS, ASTEROID_MAX_RADIUS)
        diameter = radius * 2
        if sprite_image is not None:
            image = pygame.transform.smoothscale(sprite_image, (diameter, diameter))
        else:
            image = self._build_default_image(radius)
        speed = random.uniform(
            ASTEROID_BASE_MIN_SPEED + speed_bonus, ASTEROID_BASE_MAX_SPEED + speed_bonus
        )
        super().__init__(image, speed)
        self.hp = ASTEROID_HP

    @staticmethod
    def _build_default_image(radius: int) -> pygame.Surface:
        diameter = radius * 2
        surface = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        center = (radius, radius)
        crater_dx, crater_dy = ASTEROID_CRATER_OFFSET
        crater_radius = max(ASTEROID_CRATER_MIN_RADIUS, radius // ASTEROID_CRATER_DIVISOR)
        pygame.draw.circle(surface, ASTEROID_COLOR, center, radius)
        pygame.draw.circle(surface, ASTEROID_OUTLINE_COLOR, center, radius, ASTEROID_OUTLINE_WIDTH)
        pygame.draw.circle(
            surface, ASTEROID_CRATER_COLOR, (radius - crater_dx, radius - crater_dy), crater_radius
        )
        return surface

    def take_hit(self, damage: int) -> bool:
        self.hp -= damage
        if self.hp <= 0:
            self.kill()
            return True
        return False


class Bonus(FallingObject):
    def __init__(
        self,
        bonus_type: str,
        sprite_image: pygame.Surface | None = None,
        center: tuple[int, int] | None = None,
    ):
        self.bonus_type = bonus_type
        if sprite_image is not None:
            image = pygame.transform.smoothscale(sprite_image, (BONUS_SIZE, BONUS_SIZE))
        else:
            image = self._build_default_image(bonus_type)
        super().__init__(image, BONUS_SPEED, center)
        self.base_image = image

    @staticmethod
    def _build_default_image(bonus_type: str) -> pygame.Surface:
        surface = pygame.Surface((BONUS_SIZE, BONUS_SIZE), pygame.SRCALPHA)
        half = BONUS_SIZE // 2
        quarter = BONUS_SIZE // 4
        edge = BONUS_SIZE - quarter
        step = BONUS_BOLT_OFFSET
        outline = BONUS_OUTLINE_COLOR
        if bonus_type == BONUS_TYPE_LIFE:
            points = [(half, 0), (BONUS_SIZE, half), (half, BONUS_SIZE), (0, half)]
            pygame.draw.polygon(surface, LIFE_BONUS_COLOR, points)
            pygame.draw.polygon(surface, outline, points, BONUS_OUTLINE_WIDTH)
            pygame.draw.line(surface, outline, (half, quarter), (half, edge), BONUS_CROSS_WIDTH)
            pygame.draw.line(surface, outline, (quarter, half), (edge, half), BONUS_CROSS_WIDTH)
        elif bonus_type == BONUS_TYPE_ENERGY:
            pygame.draw.circle(surface, ENERGY_BONUS_COLOR, (half, half), half)
            pygame.draw.circle(surface, outline, (half, half), half, BONUS_OUTLINE_WIDTH)
            bolt = [
                (half + step, quarter - step),
                (quarter + step, half + step),
                (half, half + step),
                (half - step, edge + step),
                (edge - step, half - step),
                (half, half - step),
            ]
            pygame.draw.polygon(surface, outline, bolt)
        else:
            pygame.draw.rect(surface, ROCKET_BONUS_COLOR, surface.get_rect(), border_radius=quarter)
            pygame.draw.rect(
                surface, outline, surface.get_rect(), BONUS_OUTLINE_WIDTH, border_radius=quarter
            )
            pygame.draw.polygon(surface, outline, [(half, quarter), (quarter, edge), (edge, edge)])
        return surface

    def update(self) -> None:
        super().update()
        phase = pygame.time.get_ticks() * BONUS_PULSE_SPEED
        size = BONUS_SIZE + int(math.sin(phase) * BONUS_PULSE_AMPLITUDE)
        center = self.rect.center
        self.image = pygame.transform.smoothscale(self.base_image, (size, size))
        self.rect = self.image.get_rect(center=center)


class ArmoredEnemy(pygame.sprite.Sprite):
    def __init__(self, image: pygame.Surface, hp: int):
        super().__init__()
        self.base_image = image
        self.flash_image = image.copy()
        self.flash_image.fill(HIT_FLASH_ADD, special_flags=pygame.BLEND_RGB_ADD)
        self.image = image
        self.rect = image.get_rect()
        self.mask = pygame.mask.from_surface(image)
        self.pos = pygame.Vector2()
        self.max_hp = hp
        self.hp = hp
        self.flash_timer = 0

    def take_hit(self, damage: int) -> bool:
        if self.hp <= 0:
            return False
        self.hp -= damage
        self.flash_timer = HIT_FLASH_FRAMES
        if self.hp <= 0:
            self.kill()
            return True
        return False

    def _update_flash(self) -> None:
        if self.flash_timer > 0:
            self.flash_timer -= 1
        self.image = self.flash_image if self.flash_timer > 0 else self.base_image

    def _sync_rect(self) -> None:
        self.rect.center = (round(self.pos.x), round(self.pos.y))


class EnemyShip(ArmoredEnemy):
    def __init__(self, sprite_image: pygame.Surface | None = None, fire_scale: float = 1.0):
        self.fire_scale = fire_scale
        if sprite_image is not None:
            image = pygame.transform.smoothscale(
                sprite_image, (ENEMY_SHIP_WIDTH, ENEMY_SHIP_HEIGHT)
            )
        else:
            image = self._build_default_image()
        super().__init__(image, ENEMY_SHIP_HP)
        half_width = ENEMY_SHIP_WIDTH // 2
        self.pos.update(random.randint(half_width, SCREEN_WIDTH - half_width), -ENEMY_SHIP_HEIGHT)
        self.target_y = random.randint(ENEMY_TARGET_MIN_Y, ENEMY_TARGET_MAX_Y)
        self.strafe_speed = random.choice((-1, 1)) * random.uniform(
            ENEMY_STRAFE_MIN_SPEED, ENEMY_STRAFE_MAX_SPEED
        )
        self.fire_timer = self._next_fire_delay()
        self._sync_rect()

    def _next_fire_delay(self) -> int:
        return round(random.randint(ENEMY_FIRE_MIN_FRAMES, ENEMY_FIRE_MAX_FRAMES) * self.fire_scale)

    @staticmethod
    def _build_default_image() -> pygame.Surface:
        surface = pygame.Surface((ENEMY_SHIP_WIDTH, ENEMY_SHIP_HEIGHT), pygame.SRCALPHA)
        points = [
            (0, 0),
            (ENEMY_SHIP_WIDTH // 2, ENEMY_SHIP_HEIGHT // 4),
            (ENEMY_SHIP_WIDTH, 0),
            (ENEMY_SHIP_WIDTH // 2, ENEMY_SHIP_HEIGHT),
        ]
        pygame.draw.polygon(surface, ENEMY_COLOR, points)
        pygame.draw.polygon(surface, ENEMY_OUTLINE_COLOR, points, BONUS_OUTLINE_WIDTH)
        return surface

    def update(self) -> None:
        if self.pos.y < self.target_y:
            self.pos.y += ENEMY_ENTER_SPEED
        else:
            self.pos.x += self.strafe_speed
            half_width = self.rect.width / 2
            if self.pos.x < half_width or self.pos.x > SCREEN_WIDTH - half_width:
                self.strafe_speed = -self.strafe_speed
                self.pos.x = max(half_width, min(SCREEN_WIDTH - half_width, self.pos.x))
        if self.rect.top > 0:
            self.fire_timer -= 1
        self._update_flash()
        self._sync_rect()

    def try_fire(self, target: tuple[float, float]) -> EnemyBullet | None:
        if self.fire_timer > 0:
            return None
        self.fire_timer = self._next_fire_delay()
        direction = pygame.Vector2(target) - pygame.Vector2(self.rect.midbottom)
        if direction.length_squared() == 0:
            direction = DOWN
        velocity = direction.normalize() * ENEMY_BULLET_SPEED
        return EnemyBullet(self.rect.midbottom, velocity, ENEMY_BULLET_RADIUS)


class Boss(ArmoredEnemy):
    def __init__(self, sprite_image: pygame.Surface | None = None):
        if sprite_image is not None:
            image = pygame.transform.smoothscale(sprite_image, (BOSS_WIDTH, BOSS_HEIGHT))
        else:
            image = self._build_default_image()
        super().__init__(image, BOSS_HP)
        self.pos.update(SCREEN_WIDTH / 2, -BOSS_HEIGHT / 2)
        self.entering = True
        self.move_phase = 0.0
        self.attack_timer = BOSS_FIRST_ATTACK_DELAY
        self.last_pattern = ""
        self._sync_rect()

    @staticmethod
    def _build_default_image() -> pygame.Surface:
        surface = pygame.Surface((BOSS_WIDTH, BOSS_HEIGHT), pygame.SRCALPHA)
        w, h = BOSS_WIDTH, BOSS_HEIGHT
        hull = [(0, h // 3), (w // 4, 0), (3 * w // 4, 0), (w, h // 3), (w // 2, h)]
        pygame.draw.polygon(surface, BOSS_COLOR, hull)
        pygame.draw.polygon(surface, BOSS_ARMOR_COLOR, hull, BONUS_CROSS_WIDTH)
        pygame.draw.circle(surface, BOSS_CORE_COLOR, (w // 2, h // 3), h // 6)
        return surface

    @property
    def enraged(self) -> bool:
        return self.hp <= self.max_hp * BOSS_RAGE_THRESHOLD

    def update(self) -> None:
        if self.entering:
            self.pos.y += BOSS_ENTER_SPEED
            if self.pos.y - BOSS_HEIGHT / 2 >= BOSS_TARGET_TOP:
                self.entering = False
        else:
            self.move_phase += BOSS_RAGE_MOVE_SPEED if self.enraged else BOSS_MOVE_SPEED
            amplitude = (SCREEN_WIDTH - BOSS_WIDTH) / 2
            self.pos.x = SCREEN_WIDTH / 2 + math.sin(self.move_phase) * amplitude
            self.attack_timer -= 1
        self._update_flash()
        self._sync_rect()

    def try_attack(
        self, target: tuple[float, float]
    ) -> tuple[list[EnemyBullet], list[AreaAttack]] | None:
        if self.entering or self.attack_timer > 0:
            return None
        self.attack_timer = BOSS_RAGE_ATTACK_COOLDOWN if self.enraged else BOSS_ATTACK_COOLDOWN
        pattern = random.choice([p for p in BOSS_PATTERNS if p != self.last_pattern])
        self.last_pattern = pattern

        origin = pygame.Vector2(self.rect.midbottom)
        target_vec = pygame.Vector2(target)
        bullets: list[EnemyBullet] = []
        zones: list[AreaAttack] = []

        if pattern == BOSS_PATTERN_SPREAD:
            count = BOSS_RAGE_SPREAD_COUNT if self.enraged else BOSS_SPREAD_COUNT
            bullets = self._fan(origin, DOWN, count, BOSS_SPREAD_ANGLE)
        elif pattern == BOSS_PATTERN_AIMED:
            count = BOSS_RAGE_AIMED_COUNT if self.enraged else BOSS_AIMED_COUNT
            direction = target_vec - origin
            if direction.length_squared() == 0:
                direction = DOWN
            bullets = self._fan(origin, direction, count, BOSS_AIMED_ANGLE)
        elif pattern == BOSS_PATTERN_BOMBS:
            count = BOSS_RAGE_BOMB_COUNT if self.enraged else BOSS_BOMB_COUNT
            zones.append(BombZone(target))
            for _ in range(count - 1):
                zones.append(BombZone(self._random_arena_point()))
        else:
            zones.append(BeamZone(target_vec.x, self.rect.bottom))
            if self.enraged:
                for _ in range(BOSS_RAGE_BEAM_COUNT - 1):
                    zones.append(BeamZone(random.uniform(0, SCREEN_WIDTH), self.rect.bottom))
        return bullets, zones

    @staticmethod
    def _random_arena_point() -> tuple[float, float]:
        return (
            random.uniform(BOMB_RADIUS, SCREEN_WIDTH - BOMB_RADIUS),
            random.uniform(PLAYER_MIN_Y + BOMB_RADIUS, SCREEN_HEIGHT - BOMB_RADIUS),
        )

    @staticmethod
    def _fan(
        origin: pygame.Vector2, direction: pygame.Vector2, count: int, total_angle: float
    ) -> list[EnemyBullet]:
        base = direction.normalize() * BOSS_BULLET_SPEED
        if count == 1:
            return [EnemyBullet(origin, base, BOSS_BULLET_RADIUS)]
        step = total_angle / (count - 1)
        start = -total_angle / 2
        return [
            EnemyBullet(origin, base.rotate(start + i * step), BOSS_BULLET_RADIUS)
            for i in range(count)
        ]
