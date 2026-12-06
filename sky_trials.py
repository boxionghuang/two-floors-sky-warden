"""Reproduce the warning-delay experiment and optionally save game frames."""

import argparse
import csv
from pathlib import Path

from rules import Game

DELAYS = (0, 15, 30, 45, 60, 65, 70, 75, 90)
OBSERVATION_TICKS = 100


def advance(game, ticks, *, right=False):
    game.set_input(right=right)
    for _ in range(ticks):
        game.step()


def reach_lock():
    game = Game()
    for _ in range(180):
        advance(game, 1, right=True)
        if game.sky_warden.warning:
            return game
    raise RuntimeError("Failed to encounter the first warning")


def trial(delay, direction):
    game = reach_lock()
    lock = game.step_count
    target = game.sky_warden.target
    release = hit = None
    for tick in range(1, OBSERVATION_TICKS + 1):
        moving = delay is not None and delay < tick <= delay + 18
        game.set_input(left=moving and direction == "left",
                       right=moving and direction == "right")
        game.step()
        if release is None and game.sky_warden.spark is not None:
            release = tick
        if game.lives < 3:
            hurt = [event for event in game.fx if event["kind"] == "hurt"]
            assert hurt[-1]["why"] == "sky spark", hurt
            hit = tick
            break
    return (direction, delay, lock, round(target, 2), release, hit, game.lives)


def screenshots(folder):
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import main

    pygame = main.pygame
    pygame.init()
    surface = pygame.display.set_mode((main.W, main.H))
    fonts = main.make_fonts()
    folder.mkdir(parents=True, exist_ok=True)

    def save(name, game):
        main.draw(surface, game, fonts)
        pygame.display.flip()
        pygame.image.save(surface, folder / name)

    save("01_start.png", Game())
    main.SCREEN["started"] = True
    game = reach_lock()
    advance(game, 9)
    assert game.sky_warden.warning > 0
    save("02_warning.png", game)
    advance(game, 18, right=True)
    advance(game, 26)
    assert game.sky_warden.spark is not None and game.lives == 3
    save("03_spark.png", game)
    pygame.quit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    cases = [(None, "stationary")]
    cases.extend((delay, direction) for direction in ("left", "right") for delay in DELAYS)
    results = [trial(*case) for case in cases]
    assert results == [trial(*case) for case in cases]
    with (root / "sky_trials.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("movement", "delay_ticks", "lock_game_tick", "target_x_px",
                         "release_after_lock_ticks", "hit_after_lock_ticks", "lives_remaining"))
        writer.writerows(results)
    for result in results:
        print(*result, sep=", ")
    if args.screenshots:
        screenshots(root / "screenshots")


if __name__ == "__main__":
    main()
