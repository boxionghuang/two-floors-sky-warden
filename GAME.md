# Two Floors — design

A one-screen-per-run platformer: run right, jump the gaps, collect coins,
avoid the walkers, reach the flag. Short sessions, deterministic physics, one
level that is data, not code.

## Goal

- Reach the flag at the end of the level before **2:00** → **LEVEL CLEAR**.
- Fall into a pit, touch a walker, or run out of time → lose one life.
- Lose all **3** lives → **GAME OVER**.

Score = 10 × coins collected.

## Physics (fixed 1/60 s step)

- Gravity **1800 px/s²**, maximum fall speed **900 px/s**.
- Run speed **220 px/s** (no acceleration: left, right or stop).
- Jump speed **620 px/s**, only when standing on something.
- The level is **3200 px** wide; the camera follows the player.

## Level data (data/level.json)

- Ground segments with pits between them.
- Floating platforms, coins above them, walkers patrolling on top.
- One flag at the end.

## Controls

- Left / Right or A / D: run.
- Space / Up / W: jump.
- R: restart after the run ends.

## What the screen shows

- Scrolling world: ground, platforms, coins, walkers, flag.
- HUD: time left, lives, coins, score.

## Build steps

1. rules: physics, collisions, coins, walkers, lives, goal.
2. window: camera, tiles, player, HUD, end screen.
3. tests: movement, jumping, collisions, coins, damage, goal, determinism.
