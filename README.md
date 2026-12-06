# Two Floors: Sky Warden

**HUANG Boxiong (3231258)** · CDT501, Section 3

Individual extension v1.0, based on the Solis (Group 9) prototype.

## Play

With Python 3.12, install the game dependency and launch from this directory.

```sh
python -m pip install -r requirements.txt
python main.py
```

Press Enter or click to start. Use A/D or the arrow keys to move, and Space, W or Up to jump. Press P to pause and resume. After a run ends, press R or click to restart.

The Sky Warden patrols part of floor 1. When it locks on, leave the amber column before the spark falls. Platforms can intercept sparks. Reach the flag on each floor before the timer expires.

## Reproduce the paper

```sh
python -m unittest discover -s tests -t .
python sky_trials.py --screenshots
```

The trials replay the opening with a fixed movement script. The command regenerates the case-level CSV and three PNGs using the same renderer as normal play. The rules and tests run on the standard library. PNG capture uses pygame-ce and a dummy video driver. The measured setup used Python 3.12.16 and pygame-ce 2.5.8.

## Attribution

The starter is the supplied Solis group prototype, Two Floors v6, accompanying *PatchGuard: An independent checker for agent-written patches to a two-floor platformer*. The original scripts, most level data and 55 rules tests were reused. This extension adds the Sky Warden, the redesigned interface, seven rules tests, and the scenario replay and capture script. OpenAI Codex assisted with implementation, testing and writing. GAME.md records the original design.
