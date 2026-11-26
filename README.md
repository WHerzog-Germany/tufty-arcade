# Tufty Arcade

Two 80s arcade style games for the [Pimoroni Badgeware Tufty 2350](https://shop.pimoroni.com/products/tufty-2350), written in MicroPython for the [Badgeware](https://github.com/pimoroni/badgeware-docs) platform and made to be played with the [QwSTPad](https://shop.pimoroni.com/products/qwstpad) gamepad.

| Astro Alien | Bit Jumper |
|---|---|
| ![Astro Alien](screenshots/astro_alien_play.png) | ![Bit Jumper](screenshots/bit_jumper_level1.png) |
| Fixed shooter: rows of aliens march sideways and step down, you defend from behind crumbling shields. | Side-scrolling jump & run: guide Bit the robot through three levels to the checkered flag. |

All graphics, characters, levels and the 5x7 font are original pixel art drawn from bit patterns at start-up, so the apps need no asset files.

## Requirements

- **Tufty 2350.** The games use the colour LCD in LORES mode (160 × 120, every pixel shown as 2 × 2). They won't run on Badger or Blinky.
- **QwSTPad** on the Qw/ST port (recommended). It can be plugged in at any time. Without it, the badge's own buttons work too (see the controls below).
- Tested with Badgeware firmware `bw-1.29.0` (2026-09-23). The apps use the `run(update)` main loop.

## Installation

1. Connect the Tufty over USB and **double-tap RESET**. It mounts as a drive called **TUFTY**.
2. Copy the game folders from [`apps/`](apps) into the badge's `apps` folder:
   - `apps/astro_alien` → `TUFTY/apps/astro_alien`
   - `apps/bit_jumper` → `TUFTY/apps/bit_jumper`
3. Eject the drive and press RESET. The games appear in the menu as **Astro Alien** and **Bit Jumper**.

Each folder holds `__init__.py`, `icon.png`, `powersave.py` and a README. Don't rename the folders: the code expects these names. Ready-to-unzip archives are attached to the [releases](../../releases).

## Astro Alien

![Title](screenshots/astro_alien_title.png) ![Score table](screenshots/astro_alien_table.png)

| QwSTPad | Badge buttons | Action |
|---|---|---|
| ◀ / ▶ | A / C | move the cannon |
| A or B | B | fire (one shot at a time) |
| + | UP | start / pause |
| − | – | when paused: back to the title; on the title: leave the app |

- 5 rows of 11 aliens (30 / 20 / 10 points) and a mystery saucer (50–300).
- The aliens march one at a time, like on the arcade machine, so the rows ripple. The fewer that are left, the faster they get.
- Four shields that crumble pixel by pixel, under fire from both sides.
- Every new wave starts lower, and bombs fall faster and more often. If the aliens reach the cannon, the game is over.
- 4 lives, shown on the QwSTPad's four LEDs, with an extra life at 1500 points (up to 4).
- Attract mode cycling title, score table, high scores and a demo game.

## Bit Jumper

![Title](screenshots/bit_jumper_title.png) ![Level 2](screenshots/bit_jumper_level2.png) ![Level 3](screenshots/bit_jumper_level3.png)

| QwSTPad | Badge buttons | Action |
|---|---|---|
| ◀ / ▶ | A / C | run |
| A (or X) | B | jump (hold for higher jumps) |
| B (or Y), held | DOWN, held | sprint (for longer jumps) |
| + | UP | start / pause |
| − | – | when paused: back to the title; on the title: leave the app |

| Level | New challenges |
|---|---|
| 1 MEADOW (day) | gaps up to 3 tiles, slow blobs, stairs |
| 2 SUNSET (dusk) | gaps up to 4 tiles, spikes, spiky beetles, moving platforms |
| 3 CASTLE (night) | jumps up to 6 tiles that need a run-up, bats, lifts, spike strips, faster enemies, less time |

- Stomp blobs and bats. Spiky beetles can't be stomped, so jump over them.
- Bump star blocks from below for coins, a battery (a shield that survives one hit) or a heart (an extra life). Bricks break.
- 100 coins give an extra life. Each level has a checkpoint flag and a time limit, and leftover time scores at the goal.
- 4 lives on the pad's LEDs, plus a bonus for the lives left after level 3.

## Both games

- **High scores:** the top 5 with initials, saved to `/state/astro_alien.json` and `/state/bit_jumper.json`.
- **Power saving** (`powersave.py`):
  - On battery, after 5 minutes without input, the badge goes into real deep sleep.
  - Below 3.2 V it shows a "battery low" notice and goes to sleep, instead of running down to the cut-off.
  - A, B, C, UP or DOWN wakes it up into the menu. On USB it never sleeps.
- **Speed:** a frame takes 7–12 ms on the badge, so the games run at a steady 60 fps. The game logic runs at a fixed 60 ticks per second.

## Development tools

Everything in [`tools/`](tools) runs on a computer with Python 3 unless noted:

| Tool | Purpose |
|---|---|
| `badge_sim.py` | a minimal fake of the Badgeware API (image, blit, rectangles, buttons, QwSTPad, State) for running the games off-badge |
| `astro_sim.py <dir>`, `jumper_sim.py <dir>` | play the games with scripted input or a bot and write frames as PNG; `jumper_sim.py` also renders whole-level overviews |
| `jumper_solve.py [1 2 3]` | proves every Bit Jumper level can be finished: a beam search over inputs using the game's real physics |
| `powersave_test.py` | unit tests for the sleep logic with faked hardware |
| `make_screenshots.py` | renders the images in `screenshots/` |
| `astro_board_test.py`, `jumper_board_test.py` | run on the badge via `mpremote run`, measure frame times and dump frames (decode with `unsnap.py`) |
| `make_*_icon.py` | generate the 24 × 24 menu icons |

Bit Jumper's levels are defined compactly in `LEVELS` (ground segments, tile strings, columns, stairs, enemies, platforms). After changing a level, run `jumper_solve.py`.

Two notes from development:
- MicroPython on the badge doesn't support slice steps such as `s[::-1]`.
- Every blit costs about 80 µs plus about 0.15 µs per pixel. That's why static tiles, the HUD and the title are pre-rendered into images.

## License

[MIT](LICENSE)
