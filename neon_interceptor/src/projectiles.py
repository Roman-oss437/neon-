import pygame

from src.settings import (
    AOE_ACTIVE_ALPHA,
    AOE_ACTIVE_COLOR,
    AOE_OUTLINE_WIDTH,
    AOE_PROGRESS_ALPHA,
    AOE_WARNING_ALPHA,
    AOE_WARNING_COLOR,
    BEAM_ACTIVE_FRAMES,
    BEAM_WARN_FRAMES,
    BEAM_WIDTH,
    BOMB_ACTIVE_FRAMES,
    BOMB_RADIUS,
    BOMB_WARN_FRAMES,
    ENEMY_BULLET_COLOR,
    ENEMY_BULLET_CORE_COLOR,
    LASER_COLOR,
    LASER_CORE_COLOR,
    LASER_DAMAGE,
    LASER_HEIGHT,
    LASER_SPEED,
    LASER_WIDTH,
    OFFSCREEN_MARGIN,
    ROCKET_BODY_COLOR,
    ROCKET_COLOR,
    ROCKET_DAMAGE,
    ROCKET_HEIGHT,
    ROCKET_LIFETIME,
    ROCKET_SPEED,
    ROCKET_TURN_DEGREES,
    ROCKET_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)

PLAY_AREA = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT).inflate(
    OFFSCREEN_MARGIN * 2, OFFSCREEN_MARGIN * 2
)
HALF_TURN = 180.0
FULL_TURN = 360.0
UP = pygame.Vector2(0, -1)


class Projectile(pygame.sprite.Sprite):
    def __init__(
        self,
        image: pygame.Surface,
        center: tuple[float, float],
        velocity: pygame.Vector2,
        damage: int,
    ):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(center=(round(center[0]), round(center[1])))
        self.mask = pygame.mask.from_surface(self.image)
        self.pos = pygame.Vector2(center)
        self.velocity = pygame.Vector2(velocity)
        self.damage = damage

    def update(self) -> None:
        self.pos += self.velocity
        self.rect.center = (round(self.pos.x), round(self.pos.y))
        if not PLAY_AREA.colliderect(self.rect):
            self.kill()


class Laser(Projectile):
    def __init__(self, center: tuple[float, float]):
        super().__init__(self._build_image(), center, pygame.Vector2(0, -LASER_SPEED), LASER_DAMAGE)

    @staticmethod
    def _build_image() -> pygame.Surface:
        surface = pygame.Surface((LASER_WIDTH, LASER_HEIGHT), pygame.SRCALPHA)
        surface.fill(LASER_COLOR)
        core = pygame.Rect(0, 0, LASER_WIDTH // 2, LASER_HEIGHT)
        core.centerx = LASER_WIDTH // 2
        surface.fill(LASER_CORE_COLOR, core)
        return surface


class EnemyBullet(Projectile):
    def __init__(self, center: tuple[float, float], velocity: pygame.Vector2, radius: int):
        super().__init__(self._build_image(radius), center, velocity, 1)
        self.radius = radius

    @staticmethod
    def _build_image(radius: int) -> pygame.Surface:
        surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, ENEMY_BULLET_COLOR, (radius, radius), radius)
        pygame.draw.circle(surface, ENEMY_BULLET_CORE_COLOR, (radius, radius), radius // 2)
        return surface


class Rocket(Projectile):
    def __init__(self, center: tuple[float, float], sprite_image: pygame.Surface | None = None):
        if sprite_image is not None:
            base = pygame.transform.smoothscale(sprite_image, (ROCKET_WIDTH, ROCKET_HEIGHT))
        else:
            base = self._build_default_image()
        super().__init__(base, center, pygame.Vector2(0, -ROCKET_SPEED), ROCKET_DAMAGE)
        self.base_image = base
        self.lifetime = ROCKET_LIFETIME

    @staticmethod
    def _build_default_image() -> pygame.Surface:
        surface = pygame.Surface((ROCKET_WIDTH, ROCKET_HEIGHT), pygame.SRCALPHA)
        half = ROCKET_WIDTH // 2
        body = pygame.Rect(0, half, ROCKET_WIDTH, ROCKET_HEIGHT - ROCKET_WIDTH)
        pygame.draw.rect(surface, ROCKET_BODY_COLOR, body)
        pygame.draw.polygon(surface, ROCKET_COLOR, [(half, 0), (0, half), (ROCKET_WIDTH, half)])
        flame = [(0, body.bottom), (ROCKET_WIDTH, body.bottom), (half, ROCKET_HEIGHT)]
        pygame.draw.polygon(surface, ROCKET_COLOR, flame)
        return surface

    def steer(self, targets: list[pygame.sprite.Sprite]) -> None:
        if not targets:
            return
        target = min(targets, key=lambda sprite: self.pos.distance_squared_to(sprite.rect.center))
        desired = pygame.Vector2(target.rect.center) - self.pos
        if desired.length_squared() == 0:
            return
        diff = (self.velocity.angle_to(desired) + HALF_TURN) % FULL_TURN - HALF_TURN
        turn = max(-ROCKET_TURN_DEGREES, min(ROCKET_TURN_DEGREES, diff))
        self.velocity.rotate_ip(turn)

    def update(self) -> None:
        super().update()
        angle = UP.angle_to(self.velocity)
        self.image = pygame.transform.rotate(self.base_image, -angle)
        self.rect = self.image.get_rect(center=self.rect.center)
        self.mask = pygame.mask.from_surface(self.image)
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.kill()


class AreaAttack(pygame.sprite.Sprite):
    def __init__(self, rect: pygame.Rect, warn_frames: int, active_frames: int):
        super().__init__()
        self.rect = rect
        self.image = pygame.Surface(rect.size, pygame.SRCALPHA)
        self.warn_frames = warn_frames
        self.active_frames = active_frames
        self.timer = 0
        self.has_hit = False
        self._redraw()

    @property
    def is_active(self) -> bool:
        return self.warn_frames <= self.timer < self.warn_frames + self.active_frames

    @property
    def just_activated(self) -> bool:
        return self.timer == self.warn_frames

    @property
    def warn_progress(self) -> float:
        return min(1.0, self.timer / self.warn_frames)

    def update(self) -> None:
        self.timer += 1
        if self.timer >= self.warn_frames + self.active_frames:
            self.kill()
            return
        self._redraw()

    def hits(self, center: tuple[float, float], radius: float) -> bool:
        raise NotImplementedError

    def _redraw(self) -> None:
        raise NotImplementedError


class BombZone(AreaAttack):
    def __init__(self, center: tuple[float, float]):
        rect = pygame.Rect(0, 0, BOMB_RADIUS * 2, BOMB_RADIUS * 2)
        rect.center = (round(center[0]), round(center[1]))
        super().__init__(rect, BOMB_WARN_FRAMES, BOMB_ACTIVE_FRAMES)

    def hits(self, center: tuple[float, float], radius: float) -> bool:
        return pygame.Vector2(center).distance_to(self.rect.center) < BOMB_RADIUS + radius

    def _redraw(self) -> None:
        self.image.fill((0, 0, 0, 0))
        local_center = (BOMB_RADIUS, BOMB_RADIUS)
        if self.is_active:
            pygame.draw.circle(
                self.image, (*AOE_ACTIVE_COLOR, AOE_ACTIVE_ALPHA), local_center, BOMB_RADIUS
            )
            return
        pygame.draw.circle(
            self.image, (*AOE_WARNING_COLOR, AOE_WARNING_ALPHA), local_center, BOMB_RADIUS
        )
        inner_radius = max(1, int(BOMB_RADIUS * self.warn_progress))
        pygame.draw.circle(
            self.image, (*AOE_WARNING_COLOR, AOE_PROGRESS_ALPHA), local_center, inner_radius
        )
        pygame.draw.circle(
            self.image, (*AOE_WARNING_COLOR, 255), local_center, BOMB_RADIUS, AOE_OUTLINE_WIDTH
        )


class BeamZone(AreaAttack):
    def __init__(self, center_x: float, top: int):
        rect = pygame.Rect(0, top, BEAM_WIDTH, max(1, SCREEN_HEIGHT - top))
        rect.centerx = round(center_x)
        super().__init__(rect, BEAM_WARN_FRAMES, BEAM_ACTIVE_FRAMES)

    def hits(self, center: tuple[float, float], radius: float) -> bool:
        x, y = center
        return abs(x - self.rect.centerx) < BEAM_WIDTH / 2 + radius and y + radius > self.rect.top

    def _redraw(self) -> None:
        self.image.fill((0, 0, 0, 0))
        width, height = self.rect.size
        if self.is_active:
            self.image.fill((*AOE_ACTIVE_COLOR, AOE_ACTIVE_ALPHA))
            return
        self.image.fill((*AOE_WARNING_COLOR, AOE_WARNING_ALPHA))
        inner_width = max(1, int(width * self.warn_progress))
        inner = pygame.Rect(0, 0, inner_width, height)
        inner.centerx = width // 2
        self.image.fill((*AOE_WARNING_COLOR, AOE_PROGRESS_ALPHA), inner)
        pygame.draw.rect(
            self.image, (*AOE_WARNING_COLOR, 255), self.image.get_rect(), AOE_OUTLINE_WIDTH
        )
