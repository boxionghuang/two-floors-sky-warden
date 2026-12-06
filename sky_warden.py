"""Fixed-step behaviour for the Sky Warden and its falling sparks."""

from dataclasses import dataclass
import math


@dataclass
class Spark:
    x: float
    y: float
    width: int
    height: int

    @property
    def box(self):
        return {"x": self.x - self.width / 2, "y": self.y,
                "w": self.width, "h": self.height}


class SkyWarden:
    """Patrol, lock a world-space column, then drop a spark in that column."""

    def __init__(self, config, dt):
        self.config = config
        self.dt = dt
        self.warning_ticks = round(config["warning_seconds"] / dt)
        self.age = 0
        self.x = config["x"]
        self.y = config["y"]
        self.warning = 0
        self.cooldown = round(config["initial_seconds"] / dt)
        self.target = None
        self.spark = None

    def advance(self, player, platforms, level_height, intersects):
        self.age += 1
        phase = self.age * self.dt * math.tau / self.config["patrol_seconds"]
        self.x = self.config["x"] + self.config["patrol_span"] * math.sin(phase)
        self.y = self.config["y"] + 12 * math.sin(phase * 2)

        if self.spark is not None:
            self.spark.y += self.config["spark_speed"] * self.dt
            box = self.spark.box
            if any(intersects(box, p) for p in platforms):
                self.spark = None
            elif intersects(box, player):
                self.spark = None
                return True
            elif box["y"] + box["h"] >= level_height:
                self.spark = None
            return False

        if self.warning:
            self.warning -= 1
            if self.warning == 0:
                self.spark = Spark(self.target, self.y + 24,
                                   self.config["spark_width"], self.config["spark_height"])
                self.target = None
                self.cooldown = round(self.config["cooldown_seconds"] / self.dt)
            return False

        self.cooldown = max(0, self.cooldown - 1)
        player_x = player["x"] + player["w"] / 2
        if not self.cooldown and abs(player_x - self.x) <= self.config["range"]:
            self.target = player_x
            self.warning = self.warning_ticks
        return False

    def state(self):
        spark = self.spark
        return [self.age, self.warning, self.cooldown, self.target,
                [spark.x, round(spark.y, 4)] if spark is not None else None]
