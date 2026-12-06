import unittest

from rules import Game
from sky_trials import advance, reach_lock, trial
from sky_warden import Spark


class SkyWardenTest(unittest.TestCase):
    def test_spawn_and_floor_transition(self):
        game = Game()
        self.assertIsNotNone(game.sky_warden)
        goal = game.world["goal"]
        game.player.update(x=goal["x"], y=goal["y"])
        game._check_goal()
        self.assertEqual(game.level_index, 1)
        self.assertIsNone(game.sky_warden)

    def test_locked_target_and_warning_duration(self):
        game = reach_lock()
        warden = game.sky_warden
        target = warden.target
        self.assertEqual(warden.warning, 45)
        advance(game, 18, right=True)
        self.assertEqual(warden.target, target)
        advance(game, 26)
        self.assertIsNone(warden.spark)
        advance(game, 1)
        self.assertEqual(warden.spark.x, target)

    def test_standing_loses_one_life_and_dodging_saves_it(self):
        self.assertEqual(trial(None, "stationary")[-1], 2)
        for direction in ("left", "right"):
            with self.subTest(direction=direction):
                self.assertEqual(trial(0, direction)[-1], 3)

    def test_projectile_clears_on_impact_or_leaving_the_level(self):
        game = Game()
        warden = game.sky_warden
        warden.spark = Spark(200, 612, 24, 28)
        advance(game, 1)
        self.assertIsNone(warden.spark)
        warden.spark = Spark(940, 690, 24, 28)
        advance(game, 1)
        self.assertIsNone(warden.spark)

    def test_respawn_resets_warning_and_projectile(self):
        game = reach_lock()
        game._lose_life("test")
        self.assertIsNone(game.sky_warden.spark)
        self.assertIsNone(game.sky_warden.target)
        self.assertEqual(game.sky_warden.warning, 0)
        self.assertEqual(game.lives, 2)

    def test_existing_invulnerability_blocks_spark_damage(self):
        game = reach_lock()
        game.invuln = 1000
        advance(game, 100)
        self.assertEqual(game.lives, 3)
        self.assertIsNone(game.sky_warden.spark)

    def test_replay_is_deterministic(self):
        a, b = reach_lock(), reach_lock()
        for _ in range(120):
            self.assertEqual(a.state(), b.state())
            advance(a, 1)
            advance(b, 1)


if __name__ == "__main__":
    unittest.main()
