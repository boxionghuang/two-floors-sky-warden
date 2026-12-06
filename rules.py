"""Two Floors: a two-floor platformer with a fixed 1/60 s step.

Everything that decides the game lives here. No pygame, no drawing, no sound.
Both floors are data (data/level.json); this file only knows how to run them.
"""

import json
import math
from pathlib import Path

from sky_warden import SkyWarden

DT = 1.0 / 60.0
DATA_PATH = Path(__file__).resolve().parent / "data" / "level.json"


def load_data(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
    # floors[0] is the same dictionary as the top-level "level"/"world" pair,
    # so tests (and old saves) can keep editing cfg["world"] directly.
    if "floors" not in cfg:
        cfg["floors"] = [{"level": cfg["level"], "world": cfg["world"]},
                         {"level": cfg["level2"], "world": cfg["world2"]}]
    return cfg


def steps(seconds):
    return round(seconds / DT)


def overlaps(a, b):
    return (a["x"] < b["x"] + b["w"] and a["x"] + a["w"] > b["x"]
            and a["y"] < b["y"] + b["h"] and a["y"] + a["h"] > b["y"])


class Game:
    """Two floors, three lives, one run."""

    def __init__(self, cfg=None):
        self.cfg = cfg if cfg is not None else load_data()
        self.reset()

    # ---- setting up ----
    def reset(self):
        cfg = self.cfg
        self.time = 0.0
        self.step_count = 0
        self.lives = cfg["player"]["lives"]
        self.collected = 0
        self.stomps = 0
        self.stomp_level = 0
        self.over = False
        self.won = False
        self.left = False
        self.right = False
        self.jump_held = False
        self.jumping = False
        self._jump = False
        self.jump_buffer = 0
        self.invuln = 0
        self.fx = []
        self.level_index = 0
        self._load_floor(0)
        self.invuln = 0

    def _load_floor(self, index):
        cfg = self.cfg
        self.level_index = index
        data = cfg["floors"][index]
        self.level = data["level"]
        self.world = data["world"]
        self.level_w = self.level["width"]
        self.level_h = self.level["height"]
        spawn = self.level["spawn"]
        self.player = {
            "x": float(spawn["x"]),
            "y": float(spawn["y"]),
            "w": cfg["player"]["w"],
            "h": cfg["player"]["h"],
            "vy": 0.0,
            "on_ground": False,
        }
        self.platforms = []
        for p in self.world["platforms"]:
            q = dict(p)
            q["bx"] = float(p["x"])
            q["by"] = float(p["y"])
            q["x"] = float(p["x"])
            q["y"] = float(p["y"])
            q["dx"] = 0.0
            q["dy"] = 0.0
            self.platforms.append(q)
        self.riding = None
        self.lasers = []
        self._reset_sky_warden()
        self.coins = [{"x": c["x"], "y": c["y"], "taken": False}
                      for c in self.world["coins"]]
        self.enemies = [{"x": float(e["x"]), "y": float(e["y"]), "w": e["w"], "h": e["h"],
                         "left": float(e["left"]), "right": float(e["right"]),
                         "speed": float(e["speed"]), "dir": 1.0,
                         "hp": int(e.get("hp", 1)), "max_hp": int(e.get("hp", 1)),
                         "boss": bool(e.get("boss", False)),
                         "laser_interval": e.get("laser_interval"),
                         "laser_wait": steps(e.get("laser_interval", 0))
                         if e.get("laser_interval") else None,
                         "laser_speed": float(e.get("laser_speed", 420))}
                        for e in self.world["enemies"]]
        self.invuln = steps(cfg["player"]["invuln"])

    def _reset_sky_warden(self):
        config = self.world.get("sky_warden")
        self.sky_warden = SkyWarden(config, DT) if config else None

    def _move_sky_warden(self):
        if self.sky_warden is None or self.over:
            return
        hit = self.sky_warden.advance(self.player, self.platforms, self.level_h, overlaps)
        if hit and not self.invuln:
            self._lose_life("sky spark")

    @property
    def score(self):
        return self.collected * self.cfg["coin"]["value"]

    @property
    def time_left(self):
        return max(0.0, float(self.cfg["duration"]) - self.time)

    @property
    def boss_alive(self):
        return any(e["boss"] and e["hp"] > 0 for e in self.enemies)

    # ---- what the player does ----
    def set_input(self, left=False, right=False):
        self.left = bool(left)
        self.right = bool(right)

    def jump(self):
        self._jump = True
        self.jump_buffer = 8

    def set_jump_held(self, held):
        held = bool(held)
        if held and not self.jump_held:
            self.jump()
        self.jump_held = held

    # ---- the fixed step ----
    def step(self):
        if self.over:
            return
        self.step_count += 1
        self.time += DT
        self._move_platforms()
        self._carry()
        self._move_x()
        self._move_y()
        self._move_enemies()
        self._move_lasers()
        self._move_sky_warden()
        self._take_coins()
        self._touch_enemies()
        self._check_goal()
        self._check_fall_and_time()
        if self.invuln > 0:
            self.invuln -= 1

    def _move_x(self):
        p = self.player
        speed = self.cfg["physics"]["move_speed"] * (1.0 + 0.08 * self.stomp_level)
        vx = (1 if self.right else 0) - (1 if self.left else 0)
        vx *= speed
        p["x"] += vx * DT
        p["x"] = max(0.0, min(self.level_w - p["w"], p["x"]))
        if vx == 0:
            return
        for solid in self.platforms:
            if not overlaps(p, solid):
                continue
            if vx > 0:
                p["x"] = solid["x"] - p["w"]
            else:
                p["x"] = solid["x"] + solid["w"]

    def _move_y(self):
        p = self.player
        physics = self.cfg["physics"]
        if p["on_ground"] and (self._jump or self.jump_buffer > 0):
            p["vy"] = -physics["jump_speed"] * (1.0 + 0.06 * self.stomp_level)
            p["on_ground"] = False
            self.jumping = True
            self.jump_buffer = 0
        self._jump = False
        if self.jump_buffer > 0:
            self.jump_buffer -= 1
        if self.jumping and not self.jump_held and p["vy"] < -physics["min_jump_speed"]:
            p["vy"] = -physics["min_jump_speed"]
        p["vy"] = min(p["vy"] + physics["gravity"] * DT, physics["max_fall"])
        p["y"] += p["vy"] * DT
        p["on_ground"] = False
        for solid in self.platforms:
            if not overlaps(p, solid):
                continue
            if p["vy"] > 0:
                p["y"] = solid["y"] - p["h"]
                p["vy"] = 0.0
                p["on_ground"] = True
            elif p["vy"] < 0:
                p["y"] = solid["y"] + solid["h"]
                p["vy"] = 0.0
        if p["on_ground"]:
            self.jumping = False
        self._find_riding()

    def _move_platforms(self):
        for p in self.platforms:
            axis = p.get("axis")
            if not axis:
                p["dx"] = p["dy"] = 0.0
                continue
            old_x, old_y = p["x"], p["y"]
            angle = self.time * (p["speed"] / max(1.0, p["range"]))
            offset = p["range"] * math.sin(angle)
            if axis == "x":
                p["x"] = p["bx"] + offset
            else:
                p["y"] = p["by"] + offset
            p["dx"] = p["x"] - old_x
            p["dy"] = p["y"] - old_y

    def _carry(self):
        if self.riding is None:
            return
        platform = self.platforms[self.riding]
        self.player["x"] += platform["dx"]
        self.player["y"] += platform["dy"]

    def _find_riding(self):
        self.riding = None
        p = self.player
        for i, platform in enumerate(self.platforms):
            if (abs(p["y"] + p["h"] - platform["y"]) <= 0.6
                    and p["x"] + p["w"] > platform["x"]
                    and p["x"] < platform["x"] + platform["w"]):
                self.riding = i
                return

    def _move_enemies(self):
        for e in self.enemies:
            if e["laser_wait"] is not None:
                e["laser_wait"] -= 1
                if e["laser_wait"] <= 0:
                    e["laser_wait"] = steps(e["laser_interval"])
                    if abs(self.player["x"] - e["x"]) < 700:
                        self.lasers.append({"x": e["x"] + e["w"] / 2,
                                            "y": e["y"] + 8, "w": 26, "h": 10,
                                            "dir": 1.0 if self.player["x"] > e["x"] else -1.0,
                                            "speed": e["laser_speed"]})
            if e["boss"]:
                dx = self.player["x"] - e["x"]
                if abs(dx) < 400:
                    e["dir"] = 1.0 if dx > 0 else -1.0
                    rage = 1.0 + 0.25 * (e["max_hp"] - e["hp"])
                    speed = e["speed"] * rage
                else:
                    speed = 70.0
                e["x"] += e["dir"] * speed * DT
                if e["x"] <= e["left"]:
                    e["x"] = e["left"]
                    e["dir"] = 1.0
                elif e["x"] + e["w"] >= e["right"]:
                    e["x"] = e["right"] - e["w"]
                    e["dir"] = -1.0
                continue
            e["x"] += e["dir"] * e["speed"] * DT
            if e["x"] <= e["left"]:
                e["x"] = e["left"]
                e["dir"] = 1.0
            elif e["x"] + e["w"] >= e["right"]:
                e["x"] = e["right"] - e["w"]
                e["dir"] = -1.0

    def _move_lasers(self):
        p = self.player
        keep = []
        for laser in self.lasers:
            laser["x"] += laser["dir"] * laser["speed"] * DT
            if laser["x"] < -80 or laser["x"] > self.level_w + 80:
                continue
            if self.invuln == 0 and overlaps(p, laser):
                self._lose_life("laser")
                return
            keep.append(laser)
        self.lasers = keep

    def _take_coins(self):
        radius = self.cfg["coin"]["radius"]
        for coin in self.coins:
            if coin["taken"]:
                continue
            box = {"x": coin["x"] - radius, "y": coin["y"] - radius,
                   "w": radius * 2, "h": radius * 2}
            if overlaps(self.player, box):
                coin["taken"] = True
                self.collected += 1
                self.fx.append({"kind": "coin", "x": coin["x"], "y": coin["y"]})

    def _touch_enemies(self):
        if self.over:
            return
        for e in list(self.enemies):
            if not overlaps(self.player, e):
                continue
            feet = self.player["y"] + self.player["h"]
            if self.player["vy"] > 0 and feet - e["y"] <= 14:
                e["hp"] -= 1
                self.player["vy"] = -self.cfg["physics"]["stomp_bounce"]
                self.jumping = False
                if e["hp"] <= 0:
                    self.enemies.remove(e)
                    self.stomps += 1
                    if self.stomps % 3 == 0 and self.stomp_level < 3:
                        self.stomp_level += 1
                        self.fx.append({"kind": "stronger", "level": self.stomp_level})
                    self.fx.append({"kind": "stomp", "x": e["x"], "y": e["y"],
                                    "boss": e["boss"]})
                else:
                    self.fx.append({"kind": "boss_hit", "x": e["x"], "y": e["y"]})
                return
            if self.invuln > 0:
                continue
            self._lose_life("enemy")
            return

    def _check_goal(self):
        if self.over or self.boss_alive:
            return
        if overlaps(self.player, self.world["goal"]):
            if self.level_index < len(self.cfg["floors"]) - 1:
                self._load_floor(self.level_index + 1)
                self.invuln = steps(self.cfg["player"]["invuln"])
                self.fx.append({"kind": "floor", "index": self.level_index})
            else:
                self.over = True
                self.won = True
                self.fx.append({"kind": "end", "won": True})

    def _check_fall_and_time(self):
        if self.over:
            return
        if self.player["y"] > self.level_h + 80:
            self._lose_life("fall")
        elif self.time >= float(self.cfg["duration"]) - 1e-9:
            self.over = True
            self.won = False
            self.fx.append({"kind": "end", "won": False})

    def _lose_life(self, why):
        self.lives -= 1
        self.fx.append({"kind": "hurt", "why": why, "lives": self.lives})
        if self.lives <= 0:
            self.lives = 0
            self.over = True
            self.won = False
            self.fx.append({"kind": "end", "won": False})
            return
        spawn = self.level["spawn"]
        self.player["x"] = float(spawn["x"])
        self.player["y"] = float(spawn["y"])
        self.player["vy"] = 0.0
        self.player["on_ground"] = False
        self.invuln = steps(self.cfg["player"]["invuln"])
        self.riding = None
        self.lasers = []
        self._reset_sky_warden()
        for enemy, start in zip(self.enemies, self.world["enemies"]):
            enemy["x"] = float(start["x"])
            enemy["y"] = float(start["y"])
            enemy["dir"] = 1.0
            enemy["hp"] = int(start.get("hp", 1))

    # ---- one dictionary, used by the replay digest ----
    def state(self):
        p = self.player
        state = {
            "time": round(self.time, 6),
            "steps": self.step_count,
            "floor": self.level_index,
            "player": [round(p["x"], 4), round(p["y"], 4), round(p["vy"], 4),
                       p["on_ground"], self.lives, self.invuln],
            "coins": [int(c["taken"]) for c in self.coins],
            "collected": self.collected,
            "enemies": [[round(e["x"], 4), round(e["y"], 4), e["dir"], e["hp"]]
                        for e in self.enemies],
            "score": self.score,
            "over": self.over,
            "won": self.won,
            "stomp_level": self.stomp_level,
            "platforms": [[round(p["x"], 3), round(p["y"], 3)] for p in self.platforms],
            "lasers": [[round(l["x"], 3), l["y"]] for l in self.lasers],
        }
        if self.sky_warden is not None:
            state["sky_warden"] = self.sky_warden.state()
        return state
