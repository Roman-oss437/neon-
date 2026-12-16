import array
import json
import math
import random
import sys

import pygame

from src.effects import Explosion, Starfield
from src.enemy import Asteroid, Bonus, Boss, EnemyShip
from src.levels import LEVELS, Level
from src.player import Player
from src.projectiles import Laser, Rocket
from src.settings import (
    ASTEROID_SHOT_SCORE,
    BG_COLOR,
    BONUS_ENERGY_AMOUNT,
    BONUS_SCORE,
    BONUS_TYPE_ENERGY,
    BONUS_TYPE_LIFE,
    BORDER_COLOR,
    BOSS_DEATH_EXPLOSIONS,
    BOSS_HP_BAR_BOTTOM,
    BOSS_HP_BAR_HEIGHT,
    BOSS_HP_BAR_WIDTH,
    BOSS_SCORE,
    DANGER_COLOR,
    END_BEST_Y,
    END_MENU_Y,
    END_OVERLAY_RGBA,
    END_RECORD_Y,
    END_RESTART_Y,
    END_RETRY_Y,
    END_SCORE_Y,
    END_SUBTITLE_Y,
    END_TITLE_Y,
    ENEMY_DROP_CHANCE,
    ENEMY_SHIP_SCORE,
    ENERGY_BONUS_COLOR,
    EXPLOSION_BIG_RADIUS,
    EXPLOSION_SMALL_RADIUS,
    FALLBACK_FONT_NAME,
    FONT_MAIN_SIZE,
    FONT_SMALL_SIZE,
    FONT_TINY_SIZE,
    FONT_TITLE_SIZE,
    FONTS_DIR,
    FPS,
    GAME_TITLE,
    HEALTH_BAR_BG_COLOR,
    HELP_FIRST_LINE_Y,
    HELP_LINE_STEP,
    HELP_PANEL_BORDER,
    HELP_PANEL_HEIGHT,
    HELP_PANEL_RADIUS,
    HELP_PANEL_X,
    HELP_PANEL_Y,
    HIGH_SCORE_FILE,
    HIT_HULL,
    HIT_SHIELD,
    HUD_FOURTH_Y,
    HUD_LIVES_Y,
    HUD_MARGIN,
    HUD_RECORD_Y,
    HUD_SCORE_Y,
    HUD_SEGMENT_GAP,
    HUD_SEGMENT_HEIGHT,
    HUD_SEGMENT_OFFSET_X,
    HUD_SEGMENT_WIDTH,
    HUD_THIRD_Y,
    IMAGE_FILES,
    IMAGES_DIR,
    INTRO_CONTINUE_Y,
    INTRO_FIRST_LINE_Y,
    INTRO_INPUT_DELAY,
    INTRO_LEVEL_Y,
    INTRO_LINE_STEP,
    INTRO_MENU_Y,
    INTRO_TITLE_Y,
    LASER_OFFSET_X,
    LIFE_BONUS_COLOR,
    MAX_AMPLITUDE,
    MENU_EXIT_Y,
    MENU_HELP_Y,
    MENU_RECORD_Y,
    MENU_SELECT_Y,
    MENU_START_Y,
    MENU_TITLE_Y,
    MIXER_CHANNELS,
    MUSIC_MAIN,
    MUSIC_VOLUME,
    MUTED_TEXT_COLOR,
    PANEL_COLOR,
    PAUSE_MENU_Y,
    PAUSE_OVERLAY_RGBA,
    PAUSE_RESUME_Y,
    PAUSE_TITLE_Y,
    PERCENT,
    PLAYER_COLOR,
    PLAYER_MAX_ROCKETS,
    PLAYER_MAX_SHIELD,
    PLAYER_START_LIVES,
    ROCKET_BONUS_COLOR,
    ROCKET_EXPLOSION_RADIUS,
    ROCKETS_PER_PICKUP,
    SAMPLE_RATE,
    SCORE_PER_DODGE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHIELD_COLOR,
    SHIELD_PER_PICKUP,
    SOUND_EFFECTS,
    SOUNDS_DIR,
    STATE_GAME_OVER,
    STATE_LEVEL_INTRO,
    STATE_MENU,
    STATE_PAUSED,
    STATE_PLAYING,
    STATE_VICTORY,
    TEXT_COLOR,
    ULTRA_BONUS_PER_ENEMY,
    ULTRA_COLOR,
    ULTRA_FLASH_ALPHA,
    ULTRA_FLASH_FRAMES,
)

HELP_LINES = (
    ("УПРАВЛЕНИЕ", ULTRA_COLOR),
    ("A / D или ← / → — движение", TEXT_COLOR),
    ("W / S или ↑ / ↓ — вверх-вниз (ур. 2–3)", TEXT_COLOR),
    ("SPACE — ульта (ур. 1) / лазер (ур. 2–3)", TEXT_COLOR),
    ("E — самонаводящаяся ракета (ур. 2–3)", TEXT_COLOR),
    ("P или ESC — пауза", TEXT_COLOR),
    ("Бонусы: розовый — жизнь, синий — энергия,", MUTED_TEXT_COLOR),
    ("оранжевый — ракеты", MUTED_TEXT_COLOR),
)
LEVEL_SELECT_KEYS = {
    pygame.K_1: 1,
    pygame.K_2: 2,
    pygame.K_3: 3,
    pygame.K_KP1: 1,
    pygame.K_KP2: 2,
    pygame.K_KP3: 3,
}
FIRE_KEYS = (pygame.K_SPACE, pygame.K_j)
ROCKET_KEYS = (pygame.K_e, pygame.K_k)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


class GameManager:
    def __init__(self, screen: pygame.Surface, clock: pygame.time.Clock):
        self.screen = screen
        self.clock = clock
        self.state = STATE_MENU
        self.show_controls_help = False
        self.intro_timer = 0

        self.font_title = self._load_font(FONT_TITLE_SIZE)
        self.font_main = self._load_font(FONT_MAIN_SIZE)
        self.font_small = self._load_font(FONT_SMALL_SIZE)
        self.font_tiny = self._load_font(FONT_TINY_SIZE)

        self.images = {key: self._load_image(name) for key, name in IMAGE_FILES.items()}
        if pygame.mixer.get_init():
            pygame.mixer.set_num_channels(MIXER_CHANNELS)
        self.sounds = self._load_sounds()
        self.current_music = ""
        self._play_music(MUSIC_MAIN)

        self._pause_overlay = self._build_overlay(PAUSE_OVERLAY_RGBA)
        self._end_overlay = self._build_overlay(END_OVERLAY_RGBA)
        self._flash_surface = self._build_flash_surface()
        self.starfield = Starfield()

        self.high_score = self._load_high_score()
        self.asteroids = pygame.sprite.Group()
        self.bonuses = pygame.sprite.Group()
        self.enemy_ships = pygame.sprite.Group()
        self.boss = pygame.sprite.GroupSingle()
        self.lasers = pygame.sprite.Group()
        self.rockets = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.area_attacks = pygame.sprite.Group()
        self.effects = pygame.sprite.Group()
        self._world_groups = (
            self.asteroids,
            self.bonuses,
            self.enemy_ships,
            self.boss,
            self.lasers,
            self.rockets,
            self.enemy_bullets,
            self.area_attacks,
            self.effects,
        )

        self.player = Player(self.images["player"])
        self.level: Level = LEVELS[0](self)
        self.score = 0
        self.level_start_score = 0
        self.flash_timer = 0
        self.goal_announced = False
        self.is_new_record = False

    @staticmethod
    def _build_overlay(rgba: tuple[int, int, int, int]) -> pygame.Surface:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill(rgba)
        return overlay

    @staticmethod
    def _build_flash_surface() -> pygame.Surface:
        flash = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        flash.set_alpha(ULTRA_FLASH_ALPHA)
        flash.fill(ULTRA_COLOR)
        return flash

    @staticmethod
    def _load_font(size: int) -> pygame.font.Font:
        try:
            if FONTS_DIR.exists():
                custom_fonts = sorted(list(FONTS_DIR.glob("*.ttf")) + list(FONTS_DIR.glob("*.otf")))
                for font_path in custom_fonts:
                    try:
                        return pygame.font.Font(str(font_path), size)
                    except (pygame.error, OSError):
                        continue
        except OSError:
            pass

        try:
            return pygame.font.SysFont(FALLBACK_FONT_NAME, size, bold=True)
        except (pygame.error, OSError):
            return pygame.font.Font(None, size)

    @staticmethod
    def _load_image(filename: str) -> pygame.Surface | None:
        path = IMAGES_DIR / filename
        if not path.exists():
            return None
        try:
            image = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                return image.convert_alpha()
            return image
        except (pygame.error, OSError):
            return None

    @staticmethod
    def _make_tone_sound(freq: float, duration: float, volume: float) -> pygame.mixer.Sound | None:
        mixer_info = pygame.mixer.get_init()
        if not mixer_info:
            return None
        try:
            channels = mixer_info[2]
            n_samples = max(1, int(SAMPLE_RATE * duration))
            samples = array.array("h")
            amplitude = int(MAX_AMPLITUDE * volume)
            for i in range(n_samples):
                env = 1.0 - (i / n_samples)
                value = int(amplitude * env * math.sin(2.0 * math.pi * freq * (i / SAMPLE_RATE)))
                samples.extend([value] * channels)
            return pygame.mixer.Sound(buffer=samples.tobytes())
        except (pygame.error, OSError, ValueError):
            return None

    def _load_sounds(self) -> dict[str, pygame.mixer.Sound | None]:
        loaded: dict[str, pygame.mixer.Sound | None] = {}
        mixer_ready = pygame.mixer.get_init() is not None

        for key, (filename, freq, duration, volume) in SOUND_EFFECTS.items():
            path = SOUNDS_DIR / filename
            sound: pygame.mixer.Sound | None = None
            if mixer_ready and path.exists():
                try:
                    sound = pygame.mixer.Sound(str(path))
                except (pygame.error, OSError):
                    sound = None
            if sound is None and mixer_ready:
                sound = self._make_tone_sound(freq, duration, volume)
            loaded[key] = sound
        return loaded

    def _play_music(self, filename: str) -> None:
        if not pygame.mixer.get_init() or filename == self.current_music:
            return
        path = SOUNDS_DIR / filename
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(MUSIC_VOLUME)
            pygame.mixer.music.play(-1)
            self.current_music = filename
        except (pygame.error, OSError):
            pass

    def _play_sound(self, key: str) -> None:
        if not pygame.mixer.get_init():
            return
        snd = self.sounds.get(key)
        if snd is not None:
            try:
                snd.play()
            except pygame.error:
                pass

    def _load_high_score(self) -> int:
        if not HIGH_SCORE_FILE.exists():
            self._save_high_score(0)
            return 0
        try:
            data = json.loads(HIGH_SCORE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                return 0
            return max(0, int(data.get("high_score", 0)))
        except (ValueError, OSError, TypeError):
            return 0

    @staticmethod
    def _save_high_score(value: int) -> None:
        try:
            HIGH_SCORE_FILE.write_text(
                json.dumps({"high_score": max(0, int(value))}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _update_high_score_if_needed(self) -> None:
        if self.score > self.high_score:
            self.high_score = self.score
            self.is_new_record = True
            self._save_high_score(self.high_score)

    def start_new_game(self, level_number: int = 1) -> None:
        self.score = 0
        self.is_new_record = False
        self.show_controls_help = False
        self.player = Player(self.images["player"])
        self._enter_level(level_number)

    def retry_level(self) -> None:
        self.score = self.level_start_score
        self.player.lives = PLAYER_START_LIVES
        self._enter_level(self.level.number)

    def _enter_level(self, level_number: int) -> None:
        for group in self._world_groups:
            group.empty()
        self.level = LEVELS[level_number - 1](self)
        self.level_start_score = self.score
        self.flash_timer = 0
        self.goal_announced = False
        self.player.prepare_for_level(self.level.free_movement, self.level.combat_mode)
        self._play_music(self.level.music_file)
        self.intro_timer = INTRO_INPUT_DELAY
        self.state = STATE_LEVEL_INTRO

    def _complete_level(self) -> None:
        if self.level.number >= len(LEVELS):
            self._update_high_score_if_needed()
            self._play_sound("victory")
            self.state = STATE_VICTORY
            return
        self._play_sound("level_up")
        self._enter_level(self.level.number + 1)

    def _game_over(self) -> None:
        self._update_high_score_if_needed()
        self.effects.add(Explosion(self.player.rect.center, EXPLOSION_BIG_RADIUS))
        self._play_sound("game_over")
        self.state = STATE_GAME_OVER

    def spawn_asteroid(self, speed_bonus: float) -> None:
        self.asteroids.add(Asteroid(speed_bonus, self.images["asteroid"]))

    def spawn_bonus(self, weights: dict[str, int], center: tuple[int, int] | None = None) -> None:
        bonus_type = random.choices(list(weights), weights=list(weights.values()))[0]
        image = self.images.get(f"bonus_{bonus_type}")
        self.bonuses.add(Bonus(bonus_type, image, center))

    def spawn_enemy_ship(self, fire_scale: float = 1.0) -> None:
        self.enemy_ships.add(EnemyShip(self.images["enemy_ship"], fire_scale))

    def spawn_boss(self) -> None:
        self.boss.add(Boss(self.images["boss"]))

    def add_score(self, points: int) -> None:
        self.score += points
        self._update_high_score_if_needed()

    def _trigger_ultra(self) -> None:
        if not self.player.can_use_ultra():
            return
        destroyed_count = len(self.asteroids)
        for asteroid in list(self.asteroids):
            self.effects.add(Explosion(asteroid.rect.center, EXPLOSION_SMALL_RADIUS))
            asteroid.kill()
        self.player.consume_ultra()
        self.flash_timer = ULTRA_FLASH_FRAMES
        self.add_score(destroyed_count * ULTRA_BONUS_PER_ENEMY)
        self._play_sound("ultra")

    def _fire_lasers(self) -> None:
        if not self.player.try_fire_laser():
            return
        x, y = self.player.rect.midtop
        self.lasers.add(Laser((x - LASER_OFFSET_X, y)), Laser((x + LASER_OFFSET_X, y)))
        self._play_sound("laser")

    def _fire_rocket(self) -> None:
        if self.player.try_fire_rocket():
            self.rockets.add(Rocket(self.player.rect.midtop, self.images["rocket"]))
            self._play_sound("rocket")

    def _apply_bonus(self, bonus: Bonus) -> None:
        if bonus.bonus_type == BONUS_TYPE_LIFE:
            self.player.add_life()
        elif bonus.bonus_type == BONUS_TYPE_ENERGY:
            if self.player.combat_mode:
                self.player.add_shield(SHIELD_PER_PICKUP)
            else:
                self.player.add_ultra_charge(BONUS_ENERGY_AMOUNT)
        else:
            self.player.add_rockets(ROCKETS_PER_PICKUP)
        self.add_score(BONUS_SCORE)
        self._play_sound("bonus")

    def _damage_player(self) -> None:
        result = self.player.take_damage()
        if result == HIT_SHIELD:
            self._play_sound("shield")
        elif result == HIT_HULL:
            self._play_sound("hit")
            if self.player.lives <= 0:
                self._game_over()

    def update(self) -> None:
        if self.state != STATE_PAUSED:
            self.starfield.update()
        if self.state == STATE_LEVEL_INTRO and self.intro_timer > 0:
            self.intro_timer -= 1
        if self.state in (STATE_GAME_OVER, STATE_VICTORY):
            self.effects.update()
        if self.state != STATE_PLAYING:
            return

        keys = pygame.key.get_pressed()
        self.player.update(keys)
        if self.player.combat_mode and any(keys[key] for key in FIRE_KEYS):
            self._fire_lasers()

        self.level.update()
        self._update_asteroids()
        self._update_enemies()
        self.lasers.update()
        targets = list(self.enemy_ships) + list(self.boss)
        for rocket in list(self.rockets):
            rocket.steer(targets)
            rocket.update()
        self.enemy_bullets.update()
        self.bonuses.update()
        self.effects.update()
        self._update_area_attacks()

        self._handle_weapon_hits()
        self._handle_player_hits()

        if self.flash_timer > 0:
            self.flash_timer -= 1
        self._check_level_goal()

    def _check_level_goal(self) -> None:
        if self.state != STATE_PLAYING or not self.level.goal_reached():
            return
        if not self.level.endless:
            self._complete_level()
        elif not self.goal_announced:
            self.goal_announced = True
            self._play_sound("level_up")

    def _update_asteroids(self) -> None:
        for asteroid in list(self.asteroids):
            asteroid.update()
            if not asteroid.alive():
                self.add_score(SCORE_PER_DODGE)
                self.player.add_dodge_reward()
                self._play_sound("dodge")

    def _update_enemies(self) -> None:
        target = self.player.rect.center
        for ship in self.enemy_ships:
            ship.update()
            bullet = ship.try_fire(target)
            if bullet is not None:
                self.enemy_bullets.add(bullet)
                self._play_sound("enemy_shot")

        boss = self.boss.sprite
        if boss is None:
            return
        boss.update()
        attack = boss.try_attack(target)
        if attack is None:
            return
        bullets, zones = attack
        self.enemy_bullets.add(*bullets)
        self.area_attacks.add(*zones)
        self._play_sound("warning" if zones else "enemy_shot")

    def _update_area_attacks(self) -> None:
        self.area_attacks.update()
        for zone in self.area_attacks:
            if zone.just_activated:
                self._play_sound("boom")

    def _on_ship_destroyed(self, ship: EnemyShip) -> None:
        self.effects.add(Explosion(ship.rect.center, EXPLOSION_SMALL_RADIUS))
        self._play_sound("explosion")
        self.add_score(ENEMY_SHIP_SCORE)
        self.level.on_enemy_destroyed()
        if random.random() < ENEMY_DROP_CHANCE:
            self.spawn_bonus(self.level.bonus_weights, ship.rect.center)

    def _on_boss_destroyed(self, boss: Boss) -> None:
        for _ in range(BOSS_DEATH_EXPLOSIONS):
            point = (
                random.uniform(boss.rect.left, boss.rect.right),
                random.uniform(boss.rect.top, boss.rect.bottom),
            )
            self.effects.add(Explosion(point, EXPLOSION_BIG_RADIUS))
        self.enemy_bullets.empty()
        self.area_attacks.empty()
        self._play_sound("boom")
        self.add_score(BOSS_SCORE)
        self.level.on_boss_defeated()

    def _damage_asteroid(self, asteroid: Asteroid, damage: int) -> None:
        if asteroid.take_hit(damage):
            self.effects.add(Explosion(asteroid.rect.center, EXPLOSION_SMALL_RADIUS))
            self.add_score(ASTEROID_SHOT_SCORE)
            self._play_sound("explosion")

    def _damage_ship(self, ship: EnemyShip, damage: int) -> None:
        if ship.take_hit(damage):
            self._on_ship_destroyed(ship)

    def _damage_boss(self, boss: Boss, damage: int) -> None:
        if boss.take_hit(damage):
            self._on_boss_destroyed(boss)

    def _handle_weapon_hits(self) -> None:
        for laser, asteroids in pygame.sprite.groupcollide(
            self.lasers, self.asteroids, True, False
        ).items():
            self._damage_asteroid(asteroids[0], laser.damage)
        for laser, ships in pygame.sprite.groupcollide(
            self.lasers, self.enemy_ships, True, False
        ).items():
            self._damage_ship(ships[0], laser.damage)

        for rocket in list(self.rockets):
            hit_ships = pygame.sprite.spritecollide(rocket, self.enemy_ships, False)
            hit_asteroids = pygame.sprite.spritecollide(rocket, self.asteroids, False)
            if not hit_ships and not hit_asteroids:
                continue
            rocket.kill()
            self.effects.add(Explosion(rocket.rect.center, ROCKET_EXPLOSION_RADIUS))
            if hit_ships:
                self._damage_ship(hit_ships[0], rocket.damage)
            else:
                self._damage_asteroid(hit_asteroids[0], rocket.damage)

        boss = self.boss.sprite
        if boss is None or boss.entering:
            return
        collide = pygame.sprite.collide_mask
        for laser in pygame.sprite.spritecollide(boss, self.lasers, True, collide):
            self._damage_boss(boss, laser.damage)
        for rocket in pygame.sprite.spritecollide(boss, self.rockets, True, collide):
            self.effects.add(Explosion(rocket.rect.center, ROCKET_EXPLOSION_RADIUS))
            self._damage_boss(boss, rocket.damage)

    def _handle_player_hits(self) -> None:
        player = self.player
        center = pygame.Vector2(player.rect.center)
        radius = player.hit_radius

        for asteroid in list(self.asteroids):
            if center.distance_to(asteroid.rect.center) < asteroid.radius + radius:
                asteroid.kill()
                self.effects.add(Explosion(asteroid.rect.center, EXPLOSION_SMALL_RADIUS))
                self._damage_player()

        for bullet in list(self.enemy_bullets):
            if center.distance_to(bullet.rect.center) < bullet.radius + radius:
                bullet.kill()
                self._damage_player()

        for ship in pygame.sprite.spritecollide(player, self.enemy_ships, False):
            ship.kill()
            self._on_ship_destroyed(ship)
            self._damage_player()

        boss = self.boss.sprite
        if boss is not None and pygame.sprite.collide_mask(player, boss):
            self._damage_player()

        for zone in self.area_attacks:
            if zone.is_active and not zone.has_hit and zone.hits(center, radius):
                zone.has_hit = True
                self._damage_player()

        if self.state != STATE_PLAYING:
            return
        for bonus in pygame.sprite.spritecollide(player, self.bonuses, True):
            self._apply_bonus(bonus)

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit_game()
            elif event.type == pygame.KEYDOWN:
                handler = {
                    STATE_MENU: self._handle_menu_key,
                    STATE_LEVEL_INTRO: self._handle_intro_key,
                    STATE_PLAYING: self._handle_playing_key,
                    STATE_PAUSED: self._handle_paused_key,
                    STATE_GAME_OVER: self._handle_game_over_key,
                    STATE_VICTORY: self._handle_victory_key,
                }[self.state]
                handler(event.key)

    def _handle_menu_key(self, key: int) -> None:
        if key in CONFIRM_KEYS:
            self.start_new_game()
        elif key in LEVEL_SELECT_KEYS:
            self.start_new_game(LEVEL_SELECT_KEYS[key])
        elif key in (pygame.K_h, pygame.K_F1):
            self.show_controls_help = not self.show_controls_help
        elif key == pygame.K_ESCAPE:
            self._quit_game()

    def _handle_intro_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self._go_to_menu()
        elif key in CONFIRM_KEYS and self.intro_timer == 0:
            self.state = STATE_PLAYING

    def _handle_playing_key(self, key: int) -> None:
        if key in (pygame.K_p, pygame.K_ESCAPE):
            self.state = STATE_PAUSED
        elif key == pygame.K_SPACE and not self.player.combat_mode:
            self._trigger_ultra()
        elif key in ROCKET_KEYS:
            self._fire_rocket()
        elif key == pygame.K_n and self.level.endless and self.level.goal_reached():
            self._complete_level()

    def _handle_paused_key(self, key: int) -> None:
        if key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_SPACE):
            self.state = STATE_PLAYING
        elif key == pygame.K_m:
            self._go_to_menu()

    def _handle_game_over_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
            self.start_new_game()
        elif key == pygame.K_c:
            self.retry_level()
        elif key == pygame.K_m:
            self._go_to_menu()

    def _handle_victory_key(self, key: int) -> None:
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
            self.start_new_game()
        elif key == pygame.K_m:
            self._go_to_menu()

    def _go_to_menu(self) -> None:
        self.state = STATE_MENU
        self._play_music(MUSIC_MAIN)

    def draw(self) -> None:
        self.screen.fill(BG_COLOR)
        self.starfield.draw(self.screen)

        if self.state == STATE_MENU:
            self._draw_menu()
        elif self.state == STATE_LEVEL_INTRO:
            self._draw_level_intro()
        elif self.state == STATE_PLAYING:
            self._draw_world()
            self._draw_hud()
        elif self.state == STATE_PAUSED:
            self._draw_world()
            self._draw_hud()
            self._draw_pause_overlay()
        elif self.state == STATE_GAME_OVER:
            self._draw_world(draw_player=False)
            self._draw_game_over_overlay()
        elif self.state == STATE_VICTORY:
            self._draw_world()
            self._draw_victory_overlay()

        pygame.display.flip()

    def _draw_centered_text(
        self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int
    ) -> None:
        surf = font.render(text, True, color)
        self.screen.blit(surf, surf.get_rect(centerx=SCREEN_WIDTH // 2, y=y))

    def _draw_right_text(
        self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int
    ) -> None:
        surf = font.render(text, True, color)
        self.screen.blit(surf, surf.get_rect(right=SCREEN_WIDTH - HUD_MARGIN, y=y))

    def _draw_menu(self) -> None:
        self._draw_centered_text(GAME_TITLE.upper(), self.font_title, PLAYER_COLOR, MENU_TITLE_Y)
        self._draw_centered_text(
            f"Рекорд: {self.high_score}", self.font_main, ULTRA_COLOR, MENU_RECORD_Y
        )
        self._draw_centered_text(
            "ENTER / SPACE — Начать игру", self.font_main, TEXT_COLOR, MENU_START_Y
        )
        self._draw_centered_text(
            "1 / 2 / 3 — Начать с выбранного уровня", self.font_small, TEXT_COLOR, MENU_SELECT_Y
        )
        self._draw_centered_text(
            "H — Управление и правила", self.font_small, MUTED_TEXT_COLOR, MENU_HELP_Y
        )
        self._draw_centered_text("ESC — Выход", self.font_small, MUTED_TEXT_COLOR, MENU_EXIT_Y)

        if self.show_controls_help:
            panel = pygame.Rect(
                HELP_PANEL_X, HELP_PANEL_Y, SCREEN_WIDTH - 2 * HELP_PANEL_X, HELP_PANEL_HEIGHT
            )
            pygame.draw.rect(self.screen, PANEL_COLOR, panel, border_radius=HELP_PANEL_RADIUS)
            pygame.draw.rect(
                self.screen, BORDER_COLOR, panel, HELP_PANEL_BORDER, border_radius=HELP_PANEL_RADIUS
            )
            for index, (line, color) in enumerate(HELP_LINES):
                y = HELP_FIRST_LINE_Y + index * HELP_LINE_STEP
                self._draw_centered_text(line, self.font_tiny, color, y)

    def _draw_level_intro(self) -> None:
        level = self.level
        self._draw_centered_text(
            f"УРОВЕНЬ {level.number} / {len(LEVELS)}", self.font_title, ULTRA_COLOR, INTRO_LEVEL_Y
        )
        self._draw_centered_text(level.title, self.font_main, PLAYER_COLOR, INTRO_TITLE_Y)
        for index, line in enumerate(level.description):
            y = INTRO_FIRST_LINE_Y + index * INTRO_LINE_STEP
            self._draw_centered_text(line, self.font_small, TEXT_COLOR, y)
        if self.intro_timer == 0:
            self._draw_centered_text(
                "ENTER / SPACE — В бой!", self.font_main, ULTRA_COLOR, INTRO_CONTINUE_Y
            )
        self._draw_centered_text("ESC — В меню", self.font_small, MUTED_TEXT_COLOR, INTRO_MENU_Y)

    def _draw_world(self, draw_player: bool = True) -> None:
        self.area_attacks.draw(self.screen)
        self.bonuses.draw(self.screen)
        self.asteroids.draw(self.screen)
        self.enemy_ships.draw(self.screen)
        self.boss.draw(self.screen)
        self.rockets.draw(self.screen)
        self.lasers.draw(self.screen)
        self.enemy_bullets.draw(self.screen)
        if draw_player:
            self.player.draw_with_effects(self.screen)
        self.effects.draw(self.screen)

        if self.flash_timer > 0:
            self.screen.blit(self._flash_surface, (0, 0))

    def _draw_hud(self) -> None:
        player = self.player
        score_txt = self.font_main.render(f"Счёт: {self.score}", True, TEXT_COLOR)
        record_txt = self.font_tiny.render(f"Рекорд: {self.high_score}", True, ULTRA_COLOR)
        self.screen.blit(score_txt, (HUD_MARGIN, HUD_SCORE_Y))
        self.screen.blit(record_txt, (HUD_MARGIN, HUD_RECORD_Y))

        if player.combat_mode:
            self._draw_segment_bar(
                "Щит", player.shield, PLAYER_MAX_SHIELD, SHIELD_COLOR, HUD_THIRD_Y
            )
            self._draw_segment_bar(
                "Ракеты", player.rockets, PLAYER_MAX_ROCKETS, ROCKET_BONUS_COLOR, HUD_FOURTH_Y
            )
        elif player.can_use_ultra():
            ultra_txt = self.font_small.render("УЛЬТА ГОТОВА! [SPACE]", True, ULTRA_COLOR)
            self.screen.blit(ultra_txt, (HUD_MARGIN, HUD_THIRD_Y))
        else:
            ultra_txt = self.font_small.render(
                f"Ульта: {player.ultra_charge}%", True, ENERGY_BONUS_COLOR
            )
            self.screen.blit(ultra_txt, (HUD_MARGIN, HUD_THIRD_Y))

        self._draw_right_text(
            f"Уровень {self.level.number}/{len(LEVELS)}", self.font_small, TEXT_COLOR, HUD_SCORE_Y
        )
        self._draw_right_text(
            f"Жизни: {player.lives}", self.font_small, LIFE_BONUS_COLOR, HUD_LIVES_Y
        )
        self._draw_right_text(
            self.level.progress_text(), self.font_tiny, MUTED_TEXT_COLOR, HUD_THIRD_Y
        )
        if self.level.endless and self.level.goal_reached():
            self._draw_right_text(
                "N — следующий уровень", self.font_tiny, ULTRA_COLOR, HUD_FOURTH_Y
            )

        boss = self.boss.sprite
        if boss is not None:
            self._draw_boss_bar(boss)

    def _draw_segment_bar(
        self, label: str, value: int, maximum: int, color: tuple[int, int, int], y: int
    ) -> None:
        label_surf = self.font_tiny.render(label, True, color)
        self.screen.blit(label_surf, (HUD_MARGIN, y))
        x = HUD_MARGIN + label_surf.get_width() + HUD_SEGMENT_OFFSET_X
        segment_y = y + (label_surf.get_height() - HUD_SEGMENT_HEIGHT) // 2
        for index in range(maximum):
            rect = pygame.Rect(
                x + index * (HUD_SEGMENT_WIDTH + HUD_SEGMENT_GAP),
                segment_y,
                HUD_SEGMENT_WIDTH,
                HUD_SEGMENT_HEIGHT,
            )
            if index < value:
                pygame.draw.rect(self.screen, color, rect)
            else:
                pygame.draw.rect(self.screen, color, rect, 1)

    def _draw_boss_bar(self, boss: Boss) -> None:
        bar = pygame.Rect(0, 0, BOSS_HP_BAR_WIDTH, BOSS_HP_BAR_HEIGHT)
        bar.midbottom = (SCREEN_WIDTH // 2, SCREEN_HEIGHT - BOSS_HP_BAR_BOTTOM)
        pygame.draw.rect(self.screen, HEALTH_BAR_BG_COLOR, bar)
        filled = bar.copy()
        filled.width = int(bar.width * max(0, boss.hp) / boss.max_hp)
        pygame.draw.rect(self.screen, DANGER_COLOR, filled)
        pygame.draw.rect(self.screen, TEXT_COLOR, bar, 1)
        percent = max(0, boss.hp) * PERCENT // boss.max_hp
        label = f"ФЛАГМАН {percent}%" + (" — ЯРОСТЬ!" if boss.enraged else "")
        label_surf = self.font_tiny.render(label, True, TEXT_COLOR)
        self.screen.blit(label_surf, label_surf.get_rect(midbottom=bar.midtop))

    def _draw_pause_overlay(self) -> None:
        self.screen.blit(self._pause_overlay, (0, 0))
        self._draw_centered_text("ПАУЗА", self.font_title, ULTRA_COLOR, PAUSE_TITLE_Y)
        self._draw_centered_text(
            "P / ESC / SPACE — Продолжить", self.font_main, TEXT_COLOR, PAUSE_RESUME_Y
        )
        self._draw_centered_text(
            "M — В главное меню", self.font_small, MUTED_TEXT_COLOR, PAUSE_MENU_Y
        )

    def _draw_end_stats(self) -> None:
        self._draw_centered_text(
            f"Итоговый счёт: {self.score}", self.font_main, TEXT_COLOR, END_SCORE_Y
        )
        self._draw_centered_text(
            f"Лучший результат: {self.high_score}", self.font_main, ULTRA_COLOR, END_BEST_Y
        )
        if self.is_new_record:
            self._draw_centered_text(
                "НОВЫЙ РЕКОРД!", self.font_small, LIFE_BONUS_COLOR, END_RECORD_Y
            )

    def _draw_game_over_overlay(self) -> None:
        self.screen.blit(self._end_overlay, (0, 0))
        self._draw_centered_text("ИГРА ОКОНЧЕНА", self.font_title, DANGER_COLOR, END_TITLE_Y)
        self._draw_centered_text(
            f"Уровень {self.level.number}: {self.level.title}",
            self.font_small,
            MUTED_TEXT_COLOR,
            END_SUBTITLE_Y,
        )
        self._draw_end_stats()
        self._draw_centered_text(
            "ENTER / R — Заново с 1 уровня", self.font_small, TEXT_COLOR, END_RESTART_Y
        )
        self._draw_centered_text(
            f"C — Повторить уровень {self.level.number}", self.font_small, TEXT_COLOR, END_RETRY_Y
        )
        self._draw_centered_text(
            "M — В главное меню", self.font_small, MUTED_TEXT_COLOR, END_MENU_Y
        )

    def _draw_victory_overlay(self) -> None:
        self.screen.blit(self._end_overlay, (0, 0))
        self._draw_centered_text("ПОБЕДА!", self.font_title, ULTRA_COLOR, END_TITLE_Y)
        self._draw_centered_text(
            "Флагман уничтожен, сектор свободен", self.font_small, PLAYER_COLOR, END_SUBTITLE_Y
        )
        self._draw_end_stats()
        self._draw_centered_text(
            "ENTER / R — Играть снова", self.font_small, TEXT_COLOR, END_RESTART_Y
        )
        self._draw_centered_text(
            "M — В главное меню", self.font_small, MUTED_TEXT_COLOR, END_RETRY_Y
        )

    def run(self) -> None:
        while True:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)

    @staticmethod
    def _quit_game() -> None:
        pygame.quit()
        sys.exit()
