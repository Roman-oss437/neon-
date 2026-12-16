from typing import TYPE_CHECKING

from src.settings import (
    BOSS_DEFEAT_DELAY,
    LEVEL1_BONUS_INTERVAL,
    LEVEL1_BONUS_WEIGHTS,
    LEVEL1_MAX_SPEED_BONUS,
    LEVEL1_MIN_SPAWN_INTERVAL,
    LEVEL1_SCORE_PER_TIER,
    LEVEL1_SPAWN_INTERVAL,
    LEVEL1_SPAWN_STEP,
    LEVEL1_SPEED_PER_TIER,
    LEVEL1_TARGET_SCORE,
    LEVEL2_ASTEROID_INTERVAL,
    LEVEL2_BONUS_INTERVAL,
    LEVEL2_BONUS_WEIGHTS,
    LEVEL2_FIRE_SCALE_STEP,
    LEVEL2_KILLS_PER_EXTRA_SHIP,
    LEVEL2_KILLS_PER_TIER,
    LEVEL2_MAX_SHIPS,
    LEVEL2_MIN_FIRE_SCALE,
    LEVEL2_SHIP_SPAWN_INTERVAL,
    LEVEL2_SHIPS_TO_KILL,
    LEVEL2_START_SHIPS,
    LEVEL3_ASTEROID_INTERVAL,
    LEVEL3_BONUS_INTERVAL,
    LEVEL3_BONUS_WEIGHTS,
    MUSIC_BOSS,
    MUSIC_MAIN,
    PERCENT,
    PLAYER_MAX_SHIELD,
)

if TYPE_CHECKING:
    from src.game import GameManager


class Level:
    number = 0
    title = ""
    description: tuple[str, ...] = ()
    free_movement = False
    combat_mode = False
    endless = False
    music_file = MUSIC_MAIN
    asteroid_interval = 0
    bonus_interval = 0
    bonus_weights: dict[str, int] = {}

    def __init__(self, game: "GameManager"):
        self.game = game
        self.asteroid_timer = 0
        self.bonus_timer = 0

    def update(self) -> None:
        self.asteroid_timer += 1
        if self.asteroid_timer >= self.current_asteroid_interval():
            self.asteroid_timer = 0
            self.game.spawn_asteroid(self.asteroid_speed_bonus())

        self.bonus_timer += 1
        if self.bonus_timer >= self.bonus_interval:
            self.bonus_timer = 0
            self.game.spawn_bonus(self.bonus_weights)

    def current_asteroid_interval(self) -> int:
        return self.asteroid_interval

    def asteroid_speed_bonus(self) -> float:
        return 0.0

    def on_enemy_destroyed(self) -> None:
        pass

    def on_boss_defeated(self) -> None:
        pass

    def goal_reached(self) -> bool:
        raise NotImplementedError

    def progress_text(self) -> str:
        raise NotImplementedError


class EndlessLevel(Level):
    endless = True

    def level_score(self) -> int:
        return self.game.score - self.game.level_start_score

    def tier(self) -> int:
        raise NotImplementedError


class AsteroidLevel(EndlessLevel):
    number = 1
    title = "Астероидный пояс"
    description = (
        "Уворачивайся от падающих астероидов.",
        "Движение только влево и вправо: A / D или стрелки.",
        "SPACE при 100% ульты — уничтожить все камни.",
        "Уровень бесконечный: камни всё быстрее и чаще.",
        f"После {LEVEL1_TARGET_SCORE} очков можно лететь дальше (N).",
    )
    bonus_interval = LEVEL1_BONUS_INTERVAL
    bonus_weights = LEVEL1_BONUS_WEIGHTS

    def tier(self) -> int:
        return self.level_score() // LEVEL1_SCORE_PER_TIER

    def current_asteroid_interval(self) -> int:
        return max(
            LEVEL1_MIN_SPAWN_INTERVAL, LEVEL1_SPAWN_INTERVAL - self.tier() * LEVEL1_SPAWN_STEP
        )

    def asteroid_speed_bonus(self) -> float:
        return min(LEVEL1_MAX_SPEED_BONUS, self.tier() * LEVEL1_SPEED_PER_TIER)

    def goal_reached(self) -> bool:
        return self.level_score() >= LEVEL1_TARGET_SCORE

    def progress_text(self) -> str:
        if self.goal_reached():
            return f"Волна {self.tier() + 1}"
        return f"Цель: {self.level_score()}/{LEVEL1_TARGET_SCORE}"


class DogfightLevel(EndlessLevel):
    number = 2
    title = "Воздушный бой"
    description = (
        "Вражеские истребители атакуют! WASD — полёт.",
        "SPACE — лазер, E — самонаводящаяся ракета.",
        f"Щит держит {PLAYER_MAX_SHIELD} ударов — заряжай его энергией.",
        "Уровень бесконечный: врагов всё больше.",
        f"Сбей {LEVEL2_SHIPS_TO_KILL} кораблей — откроется босс (N).",
    )
    free_movement = True
    combat_mode = True
    asteroid_interval = LEVEL2_ASTEROID_INTERVAL
    bonus_interval = LEVEL2_BONUS_INTERVAL
    bonus_weights = LEVEL2_BONUS_WEIGHTS

    def __init__(self, game: "GameManager"):
        super().__init__(game)
        self.kills = 0
        self.ship_timer = 0

    def tier(self) -> int:
        return self.kills // LEVEL2_KILLS_PER_TIER

    def update(self) -> None:
        super().update()
        max_on_screen = min(
            LEVEL2_MAX_SHIPS, LEVEL2_START_SHIPS + self.kills // LEVEL2_KILLS_PER_EXTRA_SHIP
        )
        self.ship_timer += 1
        if (
            self.ship_timer >= LEVEL2_SHIP_SPAWN_INTERVAL
            and len(self.game.enemy_ships) < max_on_screen
        ):
            self.ship_timer = 0
            self.game.spawn_enemy_ship(self.enemy_fire_scale())

    def enemy_fire_scale(self) -> float:
        return max(LEVEL2_MIN_FIRE_SCALE, 1.0 - self.tier() * LEVEL2_FIRE_SCALE_STEP)

    def asteroid_speed_bonus(self) -> float:
        return min(LEVEL1_MAX_SPEED_BONUS, self.tier() * LEVEL1_SPEED_PER_TIER)

    def on_enemy_destroyed(self) -> None:
        self.kills += 1

    def goal_reached(self) -> bool:
        return self.kills >= LEVEL2_SHIPS_TO_KILL

    def progress_text(self) -> str:
        if self.goal_reached():
            return f"Сбито: {self.kills} · волна {self.tier() + 1}"
        return f"Сбито: {self.kills}/{LEVEL2_SHIPS_TO_KILL}"


class BossLevel(Level):
    number = 3
    title = "Флагман"
    description = (
        "Финальная битва с флагманом врага!",
        "Красные зоны — мощные АОЕ-удары.",
        "Покинь зону, пока она не взорвалась.",
        "Лазер, ракеты и щит — как на 2-м уровне.",
        "Цель: уничтожить босса.",
    )
    free_movement = True
    combat_mode = True
    music_file = MUSIC_BOSS
    asteroid_interval = LEVEL3_ASTEROID_INTERVAL
    bonus_interval = LEVEL3_BONUS_INTERVAL
    bonus_weights = LEVEL3_BONUS_WEIGHTS

    def __init__(self, game: "GameManager"):
        super().__init__(game)
        self.boss_spawned = False
        self.defeat_timer: int | None = None

    def update(self) -> None:
        if not self.boss_spawned:
            self.game.spawn_boss()
            self.boss_spawned = True
        if self.defeat_timer is not None:
            self.defeat_timer -= 1
            return
        super().update()

    def on_boss_defeated(self) -> None:
        self.defeat_timer = BOSS_DEFEAT_DELAY

    def goal_reached(self) -> bool:
        return self.defeat_timer is not None and self.defeat_timer <= 0

    def progress_text(self) -> str:
        boss = self.game.boss.sprite
        if boss is None:
            return "Босс: 0%"
        return f"Босс: {max(0, boss.hp) * PERCENT // boss.max_hp}%"


LEVELS: tuple[type[Level], ...] = (AsteroidLevel, DogfightLevel, BossLevel)
