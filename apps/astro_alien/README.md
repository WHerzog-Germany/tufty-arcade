# Astro Alien

80s arcade style fixed shooter for the Badgeware Tufty 2350, played with the QwSTPad. Rows of aliens march one at a time, step down at the edge and speed up as they thin out. Defend from behind four crumbling shields and hit the mystery saucer for 50–300 points.

**Controls:** ◀/▶ move · A or B fire · + start/pause · − (paused) quit, (title) leave
**Without a pad:** badge A = left, C = right, B = fire, UP = start

The QwSTPad LEDs show your lives (4). Top 5 scores with initials are saved to `/state/astro_alien.json`. On battery the badge sleeps after 5 minutes without input (`powersave.py`); A/B/C/UP/DOWN wake it.

**Install:** copy this folder to `TUFTY/apps/astro_alien` (double-tap RESET for disk mode). Keep the folder name.
