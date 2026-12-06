"""Tests for the Nine Floors rules. No pygame, no window."""

import json
import unittest

import rules


def config():
    return rules.load_data()


def make_game(**changes):
    cfg = config()
    for key, value in changes.items():
        if key == "duration":
            cfg["duration"] = value
        elif key == "lives":
            cfg["player"]["lives"] = value
        elif key == "spawn":
            cfg["level"]["spawn"] = value
        elif key == "platforms":
            cfg["world"]["platforms"] = value
        elif key == "coins":
            cfg["world"]["coins"] = value
        elif key == "enemies":
            cfg["world"]["enemies"] = value
        elif key == "goal":
            cfg["world"]["goal"] = value
    return rules.Game(cfg)


def run(game, n, left=False, right=False, jump_at=()):
    for i in range(n):
        if i in jump_at:
            game.jump()
        game.set_input(left, right)
        game.step()


class StartTests(unittest.TestCase):
    def test_starts_at_the_spawn_with_three_lives(self):
        game = make_game()
        self.assertEqual(game.player["x"], 80)
        self.assertEqual(game.lives, 3)
        self.assertEqual(game.collected, 0)
        self.assertFalse(game.over)

    def test_falls_and_lands_on_the_ground(self):
        game = make_game()
        run(game, 60)
        self.assertTrue(game.player["on_ground"])
        self.assertAlmostEqual(game.player["y"], 640 - 36, places=3)

    def test_stays_on_the_ground(self):
        game = make_game()
        run(game, 120)
        y = game.player["y"]
        run(game, 60)
        self.assertAlmostEqual(game.player["y"], y, places=3)


class MovementTests(unittest.TestCase):
    def test_running_right_moves_at_the_design_speed(self):
        game = make_game()
        run(game, 10)
        x = game.player["x"]
        run(game, 60, right=True)
        self.assertAlmostEqual(game.player["x"] - x, 220, delta=2)

    def test_running_left_stops_at_the_left_edge(self):
        game = make_game()
        run(game, 120, left=True)
        self.assertEqual(game.player["x"], 0.0)

    def test_running_right_stops_at_the_right_edge(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 5000, "h": 80}],
                         enemies=[], goal={"x": 9000, "y": 0, "w": 10, "h": 10})
        run(game, 3000, right=True)
        self.assertEqual(game.player["x"], 3200 - 28)


class JumpTests(unittest.TestCase):
    def test_jump_lifts_the_player_off_the_ground(self):
        game = make_game()
        run(game, 60)
        game.jump()
        game.step()
        self.assertLess(game.player["vy"], 0)

    def test_jump_reaches_about_the_designed_height(self):
        game = make_game()
        game.set_jump_held(True)
        run(game, 60)
        start = game.player["y"]
        best = start
        for i in range(90):
            if i == 0:
                game.jump()
            game.step()
            best = min(best, game.player["y"])
        self.assertAlmostEqual(start - best, 160.4, delta=15)

    def test_cannot_jump_in_the_air(self):
        game = make_game()
        game.set_jump_held(True)
        run(game, 60)
        game.jump()
        run(game, 15)
        vy = game.player["vy"]
        game.jump()
        game.step()
        self.assertGreater(game.player["vy"], vy)

    def test_lands_again_and_stops_falling(self):
        game = make_game()
        game.set_jump_held(True)
        run(game, 60)
        game.jump()
        run(game, 120)
        self.assertTrue(game.player["on_ground"])
        self.assertEqual(game.player["vy"], 0.0)


class CollisionTests(unittest.TestCase):
    def test_lands_on_a_floating_platform(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 900, "h": 80},
                                    {"x": 300, "y": 560, "w": 120, "h": 20}],
                         spawn={"x": 320, "y": 420})
        run(game, 90)
        self.assertTrue(game.player["on_ground"])
        self.assertAlmostEqual(game.player["y"], 560 - 36, places=3)

    def test_a_wall_blocks_the_player(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 900, "h": 80},
                                    {"x": 200, "y": 500, "w": 40, "h": 140}],
                         spawn={"x": 100, "y": 560})
        run(game, 120, right=True)
        self.assertLessEqual(game.player["x"] + 28, 200.01)

    def test_a_ceiling_stops_an_upward_jump(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 900, "h": 80},
                                    {"x": 40, "y": 540, "w": 200, "h": 20}],
                         spawn={"x": 100, "y": 560})
        game.set_jump_held(True)
        run(game, 60)
        game.jump()
        run(game, 30)
        self.assertGreaterEqual(game.player["y"] + 36, 560 - 0.01)


class CoinTests(unittest.TestCase):
    def test_taking_a_coin_counts_it(self):
        game = make_game(coins=[{"x": 200, "y": 600}])
        run(game, 120, right=True)
        self.assertEqual(game.collected, 1)

    def test_a_coin_is_only_taken_once(self):
        game = make_game(coins=[{"x": 200, "y": 600}])
        run(game, 240, right=True)
        self.assertEqual(game.collected, 1)

    def test_a_coin_far_away_is_not_taken(self):
        game = make_game(coins=[{"x": 2000, "y": 600}])
        run(game, 120)
        self.assertEqual(game.collected, 0)

    def test_the_score_is_ten_per_coin(self):
        game = make_game(coins=[{"x": 200, "y": 600}])
        run(game, 120, right=True)
        self.assertEqual(game.score, 10)


class EnemyTests(unittest.TestCase):
    def test_a_walker_patrols_between_its_bounds(self):
        game = make_game(enemies=[{"x": 200, "y": 610, "w": 30, "h": 30,
                                   "left": 150, "right": 300, "speed": 60}],
                         coins=[], goal={"x": 9000, "y": 0, "w": 10, "h": 10})
        xs = []
        for _ in range(300):
            game.step()
            xs.append(game.enemies[0]["x"])
        self.assertGreaterEqual(min(xs), 150 - 0.01)
        self.assertLessEqual(max(xs) + 30, 300 + 0.01)
        self.assertGreater(max(xs) - min(xs), 100)

    def test_touching_a_walker_sideways_costs_a_life_and_respawns(self):
        game = make_game(enemies=[{"x": 120, "y": 604, "w": 30, "h": 30,
                                   "left": 100, "right": 400, "speed": 0}],
                         spawn={"x": 60, "y": 560})
        for _ in range(200):
            if game.lives < 3:
                break
            game.set_input(False, True)
            game.step()
        self.assertEqual(game.lives, 2)
        self.assertEqual(game.player["x"], 60)

    def test_landing_on_a_walker_squashes_it(self):
        game = make_game(enemies=[{"x": 120, "y": 604, "w": 30, "h": 30,
                                   "left": 100, "right": 400, "speed": 0}],
                         spawn={"x": 120, "y": 400})
        run(game, 34)
        self.assertEqual(game.stomps, 1)
        self.assertEqual(game.enemies, [])
        self.assertLess(game.player["vy"], 0)
        self.assertEqual(game.lives, 3)

    def test_a_quick_tap_still_reaches_the_platforms(self):
        game = make_game()
        run(game, 60)
        start = game.player["y"]
        best = start
        for i in range(90):
            if i == 0:
                game.jump()
            game.step()
            best = min(best, game.player["y"])
        self.assertGreater(start - best, 100)

    def test_holding_jump_triggers_a_jump(self):
        game = make_game()
        run(game, 60)
        game.set_jump_held(True)
        game.step()
        self.assertLess(game.player["vy"], 0)

    def test_jump_pressed_just_before_landing_is_not_lost(self):
        game = make_game()
        run(game, 60)
        game.jump()
        for _ in range(47):
            game.step()
        game.jump()
        for _ in range(10):
            game.step()
        self.assertLess(game.player["vy"], 0)

    def test_invulnerability_blocks_a_second_hit(self):
        game = make_game(enemies=[{"x": 120, "y": 604, "w": 30, "h": 30,
                                   "left": 100, "right": 400, "speed": 0}],
                         spawn={"x": 60, "y": 560})
        run(game, 90, right=True)
        lives = game.lives
        run(game, 10)
        self.assertEqual(game.lives, lives)

    def test_falling_into_a_pit_costs_a_life(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 100, "h": 80}],
                         spawn={"x": 60, "y": 560})
        for _ in range(400):
            if game.lives < 3:
                break
            game.set_input(False, True)
            game.step()
        self.assertEqual(game.lives, 2)

    def test_losing_every_life_ends_the_run(self):
        game = make_game(platforms=[{"x": 0, "y": 640, "w": 100, "h": 80}],
                         spawn={"x": 60, "y": 560}, lives=1)
        run(game, 200, right=True)
        self.assertTrue(game.over)
        self.assertFalse(game.won)
        self.assertEqual(game.lives, 0)


class GoalTests(unittest.TestCase):
    def test_reaching_the_flag_on_the_first_floor_opens_the_second(self):
        game = make_game(goal={"x": 90, "y": 560, "w": 40, "h": 120})
        run(game, 10)
        self.assertEqual(game.level_index, 1)
        self.assertFalse(game.over)
        self.assertEqual(game.lives, 3)

    def test_reaching_the_flag_on_the_last_floor_wins(self):
        game = make_game(goal={"x": 90, "y": 560, "w": 40, "h": 120})
        game.cfg["floors"] = game.cfg["floors"][:1]
        run(game, 10)
        self.assertTrue(game.over)
        self.assertTrue(game.won)

    def test_running_out_of_time_loses(self):
        game = make_game(duration=0.2,
                         goal={"x": 9000, "y": 0, "w": 10, "h": 10})
        run(game, 40)
        self.assertTrue(game.over)
        self.assertFalse(game.won)

    def test_nothing_moves_after_the_run_ends(self):
        game = make_game(goal={"x": 90, "y": 560, "w": 40, "h": 120})
        game.cfg["floors"] = game.cfg["floors"][:1]
        run(game, 5)
        state = game.state()
        run(game, 10)
        self.assertEqual(game.state(), state)


class ConservationTests(unittest.TestCase):
    def test_coins_are_either_taken_or_still_there(self):
        game = make_game()
        run(game, 600, right=True, jump_at=set(range(0, 600, 35)))
        taken = sum(1 for c in game.coins if c["taken"])
        self.assertEqual(taken, game.collected)
        self.assertEqual(taken + sum(1 for c in game.coins if not c["taken"]),
                         len(game.coins))

    def test_state_has_the_documented_keys(self):
        game = make_game()
        state = game.state()
        for key in ("time", "steps", "player", "coins", "collected", "enemies",
                    "score", "over", "won"):
            self.assertIn(key, state)


class ProgressionTests(unittest.TestCase):
    def stomp_one(self, game):
        enemy = game.enemies[0]
        game.player["x"] = enemy["x"] + 2
        game.player["y"] = enemy["y"] - 90
        game.player["vy"] = 0.0
        for _ in range(80):
            game.step()
            if not any(e is enemy for e in game.enemies):
                return True
        return False

    def test_three_stomps_make_the_player_stronger(self):
        game = make_game(enemies=[
            {"x": 100, "y": 604, "w": 30, "h": 30, "left": 60, "right": 400, "speed": 0},
            {"x": 180, "y": 604, "w": 30, "h": 30, "left": 60, "right": 400, "speed": 0},
            {"x": 260, "y": 604, "w": 30, "h": 30, "left": 60, "right": 400, "speed": 0}],
            spawn={"x": 120, "y": 400})
        for _ in range(3):
            self.assertTrue(self.stomp_one(game))
        self.assertEqual(game.stomps, 3)
        self.assertEqual(game.stomp_level, 1)

    def test_the_level_stops_at_three(self):
        game = make_game(enemies=[
            {"x": 120, "y": 604, "w": 30, "h": 30,
             "left": 100, "right": 400, "speed": 0} for i in range(12)],
            spawn={"x": 120, "y": 400})
        for _ in range(12):
            self.stomp_one(game)
        self.assertEqual(game.stomp_level, 3)

    def test_a_stronger_player_runs_faster(self):
        slow = make_game(enemies=[], coins=[],
                         goal={"x": 9000, "y": 0, "w": 10, "h": 10})
        fast = make_game(enemies=[], coins=[],
                         goal={"x": 9000, "y": 0, "w": 10, "h": 10})
        fast.stomp_level = 3
        run(slow, 30)
        run(fast, 30)
        x0 = slow.player["x"]
        slow.set_input(False, True)
        fast.set_input(False, True)
        for _ in range(60):
            slow.step()
            fast.step()
        self.assertGreater(fast.player["x"], slow.player["x"])

    def test_state_reports_the_level(self):
        game = make_game()
        self.assertIn("stomp_level", game.state())


class FloorTwoTests(unittest.TestCase):
    def floor_two(self):
        game = make_game()
        game._load_floor(1)
        return game

    def test_clearing_floor_two_wins(self):
        game = self.floor_two()
        goal = game.world["goal"]
        game.player["x"] = goal["x"]
        game.player["y"] = goal["y"]
        for _ in range(10):
            game.step()
        self.assertTrue(game.over)
        self.assertTrue(game.won)


class MovingPlatformTests(unittest.TestCase):
    def moving_game(self, axis):
        return make_game(
            platforms=[{"x": 0, "y": 640, "w": 900, "h": 80},
                       {"x": 300, "y": 560, "w": 120, "h": 20,
                        "axis": axis, "range": 80, "speed": 40}],
            enemies=[], coins=[],
            goal={"x": 9000, "y": 0, "w": 10, "h": 10},
            spawn={"x": 320, "y": 524})

    def test_a_platform_stays_inside_its_range(self):
        game = self.moving_game("x")
        xs = []
        for _ in range(600):
            game.step()
            xs.append(game.platforms[1]["x"])
        self.assertGreaterEqual(min(xs), 220 - 0.01)
        self.assertLessEqual(max(xs), 380 + 0.01)
        self.assertGreater(max(xs) - min(xs), 100)

    def test_a_player_is_carried_by_a_horizontal_platform(self):
        game = self.moving_game("x")
        run(game, 90)
        start = game.player["x"]
        run(game, 60)
        self.assertNotAlmostEqual(game.player["x"], start, places=2)
        self.assertAlmostEqual(game.player["y"], 524, delta=1)

    def test_a_player_is_carried_by_a_vertical_platform(self):
        game = self.moving_game("y")
        run(game, 60)
        start = game.player["y"]
        run(game, 60)
        self.assertNotAlmostEqual(game.player["y"], start, places=1)

    def test_state_reports_platform_positions(self):
        game = self.moving_game("x")
        self.assertEqual(len(game.state()["platforms"]), 2)


class LevelShapeTests(unittest.TestCase):
    def test_one_pit_is_too_wide_to_jump_and_has_a_ferry(self):
        cfg = config()
        physics = cfg["physics"]
        airtime = 2 * physics["jump_speed"] / physics["gravity"]
        reach = physics["move_speed"] * airtime
        ground = sorted([p for p in cfg["world"]["platforms"] if p["y"] == 640],
                        key=lambda p: p["x"])
        gaps = [b["x"] - (a["x"] + a["w"]) for a, b in zip(ground, ground[1:])]
        self.assertGreater(max(gaps), reach + 30)
        ferry = [p for p in cfg["world"]["platforms"] if p.get("axis") == "x"]
        self.assertGreaterEqual(len(ferry), 1)

    def test_floor_two_has_two_wide_pits_with_ferries(self):
        cfg = config()
        physics = cfg["physics"]
        reach = physics["move_speed"] * 2 * physics["jump_speed"] / physics["gravity"]
        ground = sorted([p for p in cfg["world2"]["platforms"] if p["y"] == 640],
                        key=lambda p: p["x"])
        gaps = [b["x"] - (a["x"] + a["w"]) for a, b in zip(ground, ground[1:])]
        self.assertGreaterEqual(sum(1 for g in gaps if g > reach + 30), 2)
        ferries = [p for p in cfg["world2"]["platforms"] if p.get("axis") == "x"]
        self.assertGreaterEqual(len(ferries), 2)


class LaserTests(unittest.TestCase):
    def floor_two(self):
        game = make_game()
        game._load_floor(1)
        return game

    def test_the_boss_fires_a_laser(self):
        game = self.floor_two()
        shooter = [e for e in game.enemies if e["laser_wait"] is not None][0]
        shooter["laser_wait"] = 1
        game.player["x"] = shooter["x"] + 120
        game.player["y"] = 560
        game.invuln = 600
        for _ in range(5):
            game.step()
        self.assertTrue(game.lasers)
        self.assertIn(game.lasers[0]["dir"], (-1.0, 1.0))

    def test_a_laser_costs_a_life(self):
        game = self.floor_two()
        game.player["x"] = 2200
        game.player["y"] = 560
        game.invuln = 0
        game.lasers.append({"x": game.player["x"] + 14, "y": game.player["y"] + 8,
                            "w": 26, "h": 10, "dir": 1.0, "speed": 0.0})
        game.step()
        self.assertLess(game.lives, 3)

    def test_a_laser_leaves_the_level(self):
        game = self.floor_two()
        game.lasers.append({"x": 200, "y": 600, "w": 26, "h": 10,
                            "dir": -1.0, "speed": 420})
        for _ in range(120):
            game.step()
        self.assertEqual(game.lasers, [])

    def test_a_laser_walker_also_fires(self):
        game = self.floor_two()
        shooter = [e for e in game.enemies if not e["boss"] and e["laser_wait"] is not None][0]
        shooter["laser_wait"] = 1
        game.player["x"] = shooter["x"] + 120
        game.player["y"] = 560
        game.invuln = 600
        for _ in range(5):
            game.step()
        self.assertTrue(game.lasers)

    def test_state_reports_lasers(self):
        game = self.floor_two()
        self.assertIn("lasers", game.state())


class EnemyPlacementTests(unittest.TestCase):
    def test_every_enemy_stands_on_a_platform(self):
        cfg = config()
        for name in ("world", "world2"):
            plats = cfg[name]["platforms"]
            for e in cfg[name]["enemies"]:
                feet = e["y"] + e["h"]
                standing = any(p["y"] == feet
                               and p["x"] <= e["x"] + e["w"]
                               and p["x"] + p["w"] >= e["x"]
                               for p in plats)
                self.assertTrue(standing, "%s enemy at %s floats" % (name, e["x"]))

    def test_the_steps_do_not_touch_each_other(self):
        cfg = config()
        steps = [p for p in cfg["world2"]["platforms"] if p["w"] == 60]
        steps.sort(key=lambda p: p["x"])
        for a, b in zip(steps, steps[1:]):
            self.assertGreater(b["x"], a["x"] + a["w"])


class ReplayTests(unittest.TestCase):
    def test_the_same_inputs_give_the_same_state(self):
        a = make_game()
        b = make_game()
        for i in range(400):
            if i % 40 == 0:
                a.jump()
                b.jump()
            a.set_input(False, True)
            b.set_input(False, True)
            a.step()
            b.step()
        self.assertEqual(a.state(), b.state())

    def test_reset_restores_the_run(self):
        game = make_game()
        run(game, 200, right=True, jump_at={10, 60, 120})
        game.reset()
        run(game, 200, right=True, jump_at={10, 60, 120})
        again = game.state()
        game.reset()
        run(game, 200, right=True, jump_at={10, 60, 120})
        self.assertEqual(game.state(), again)


class LevelDataTests(unittest.TestCase):
    def test_every_coin_is_inside_the_level(self):
        cfg = config()
        for coin in cfg["world"]["coins"]:
            self.assertTrue(0 <= coin["x"] <= cfg["level"]["width"])
            self.assertTrue(0 <= coin["y"] <= cfg["level"]["height"])

    def test_every_platform_is_inside_the_level(self):
        cfg = config()
        for p in cfg["world"]["platforms"]:
            self.assertTrue(0 <= p["x"])
            self.assertLessEqual(p["x"] + p["w"], cfg["level"]["width"])

    def test_the_goal_sits_past_the_last_platform(self):
        cfg = config()
        goal = cfg["world"]["goal"]
        ground = [p for p in cfg["world"]["platforms"] if p["y"] + p["h"] >= cfg["level"]["height"]]
        self.assertTrue(any(p["x"] <= goal["x"] and goal["x"] + goal["w"] <= p["x"] + p["w"]
                            for p in ground))


if __name__ == "__main__":
    unittest.main()
